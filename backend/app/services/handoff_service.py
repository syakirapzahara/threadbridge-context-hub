import json

from sqlalchemy.orm import Session

from app.engines import build_handoff_pack, retrieve_relevant_memories
from app.repositories.contribution_repository import ContributionRepository
from app.repositories.handoff_repository import HandoffRepository
from app.repositories.memory_repository import MemoryRepository
from app.schemas.handoff import (
    HandoffCreateRequest,
    HandoffResponse,
    RetrievedMemoryResponse,
)
from app.services.memory_service import memory_to_engine_record, memory_to_response
from app.services.workspace_service import WorkspaceService


class HandoffService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.workspace_service = WorkspaceService(db)
        self.memory_repo = MemoryRepository(db)
        self.contribution_repo = ContributionRepository(db)
        self.handoff_repo = HandoffRepository(db)

    def generate_handoff(
        self, workspace_id: int, payload: HandoffCreateRequest
    ) -> HandoffResponse:
        workspace = self.workspace_service.get_workspace(workspace_id)
        all_memories = self.memory_repo.list_by_workspace(workspace_id)
        memory_by_id = {m.id: m for m in all_memories}

        engine_records = [memory_to_engine_record(m) for m in all_memories]
        retrieved = retrieve_relevant_memories(
            payload.query,
            engine_records,
            top_k=payload.top_k,
            max_tokens=payload.max_tokens,
        )

        raw_context_tokens = self.contribution_repo.total_raw_tokens(workspace_id)
        if raw_context_tokens == 0:
            raw_context_tokens = sum(m.token_count for m in all_memories)

        draft = build_handoff_pack(
            workspace_name=workspace.name,
            workspace_description=workspace.description,
            query=payload.query,
            retrieved_memories=retrieved,
            raw_context_tokens=raw_context_tokens,
        )

        selected_ids = [item.memory.id for item in draft.selected_memories]
        saved = self.handoff_repo.create(
            workspace_id=workspace_id,
            query=draft.query,
            selected_memory_ids=selected_ids,
            generated_prompt=draft.generated_prompt,
            raw_context_tokens=draft.raw_context_tokens,
            handoff_tokens=draft.handoff_tokens,
            tokens_saved=draft.tokens_saved,
            saved_percentage=draft.saved_percentage,
        )

        selected_responses = [
            RetrievedMemoryResponse(
                memory=memory_to_response(memory_by_id[item.memory.id]),
                relevance_score=item.relevance_score,
            )
            for item in draft.selected_memories
            if item.memory.id in memory_by_id
        ]

        return HandoffResponse(
            id=saved.id,
            workspace_id=saved.workspace_id,
            query=saved.query,
            selected_memories=selected_responses,
            selected_memory_ids=selected_ids,
            generated_prompt=saved.generated_prompt,
            raw_context_tokens=saved.raw_context_tokens,
            handoff_tokens=saved.handoff_tokens,
            tokens_saved=saved.tokens_saved,
            saved_percentage=saved.saved_percentage,
            created_at=saved.created_at,
        )

    def list_handoffs(self, workspace_id: int) -> list[HandoffResponse]:
        self.workspace_service.get_workspace(workspace_id)
        packs = self.handoff_repo.list_by_workspace(workspace_id)
        results: list[HandoffResponse] = []
        for pack in packs:
            try:
                ids = json.loads(pack.selected_memory_ids_json)
            except json.JSONDecodeError:
                ids = []
            results.append(
                HandoffResponse(
                    id=pack.id,
                    workspace_id=pack.workspace_id,
                    query=pack.query,
                    selected_memories=[],
                    selected_memory_ids=ids,
                    generated_prompt=pack.generated_prompt,
                    raw_context_tokens=pack.raw_context_tokens,
                    handoff_tokens=pack.handoff_tokens,
                    tokens_saved=pack.tokens_saved,
                    saved_percentage=pack.saved_percentage,
                    created_at=pack.created_at,
                )
            )
        return results
