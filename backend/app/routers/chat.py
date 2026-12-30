from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.chat import ChatMessageResponse, ChatSendRequest, ChatTurnResponse
from app.services.chat_service import ChatService

router = APIRouter(prefix="/workspaces/{workspace_id}/chat", tags=["Chat"])


@router.get("", response_model=list[ChatMessageResponse])
def list_chat_messages(
    workspace_id: int,
    db: Session = Depends(get_db),
) -> list[ChatMessageResponse]:
    return ChatService(db).list_messages(workspace_id)


@router.post("", response_model=ChatTurnResponse, status_code=status.HTTP_201_CREATED)
def send_chat_message(
    workspace_id: int,
    payload: ChatSendRequest,
    db: Session = Depends(get_db),
) -> ChatTurnResponse:
    return ChatService(db).send_message(workspace_id, payload)
