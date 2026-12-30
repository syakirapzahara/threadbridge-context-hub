import json

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.memory_item import MemoryItem


class MemoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_by_workspace(
        self,
        workspace_id: int,
        *,
        category: str | None = None,
        status: str | None = None,
        search_query: str | None = None,
    ) -> list[MemoryItem]:
        stmt = select(MemoryItem).where(MemoryItem.workspace_id == workspace_id)
        if category:
            stmt = stmt.where(MemoryItem.category == category)
        if status:
            stmt = stmt.where(MemoryItem.status == status)
        if search_query:
            pattern = f"%{search_query.strip()}%"
            stmt = stmt.where(
                or_(
                    MemoryItem.title.ilike(pattern),
                    MemoryItem.content.ilike(pattern),
                    MemoryItem.tags_json.ilike(pattern),
                )
            )
        stmt = stmt.order_by(
            MemoryItem.is_pinned.desc(),
            MemoryItem.updated_at.desc(),
            MemoryItem.id.desc(),
        )
        return list(self.db.scalars(stmt).all())

    def get_by_id(self, memory_id: int) -> MemoryItem | None:
        return self.db.get(MemoryItem, memory_id)

    def create(
        self,
        *,
        workspace_id: int,
        contribution_id: int | None,
        category: str,
        title: str,
        content: str,
        tags: list[str],
        confidence_score: float,
        is_pinned: bool,
        token_count: int,
    ) -> MemoryItem:
        item = MemoryItem(
            workspace_id=workspace_id,
            contribution_id=contribution_id,
            category=category,
            title=title,
            content=content,
            tags_json=json.dumps(tags),
            status="active",
            confidence_score=confidence_score,
            is_pinned=is_pinned,
            token_count=token_count,
        )
        self.db.add(item)
        self.db.commit()
        self.db.refresh(item)
        return item

    def mark_superseded(
        self,
        memory: MemoryItem,
        *,
        superseded_by_id: int,
        reason: str,
    ) -> MemoryItem:
        memory.status = "superseded"
        memory.superseded_by_id = superseded_by_id
        memory.supersede_reason = reason
        self.db.commit()
        self.db.refresh(memory)
        return memory

    def restore_active(self, memory: MemoryItem) -> MemoryItem:
        memory.status = "active"
        memory.superseded_by_id = None
        memory.supersede_reason = None
        self.db.commit()
        self.db.refresh(memory)
        return memory

    def update(
        self,
        memory: MemoryItem,
        *,
        category: str | None = None,
        title: str | None = None,
        content: str | None = None,
        tags: list[str] | None = None,
        status: str | None = None,
        is_pinned: bool | None = None,
        token_count: int | None = None,
    ) -> MemoryItem:
        if category is not None:
            memory.category = category
        if title is not None:
            memory.title = title
        if content is not None:
            memory.content = content
        if tags is not None:
            memory.tags_json = json.dumps(tags)
        if status is not None:
            memory.status = status
        if is_pinned is not None:
            memory.is_pinned = is_pinned
        if token_count is not None:
            memory.token_count = token_count
        self.db.commit()
        self.db.refresh(memory)
        return memory

    def delete(self, memory: MemoryItem) -> None:
        self.db.delete(memory)
        self.db.commit()
