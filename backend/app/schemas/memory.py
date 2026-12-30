from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

MemoryCategoryLiteral = Literal["fact", "decision", "preference", "open_task"]
MemoryStatusLiteral = Literal["active", "superseded", "resolved", "archived"]


class MemoryCreate(BaseModel):
    category: MemoryCategoryLiteral
    title: str = Field(..., min_length=2, max_length=160)
    content: str = Field(..., min_length=4, max_length=4000)
    tags: list[str] = Field(default_factory=list)
    is_pinned: bool = False

    @field_validator("title", "content")
    @classmethod
    def strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned


class MemoryUpdate(BaseModel):
    category: MemoryCategoryLiteral | None = None
    title: str | None = Field(default=None, min_length=2, max_length=160)
    content: str | None = Field(default=None, min_length=4, max_length=4000)
    tags: list[str] | None = None
    status: MemoryStatusLiteral | None = None
    is_pinned: bool | None = None


class MemoryResponse(BaseModel):
    id: int
    workspace_id: int
    contribution_id: int | None = None
    category: MemoryCategoryLiteral
    title: str
    content: str
    tags: list[str] = Field(default_factory=list)
    status: MemoryStatusLiteral
    superseded_by_id: int | None = None
    supersede_reason: str | None = None
    confidence_score: float
    is_pinned: bool
    token_count: int
    created_at: datetime
    updated_at: datetime


class ConflictResolutionRequest(BaseModel):
    action: Literal["restore_active", "confirm_superseded"]
