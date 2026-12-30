from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.memory import MemoryResponse

SourcePlatformLiteral = Literal["chatgpt", "claude", "gemini", "manual", "internal_chat"]


class ContributionIngestRequest(BaseModel):
    source_platform: SourcePlatformLiteral = "chatgpt"
    title: str = Field(..., min_length=2, max_length=160)
    raw_content: str = Field(..., min_length=5)


class ContributionResponse(BaseModel):
    id: int
    workspace_id: int
    source_platform: str
    title: str
    raw_token_count: int
    detected_format: str
    created_at: datetime


class SupersededNotice(BaseModel):
    superseded_memory_id: int
    superseded_by_id: int
    reason: str
    similarity_score: float


class IngestResultResponse(BaseModel):
    contribution: ContributionResponse
    extracted_memories: list[MemoryResponse]
    superseded_conflicts: list[SupersededNotice]
