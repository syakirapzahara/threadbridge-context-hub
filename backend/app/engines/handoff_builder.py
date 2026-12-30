from app.engines.token_utils import estimate_tokens
from app.engines.types import HandoffPackDraft, RetrievedMemory


def build_handoff_pack(
    *,
    workspace_name: str,
    workspace_description: str,
    query: str,
    retrieved_memories: list[RetrievedMemory],
    raw_context_tokens: int,
) -> HandoffPackDraft:
    """Assemble a compact, structured handoff prompt and compute token savings."""
    decisions = [r for r in retrieved_memories if r.memory.category == "decision"]
    preferences = [r for r in retrieved_memories if r.memory.category == "preference"]
    facts = [r for r in retrieved_memories if r.memory.category == "fact"]
    open_tasks = [r for r in retrieved_memories if r.memory.category == "open_task"]

    lines: list[str] = [
        f"# ThreadBridge Context Handoff — {workspace_name}",
    ]
    if workspace_description.strip():
        lines.append(f"Project Scope: {workspace_description.strip()}")

    lines.append("")
    lines.append("## Current Goal / Question")
    lines.append(query.strip() or "Continue working on this project using the active context below.")

    def _append_section(heading: str, items: list[RetrievedMemory]) -> None:
        if not items:
            return
        lines.append("")
        lines.append(f"## {heading}")
        for item in items:
            pin_marker = " [PINNED]" if item.memory.is_pinned else ""
            lines.append(f"- {item.memory.content}{pin_marker}")

    _append_section("Active Technical Decisions", decisions)
    _append_section("Preferences & Constraints", preferences)
    _append_section("Relevant Project Facts", facts)
    _append_section("Open Tasks", open_tasks)

    lines.append("")
    lines.append("## Handoff Instruction")
    lines.append(
        "Use the active decisions and preferences above as ground truth. "
        "Do not re-propose superseded choices. Continue directly toward the current goal."
    )

    generated_prompt = "\n".join(lines).strip()
    handoff_tokens = estimate_tokens(generated_prompt)

    baseline_tokens = max(raw_context_tokens, handoff_tokens)
    tokens_saved = max(0, baseline_tokens - handoff_tokens)
    saved_percentage = (
        round((tokens_saved / baseline_tokens) * 100.0, 1)
        if baseline_tokens > 0
        else 0.0
    )

    return HandoffPackDraft(
        query=query.strip(),
        selected_memories=retrieved_memories,
        generated_prompt=generated_prompt,
        raw_context_tokens=raw_context_tokens,
        handoff_tokens=handoff_tokens,
        tokens_saved=tokens_saved,
        saved_percentage=saved_percentage,
    )
