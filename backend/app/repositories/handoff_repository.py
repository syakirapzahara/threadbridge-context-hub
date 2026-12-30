import json

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.handoff_pack import HandoffPack


class HandoffRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_workspace(self, workspace_id: int) -> list[HandoffPack]:
        stmt = (
            select(HandoffPack)
            .where(HandoffPack.workspace_id == workspace_id)
            .order_by(HandoffPack.created_at.desc(), HandoffPack.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def create(
        self,
        *,
        workspace_id: int,
        query: str,
        selected_memory_ids: list[int],
        generated_prompt: str,
        raw_context_tokens: int,
        handoff_tokens: int,
        tokens_saved: int,
        saved_percentage: float,
    ) -> HandoffPack:
        pack = HandoffPack(
            workspace_id=workspace_id,
            query=query,
            selected_memory_ids_json=json.dumps(selected_memory_ids),
            generated_prompt=generated_prompt,
            raw_context_tokens=raw_context_tokens,
            handoff_tokens=handoff_tokens,
            tokens_saved=tokens_saved,
            saved_percentage=saved_percentage,
        )
        self.db.add(pack)
        self.db.commit()
        self.db.refresh(pack)
        return pack
