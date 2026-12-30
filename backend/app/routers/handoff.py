from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.handoff import HandoffCreateRequest, HandoffResponse
from app.services.handoff_service import HandoffService

router = APIRouter(prefix="/workspaces/{workspace_id}", tags=["Handoff"])


@router.post("/handoff", response_model=HandoffResponse, status_code=status.HTTP_201_CREATED)
def generate_handoff(
    workspace_id: int,
    payload: HandoffCreateRequest,
    db: Session = Depends(get_db),
) -> HandoffResponse:
    return HandoffService(db).generate_handoff(workspace_id, payload)


@router.get("/handoffs", response_model=list[HandoffResponse])
def list_handoffs(
    workspace_id: int,
    db: Session = Depends(get_db),
) -> list[HandoffResponse]:
    return HandoffService(db).list_handoffs(workspace_id)
