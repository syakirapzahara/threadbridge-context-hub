from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.engines import (
    DeterministicMemoryExtractor,
    detect_decision_conflicts,
    parse_chat_content,
    parse_uploaded_bytes,
)
from app.models.contribution import Contribution
from app.repositories.contribution_repository import ContributionRepository
from app.repositories.memory_repository import MemoryRepository
from app.schemas.contribution import (
    ContributionIngestRequest,
    ContributionResponse,
    IngestResultResponse,
    SupersededNotice,
)
from app.services.memory_service import memory_to_engine_record, memory_to_response
from app.services.workspace_service import WorkspaceService


def _contribution_to_response(item: Contribution) -> ContributionResponse:
    return ContributionResponse(
        id=item.id,
        workspace_id=item.workspace_id,
        source_platform=item.source_platform,
        title=item.title,
        raw_token_count=item.raw_token_count,
        detected_format=item.detected_format,
        created_at=item.created_at,
    )


class IngestionService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workspace_service = WorkspaceService(db)
        self.contribution_repo = ContributionRepository(db)
        self.memory_repo = MemoryRepository(db)
        self.extractor = DeterministicMemoryExtractor()

    def list_contributions(self, workspace_id: int) -> list[ContributionResponse]:
        self.workspace_service.get_workspace(workspace_id)
        items = self.contribution_repo.list_by_workspace(workspace_id)
        return [_contribution_to_response(item) for item in items]

    def ingest_text(
        self, workspace_id: int, payload: ContributionIngestRequest
    ) -> IngestResultResponse:
        self.workspace_service.get_workspace(workspace_id)
        parsed = parse_chat_content(payload.raw_content)
        return self._persist_parsed_contribution(
            workspace_id=workspace_id,
            source_platform=payload.source_platform,
            title=payload.title.strip(),
            raw_content=payload.raw_content,
            parsed=parsed,
        )

    def ingest_upload(
        self,
        workspace_id: int,
        *,
        filename: str,
        file_bytes: bytes,
        source_platform: str,
        title: str | None = None,
    ) -> IngestResultResponse:
        self.workspace_service.get_workspace(workspace_id)
        if not file_bytes:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Uploaded file is empty.",
            )
        try:
            parsed = parse_uploaded_bytes(file_bytes, filename)
        except RuntimeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        return self._persist_parsed_contribution(
            workspace_id=workspace_id,
            source_platform=source_platform,
            title=(title or filename).strip()[:160],
            raw_content=parsed.cleaned_text,
            parsed=parsed,
        )

    def _persist_parsed_contribution(
        self,
        *,
        workspace_id: int,
        source_platform: str,
        title: str,
        raw_content: str,
        parsed,
    ) -> IngestResultResponse:
        contribution = self.contribution_repo.create(
            workspace_id=workspace_id,
            source_platform=source_platform,
            title=title,
            raw_content=raw_content,
            raw_token_count=parsed.raw_token_count,
            detected_format=parsed.detected_format,
        )

        drafts = self.extractor.extract(parsed)
        created_memories = []
        superseded_notices: list[SupersededNotice] = []

        # Track active decisions dynamically so conflicts are caught even within sequential drafts
        active_records = [
            memory_to_engine_record(m)
            for m in self.memory_repo.list_by_workspace(workspace_id, status="active")
        ]

        for draft in drafts:
            conflicts = detect_decision_conflicts(draft, active_records)
            new_memory = self.memory_repo.create(
                workspace_id=workspace_id,
                contribution_id=contribution.id,
                category=draft.category,
                title=draft.title,
                content=draft.content,
                tags=draft.tags,
                confidence_score=draft.confidence_score,
                is_pinned=False,
                token_count=draft.token_count,
            )
            created_memories.append(memory_to_response(new_memory))

            for conflict in conflicts:
                old_memory = self.memory_repo.get_by_id(conflict.existing_memory_id)
                if old_memory and old_memory.status == "active":
                    self.memory_repo.mark_superseded(
                        old_memory,
                        superseded_by_id=new_memory.id,
                        reason=conflict.reason,
                    )
                    superseded_notices.append(
                        SupersededNotice(
                            superseded_memory_id=old_memory.id,
                            superseded_by_id=new_memory.id,
                            reason=conflict.reason,
                            similarity_score=conflict.similarity_score,
                        )
                    )
                    active_records = [
                        rec for rec in active_records if rec.id != old_memory.id
                    ]

            active_records.append(memory_to_engine_record(new_memory))

        return IngestResultResponse(
            contribution=_contribution_to_response(contribution),
            extracted_memories=created_memories,
            superseded_conflicts=superseded_notices,
        )
