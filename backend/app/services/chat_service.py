import json

import httpx
from sqlalchemy.orm import Session

from app.engines import build_handoff_pack, retrieve_relevant_memories
from app.models.chat_message import ChatMessage
from app.repositories.chat_repository import ChatRepository
from app.repositories.contribution_repository import ContributionRepository
from app.repositories.memory_repository import MemoryRepository
from app.schemas.chat import ChatMessageResponse, ChatSendRequest, ChatTurnResponse
from app.schemas.contribution import ContributionIngestRequest
from app.services.ingestion_service import IngestionService
from app.services.memory_service import memory_to_engine_record
from app.services.workspace_service import WorkspaceService


def _msg_to_response(msg: ChatMessage) -> ChatMessageResponse:
    try:
        ids = json.loads(msg.used_memory_ids_json) if msg.used_memory_ids_json else []
    except json.JSONDecodeError:
        ids = []
    return ChatMessageResponse(
        id=msg.id,
        workspace_id=msg.workspace_id,
        role=msg.role,
        provider=msg.provider,
        content=msg.content,
        used_memory_ids=ids,
        created_at=msg.created_at,
    )


def _synthesize_local_reply(workspace_name: str, query: str, retrieved) -> str:
    if not retrieved:
        return (
            f"Workspace **{workspace_name}** belum memiliki kartu memori aktif yang cocok untuk pertanyaan ini.\n\n"
            f"Saran langkah cepat:\n"
            f"- Impor log percakapan dari ChatGPT/Claude/Gemini di tab **Ingest**.\n"
            f"- Atau tambahkan keputusan/fakta awal secara manual agar konteks workspace mulai terbentuk."
        )

    decisions = [r for r in retrieved if r.memory.category == "decision"]
    preferences = [r for r in retrieved if r.memory.category == "preference"]
    facts = [r for r in retrieved if r.memory.category == "fact"]
    tasks = [r for r in retrieved if r.memory.category == "open_task"]

    lines = [
        f"Berdasarkan memori aktif di workspace **{workspace_name}** untuk topik *\"{query.strip()}\"*, berikut konteks relevan yang ditarik:",
    ]

    if decisions:
        lines.append("\n**Keputusan Teknis Aktif:**")
        for r in decisions:
            lines.append(f"- {r.memory.content}")

    if preferences:
        lines.append("\n**Preferensi & Batasan yang Harus Dijaga:**")
        for r in preferences:
            lines.append(f"- {r.memory.content}")

    if facts:
        lines.append("\n**Fakta & Konteks Pendukung:**")
        for r in facts:
            lines.append(f"- {r.memory.content}")

    if tasks:
        lines.append("\n**Tugas Terbuka Terkait:**")
        for r in tasks:
            lines.append(f"- {r.memory.content}")

    lines.append(
        "\n*Mode Lokal Deterministik aktif — 0 token API terpakai. Kamu bisa menyalin Handoff Pack 1-klik di tab Handoff untuk melanjutkan ke ChatGPT, Claude, atau Gemini.*"
    )
    return "\n".join(lines)


def _call_external_provider(
    *,
    provider: str,
    api_key: str,
    model: str | None,
    system_context: str,
    user_message: str,
) -> str:
    if provider == "gemini":
        target_model = model or "gemini-2.0-flash"
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{target_model}:generateContent?key={api_key}"
        )
        body = {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": f"{system_context}\n\nUser Question:\n{user_message}"}],
                }
            ]
        }
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(url, json=body)
            resp.raise_for_status()
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()

    if provider == "openrouter":
        target_model = model or "openai/gpt-4o-mini"
        with httpx.Client(timeout=20.0) as client:
            resp = client.post(
                "https://openrouter.ai/api/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": target_model,
                    "messages": [
                        {"role": "system", "content": system_context},
                        {"role": "user", "content": user_message},
                    ],
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"].strip()

    raise ValueError(f"Unsupported provider: {provider}")


class ChatService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workspace_service = WorkspaceService(db)
        self.memory_repo = MemoryRepository(db)
        self.contribution_repo = ContributionRepository(db)
        self.chat_repo = ChatRepository(db)

    def list_messages(self, workspace_id: int) -> list[ChatMessageResponse]:
        self.workspace_service.get_workspace(workspace_id)
        return [_msg_to_response(m) for m in self.chat_repo.list_by_workspace(workspace_id)]

    def send_message(self, workspace_id: int, payload: ChatSendRequest) -> ChatTurnResponse:
        workspace = self.workspace_service.get_workspace(workspace_id)
        all_memories = self.memory_repo.list_by_workspace(workspace_id)
        retrieved = retrieve_relevant_memories(
            payload.message,
            [memory_to_engine_record(m) for m in all_memories],
            top_k=payload.top_k,
        )
        used_ids = [r.memory.id for r in retrieved]

        user_msg = self.chat_repo.create(
            workspace_id=workspace_id,
            role="user",
            provider=payload.provider,
            content=payload.message.strip(),
            used_memory_ids=used_ids,
        )

        fallback_used = False
        fallback_reason: str | None = None
        effective_provider = payload.provider

        if payload.provider == "local":
            reply_text = _synthesize_local_reply(workspace.name, payload.message, retrieved)
        elif not payload.api_key or not payload.api_key.strip():
            fallback_used = True
            fallback_reason = "No API key provided; fell back to deterministic local mode."
            effective_provider = "local"
            reply_text = _synthesize_local_reply(workspace.name, payload.message, retrieved)
        else:
            handoff = build_handoff_pack(
                workspace_name=workspace.name,
                workspace_description=workspace.description,
                query=payload.message,
                retrieved_memories=retrieved,
                raw_context_tokens=self.contribution_repo.total_raw_tokens(workspace_id),
            )
            try:
                reply_text = _call_external_provider(
                    provider=payload.provider,
                    api_key=payload.api_key.strip(),
                    model=payload.model,
                    system_context=handoff.generated_prompt,
                    user_message=payload.message.strip(),
                )
            except Exception as exc:
                fallback_used = True
                fallback_reason = f"External provider error ({type(exc).__name__}); fell back to local mode."
                effective_provider = "local"
                reply_text = _synthesize_local_reply(workspace.name, payload.message, retrieved)

        assistant_msg = self.chat_repo.create(
            workspace_id=workspace_id,
            role="assistant",
            provider=effective_provider,
            content=reply_text,
            used_memory_ids=used_ids,
        )

        if payload.save_as_contribution:
            IngestionService(self.db).ingest_text(
                workspace_id,
                ContributionIngestRequest(
                    source_platform="internal_chat",
                    title=f"Chat note: {payload.message.strip()[:50]}",
                    raw_content=f"User: {payload.message.strip()}",
                ),
            )

        return ChatTurnResponse(
            user_message=_msg_to_response(user_msg),
            assistant_message=_msg_to_response(assistant_msg),
            fallback_used=fallback_used,
            fallback_reason=fallback_reason,
        )
