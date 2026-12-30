import json

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.engines import (
    ExtractedMemoryDraft,
    MemoryRecord,
    detect_decision_conflicts,
    estimate_tokens,
)
from app.models.memory_item import MemoryItem
from app.repositories.memory_repository import MemoryRepository
from app.schemas.memory import (
    ConflictResolutionRequest,
    MemoryCreate,
    MemoryResponse,
    MemoryUpdate,
)
from app.services.workspace_service import WorkspaceService


def memory_to_response(item: MemoryItem) -> MemoryResponse:
    try:
        tags = json.loads(item.tags_json) if item.tags_json else []
    except json.JSONDecodeError:
        tags = []
    return MemoryResponse(
        id=item.id,
        workspace_id=item.workspace_id,
        contribution_id=item.contribution_id,
        category=item.category,  # type: ignore[arg-type]
        title=item.title,
        content=item.content,
        tags=tags,
        status=item.status,  # type: ignore[arg-type]
        superseded_by_id=item.superseded_by_id,
        supersede_reason=item.supersede_reason,
        confidence_score=item.confidence_score,
        is_pinned=item.is_pinned,
        token_count=item.token_count,
        created_at=item.created_at,
        updated_at=item.updated_at,
    )


def memory_to_engine_record(item: MemoryItem) -> MemoryRecord:
    try:
        tags = json.loads(item.tags_json) if item.tags_json else []
    except json.JSONDecodeError:
        tags = []
    return MemoryRecord(
        id=item.id,
        category=item.category,  # type: ignore[arg-type]
        title=item.title,
        content=item.content,
        tags=tags,
        status=item.status,  # type: ignore[arg-type]
        is_pinned=item.is_pinned,
        token_count=item.token_count,
        created_at=item.created_at,
    )


class MemoryService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repository = MemoryRepository(db)
        self.workspace_service = WorkspaceService(db)

    def list_memories(
        self,
        workspace_id: int,
        *,
        category: str | None = None,
        status_filter: str | None = None,
        search_query: str | None = None,
    ) -> list[MemoryResponse]:
        self.workspace_service.get_workspace(workspace_id)
        items = self.repository.list_by_workspace(
            workspace_id,
            category=category,
            status=status_filter,
            search_query=search_query,
        )
        return [memory_to_response(item) for item in items]

    def get_memory_or_404(self, memory_id: int) -> MemoryItem:
        item = self.repository.get_by_id(memory_id)
        if item is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Memory item with id {memory_id} was not found.",
            )
        return item

    def create_manual_memory(self, workspace_id: int, payload: MemoryCreate) -> MemoryResponse:
        self.workspace_service.get_workspace(workspace_id)
        existing_active = [
            memory_to_engine_record(m)
            for m in self.repository.list_by_workspace(workspace_id, status="active")
        ]

        created = self.repository.create(
            workspace_id=workspace_id,
            contribution_id=None,
            category=payload.category,
            title=payload.title,
            content=payload.content,
            tags=payload.tags,
            confidence_score=1.0,
            is_pinned=payload.is_pinned,
            token_count=estimate_tokens(payload.content),
        )

        if payload.category == "decision":
            draft = ExtractedMemoryDraft(
                category="decision",
                title=payload.title,
                content=payload.content,
                tags=payload.tags,
            )
            for conflict in detect_decision_conflicts(draft, existing_active):
                old_item = self.repository.get_by_id(conflict.existing_memory_id)
                if old_item and old_item.status == "active":
                    self.repository.mark_superseded(
                        old_item,
                        superseded_by_id=created.id,
                        reason=conflict.reason,
                    )

        return memory_to_response(created)

    def update_memory(self, memory_id: int, payload: MemoryUpdate) -> MemoryResponse:
        item = self.get_memory_or_404(memory_id)
        new_token_count = (
            estimate_tokens(payload.content) if payload.content is not None else None
        )
        updated = self.repository.update(
            item,
            category=payload.category,
            title=payload.title,
            content=payload.content,
            tags=payload.tags,
            status=payload.status,
            is_pinned=payload.is_pinned,
            token_count=new_token_count,
        )
        return memory_to_response(updated)

    def delete_memory(self, memory_id: int) -> None:
        item = self.get_memory_or_404(memory_id)
        self.repository.delete(item)

    def resolve_conflict(
        self, memory_id: int, payload: ConflictResolutionRequest
    ) -> MemoryResponse:
        item = self.get_memory_or_404(memory_id)
        if payload.action == "restore_active":
            restored = self.repository.restore_active(item)
            return memory_to_response(restored)
        return memory_to_response(item)
