from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.memory import MemoryResponse


class HandoffCreateRequest(BaseModel):
    query: str = Field(..., min_length=2, max_length=2000)
    top_k: int = Field(default=8, ge=1, le=25)
    max_tokens: int | None = Field(default=None, ge=100, le=8000)


class RetrievedMemoryResponse(BaseModel):
    memory: MemoryResponse
    relevance_score: float


class HandoffResponse(BaseModel):
    id: int
    workspace_id: int
    query: str
    selected_memories: list[RetrievedMemoryResponse] = Field(default_factory=list)
    selected_memory_ids: list[int] = Field(default_factory=list)
    generated_prompt: str
    raw_context_tokens: int
    handoff_tokens: int
    tokens_saved: int
    saved_percentage: float
    created_at: datetime
