from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.memory import (
    ConflictResolutionRequest,
    MemoryCreate,
    MemoryResponse,
    MemoryUpdate,
)
from app.services.memory_service import MemoryService

router = APIRouter(tags=["Memories"])


@router.get("/workspaces/{workspace_id}/memories", response_model=list[MemoryResponse])
def list_workspace_memories(
    workspace_id: int,
    category: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    q: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[MemoryResponse]:
    return MemoryService(db).list_memories(
        workspace_id,
        category=category,
        status_filter=status_filter,
        search_query=q,
    )


@router.post(
    "/workspaces/{workspace_id}/memories",
    response_model=MemoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_workspace_memory(
    workspace_id: int,
    payload: MemoryCreate,
    db: Session = Depends(get_db),
) -> MemoryResponse:
    return MemoryService(db).create_manual_memory(workspace_id, payload)


@router.patch("/memories/{memory_id}", response_model=MemoryResponse)
def update_memory(
    memory_id: int,
    payload: MemoryUpdate,
    db: Session = Depends(get_db),
) -> MemoryResponse:
    return MemoryService(db).update_memory(memory_id, payload)


@router.delete("/memories/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(
    memory_id: int,
    db: Session = Depends(get_db),
) -> Response:
    MemoryService(db).delete_memory(memory_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/memories/{memory_id}/resolve-conflict", response_model=MemoryResponse)
def resolve_memory_conflict(
    memory_id: int,
    payload: ConflictResolutionRequest,
    db: Session = Depends(get_db),
) -> MemoryResponse:
    return MemoryService(db).resolve_conflict(memory_id, payload)
