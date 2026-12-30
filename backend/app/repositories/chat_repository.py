import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.chat_message import ChatMessage


class ChatRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_workspace(self, workspace_id: int) -> list[ChatMessage]:
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.workspace_id == workspace_id)
            .order_by(ChatMessage.created_at.asc(), ChatMessage.id.asc())
        )
        return list(self.db.scalars(stmt).all())

    def create(
        self,
        *,
        workspace_id: int,
        role: str,
        provider: str,
        content: str,
        used_memory_ids: list[int],
    ) -> ChatMessage:
        msg = ChatMessage(
            workspace_id=workspace_id,
            role=role,
            provider=provider,
            content=content,
            used_memory_ids_json=json.dumps(used_memory_ids),
        )
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg
