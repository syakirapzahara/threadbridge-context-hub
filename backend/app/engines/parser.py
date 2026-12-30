import io
import json
import re

from app.engines.token_utils import estimate_tokens
from app.engines.types import ParsedContribution, ParsedTurn

_SPEAKER_RE = re.compile(
    r"^\s*(?:\*\*|##\s*)?(user|you|me|human|assistant|chatgpt|gpt|claude|gemini|ai|model|system)(?:\*\*)?\s*:\s*(.*)$",
    re.IGNORECASE,
)


def _normalize_role(raw_role: str) -> str:
    lowered = raw_role.strip().lower()
    if lowered in {"user", "you", "me", "human"}:
        return "user"
    if lowered == "system":
        return "system"
    return "assistant"


def _parse_json_chat(raw_text: str) -> list[ParsedTurn] | None:
    try:
        data = json.loads(raw_text)
    except (json.JSONDecodeError, TypeError):
        return None

    turns: list[ParsedTurn] = []

    # Format 1: OpenAI / Claude style {"messages": [{"role": ..., "content": ...}]}
    if isinstance(data, dict) and isinstance(data.get("messages"), list):
        for msg in data["messages"]:
            if not isinstance(msg, dict):
                continue
            role = _normalize_role(str(msg.get("role") or msg.get("sender") or "user"))
            content = msg.get("content") or msg.get("text") or ""
            if isinstance(content, list):
                content = " ".join(
                    part.get("text", "") if isinstance(part, dict) else str(part)
                    for part in content
                )
            text = str(content).strip()
            if text:
                turns.append(ParsedTurn(role=role, content=text))
        return turns or None

    # Format 2: ChatGPT export {"mapping": {id: {"message": {"author": {"role": ...}, "content": {"parts": [...]}}}}}
    if isinstance(data, dict) and isinstance(data.get("mapping"), dict):
        for node in data["mapping"].values():
            if not isinstance(node, dict):
                continue
            message = node.get("message")
            if not isinstance(message, dict):
                continue
            author = message.get("author") or {}
            role = _normalize_role(str(author.get("role") or "user"))
            content_obj = message.get("content") or {}
            parts = content_obj.get("parts") if isinstance(content_obj, dict) else None
            if isinstance(parts, list):
                text = "\n".join(str(p).strip() for p in parts if isinstance(p, str) and p.strip())
                if text:
                    turns.append(ParsedTurn(role=role, content=text))
        return turns or None

    # Format 3: Simple list of turn objects [{"role": ..., "content": ...}]
    if isinstance(data, list):
        for item in data:
            if not isinstance(item, dict):
                continue
            role = _normalize_role(str(item.get("role") or item.get("speaker") or "user"))
            text = str(item.get("content") or item.get("text") or item.get("message") or "").strip()
            if text:
                turns.append(ParsedTurn(role=role, content=text))
        return turns or None

    return None


def _parse_text_turns(raw_text: str) -> list[ParsedTurn]:
    lines = raw_text.replace("\r\n", "\n").split("\n")
    turns: list[ParsedTurn] = []
    current_role: str | None = None
    buffer: list[str] = []

    def _flush() -> None:
        if buffer:
            joined = "\n".join(buffer).strip()
            if joined:
                turns.append(ParsedTurn(role=current_role or "user", content=joined))
            buffer.clear()

    for line in lines:
        match = _SPEAKER_RE.match(line)
        if match:
            _flush()
            current_role = _normalize_role(match.group(1))
            remainder = match.group(2).strip()
            if remainder:
                buffer.append(remainder)
        else:
            buffer.append(line)

    _flush()
    return turns


def parse_chat_content(raw_text: str, filename: str | None = None) -> ParsedContribution:
    """Parse raw text, Markdown, or JSON chat exports into normalized turns."""
    stripped = raw_text.strip()
    if not stripped:
        return ParsedContribution(turns=[], cleaned_text="", raw_token_count=0, detected_format="empty")

    is_json_hint = bool(filename and filename.lower().endswith(".json")) or stripped.startswith(("{", "["))
    if is_json_hint:
        json_turns = _parse_json_chat(stripped)
        if json_turns is not None:
            cleaned = "\n\n".join(f"{t.role.upper()}: {t.content}" for t in json_turns)
            return ParsedContribution(
                turns=json_turns,
                cleaned_text=cleaned,
                raw_token_count=estimate_tokens(cleaned),
                detected_format="json",
            )

    turns = _parse_text_turns(stripped)
    detected_format = "markdown" if (filename and filename.lower().endswith(".md")) else "text"
    cleaned = "\n\n".join(f"{t.role.upper()}: {t.content}" for t in turns) if turns else stripped
    return ParsedContribution(
        turns=turns,
        cleaned_text=cleaned,
        raw_token_count=estimate_tokens(stripped),
        detected_format=detected_format,
    )


def parse_uploaded_bytes(content: bytes, filename: str) -> ParsedContribution:
    """Parse uploaded .txt, .md, .json, or .pdf files into ParsedContribution."""
    lowered = filename.lower()
    if lowered.endswith(".pdf"):
        try:
            from pypdf import PdfReader
        except ImportError as exc:
            raise RuntimeError("PDF parsing requires the 'pypdf' package.") from exc

        reader = PdfReader(io.BytesIO(content))
        pages_text = [page.extract_text() or "" for page in reader.pages]
        extracted = "\n\n".join(text.strip() for text in pages_text if text.strip())
        parsed = parse_chat_content(extracted, filename="extracted.txt")
        return ParsedContribution(
            turns=parsed.turns,
            cleaned_text=parsed.cleaned_text,
            raw_token_count=parsed.raw_token_count,
            detected_format="pdf",
        )

    decoded = content.decode("utf-8", errors="replace")
    return parse_chat_content(decoded, filename=filename)
