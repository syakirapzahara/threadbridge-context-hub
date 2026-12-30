from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ChatProviderLiteral = Literal["local", "gemini", "openrouter"]


class ChatSendRequest(BaseModel):
    message: str = Field(..., min_length=2, max_length=4000)
    provider: ChatProviderLiteral = "local"
    api_key: str | None = None
    model: str | None = None
    top_k: int = Field(default=6, ge=1, le=15)
    save_as_contribution: bool = False


class ChatMessageResponse(BaseModel):
    id: int
    workspace_id: int
    role: str
    provider: str
    content: str
    used_memory_ids: list[int] = Field(default_factory=list)
    created_at: datetime


class ChatTurnResponse(BaseModel):
    user_message: ChatMessageResponse
    assistant_message: ChatMessageResponse
    fallback_used: bool = False
    fallback_reason: str | None = None
