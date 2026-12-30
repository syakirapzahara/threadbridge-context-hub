from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

MemoryCategory = Literal["fact", "decision", "preference", "open_task"]
MemoryStatus = Literal["active", "superseded", "resolved", "archived"]


@dataclass(slots=True)
class ParsedTurn:
    role: str
    content: str


@dataclass(slots=True)
class ParsedContribution:
    turns: list[ParsedTurn]
    cleaned_text: str
    raw_token_count: int
    detected_format: str


@dataclass(slots=True)
class ExtractedMemoryDraft:
    category: MemoryCategory
    title: str
    content: str
    tags: list[str] = field(default_factory=list)
    confidence_score: float = 0.75
    token_count: int = 0


@dataclass(slots=True)
class MemoryRecord:
    id: int
    category: MemoryCategory
    title: str
    content: str
    tags: list[str] = field(default_factory=list)
    status: MemoryStatus = "active"
    is_pinned: bool = False
    token_count: int = 0
    created_at: datetime | None = None


@dataclass(slots=True)
class ConflictMatch:
    existing_memory_id: int
    reason: str
    similarity_score: float


@dataclass(slots=True)
class RetrievedMemory:
    memory: MemoryRecord
    relevance_score: float


@dataclass(slots=True)
class HandoffPackDraft:
    query: str
    selected_memories: list[RetrievedMemory]
    generated_prompt: str
    raw_context_tokens: int
    handoff_tokens: int
    tokens_saved: int
    saved_percentage: float
