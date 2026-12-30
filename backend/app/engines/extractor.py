from abc import ABC, abstractmethod
import re

from app.engines.token_utils import estimate_tokens, tokenize_keywords
from app.engines.types import ExtractedMemoryDraft, MemoryCategory, ParsedContribution

_BULLET_PREFIX_RE = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9])")

_FILLER_EXACT: frozenset[str] = frozenset(
    {
        "halo", "hai", "hello", "hi", "thanks", "thank you", "terima kasih",
        "makasih", "oke", "ok", "siap", "noted", "got it", "sure", "baik",
        "mantap", "sip", "yes", "no", "ya", "tidak", "lanjut",
    }
)

_FILLER_PREFIXES: tuple[str, ...] = (
    "sure, here",
    "certainly",
    "of course",
    "great question",
    "terima kasih",
    "halo,",
    "hai,",
    "berikut adalah",
    "tentu,",
)

_DECISION_CUES: tuple[str, ...] = (
    "decided", "decision", "we will use", "we'll use", "switched to", "switch to",
    "migrate to", "migrated to", "moving to", "instead of", "chosen", "adopt",
    "architecture uses", "built with", "stack:",
    "diputuskan", "keputusan", "kita pakai", "pakai ", "gunakan ", "menggunakan ",
    "pindah dari", "pindah ke", "ganti ke", "ganti dari", "migrasi ke", "pilih ",
    "beralih ke", "bukan lagi",
)

_PREFERENCE_CUES: tuple[str, ...] = (
    "prefer", "avoid", "never ", "always ", "must not", "don't use", "do not use",
    "keep it", "style:", "convention:", "rule:",
    "hindari", "jangan ", "lebih suka", "selalu ", "wajib ", "pastikan tidak",
    "tanpa ", "preferensi", "standar ui", "gaya ",
)

_OPEN_TASK_CUES: tuple[str, ...] = (
    "todo", "to-do", "next step", "pending", "remaining", "need to ", "needs to ",
    "should implement", "haven't ", "not yet", "follow up", "follow-up", "action item",
    "belum ", "selanjutnya", "berikutnya", "perlu buat", "perlu tambah", "harus dibuat",
    "tugas:", "pr:", "masih kurang", "nanti tambahkan",
)

_KNOWN_TECH_TAGS: dict[str, tuple[str, ...]] = {
    "fastapi": ("fastapi",),
    "python": ("python", "pytest", "pydantic"),
    "react": ("react", "vite", "jsx", "tsx"),
    "typescript": ("typescript", "ts"),
    "tailwind": ("tailwind", "tailwindcss"),
    "sqlite": ("sqlite",),
    "postgresql": ("postgres", "postgresql"),
    "mysql": ("mysql",),
    "sql-server": ("sql server", "sqlserver", "mssql"),
    "mongodb": ("mongodb", "mongo"),
    "sqlalchemy": ("sqlalchemy", "sqlmodel"),
    "docker": ("docker", "dockerfile"),
    "auth": ("jwt", "oauth", "auth", "authentication", "login"),
    "api": ("rest", "endpoint", "api", "swagger", "openapi"),
    "deployment": ("vercel", "netlify", "railway", "render", "deploy"),
    "retrieval": ("tf-idf", "tfidf", "cosine", "retrieval", "embedding", "rag"),
}


class BaseMemoryExtractor(ABC):
    """Strategy interface so local deterministic and LLM extractors are interchangeable."""

    @abstractmethod
    def extract(self, contribution: ParsedContribution) -> list[ExtractedMemoryDraft]:
        raise NotImplementedError


def _split_candidate_statements(contribution: ParsedContribution) -> list[str]:
    candidates: list[str] = []
    for turn in contribution.turns:
        if turn.role == "system":
            continue
        lines = turn.content.splitlines()
        for line in lines:
            cleaned = _BULLET_PREFIX_RE.sub("", line).strip()
            if not cleaned:
                continue
            # Preserve markdown/code headings that are short, split long paragraphs by sentence
            if len(cleaned) > 220:
                parts = _SENTENCE_SPLIT_RE.split(cleaned)
                candidates.extend(part.strip() for part in parts if part.strip())
            else:
                candidates.append(cleaned)
    return candidates


def _is_filler(statement: str) -> bool:
    lowered = statement.lower().strip(" .!?,;:-")
    if len(lowered) < 12:
        return True
    if lowered in _FILLER_EXACT:
        return True
    if lowered.endswith("?") and not any(cue in lowered for cue in _OPEN_TASK_CUES):
        return True
    return any(lowered.startswith(prefix) for prefix in _FILLER_PREFIXES)


def _classify_statement(statement: str) -> tuple[MemoryCategory, float] | None:
    lowered = f" {statement.lower()} "

    # Priority order: open_task -> preference -> decision -> fact
    if any(cue in lowered for cue in _OPEN_TASK_CUES):
        return "open_task", 0.86
    if any(cue in lowered for cue in _PREFERENCE_CUES):
        return "preference", 0.85
    if any(cue in lowered for cue in _DECISION_CUES):
        return "decision", 0.88

    # Substantive technical or project context qualifies as a fact
    keywords = tokenize_keywords(statement)
    if len(keywords) >= 4:
        return "fact", 0.72
    return None


def _extract_tags(statement: str) -> list[str]:
    lowered = statement.lower()
    tags: list[str] = []
    for tag, aliases in _KNOWN_TECH_TAGS.items():
        if any(alias in lowered for alias in aliases):
            tags.append(tag)
    if not tags:
        # Fallback to top 2 meaningful keywords
        seen: list[str] = []
        for kw in tokenize_keywords(statement):
            if kw not in seen:
                seen.append(kw)
            if len(seen) == 2:
                break
        tags = seen
    return tags[:4]


def _make_title(statement: str, category: MemoryCategory) -> str:
    cleaned = re.sub(r"^(?:TODO|To-Do|Keputusan|Decision|Preferensi|Preference|Catatan|Note)\s*:\s*", "", statement, flags=re.IGNORECASE).strip()
    words = cleaned.split()
    if len(words) <= 9:
        title = cleaned
    else:
        title = " ".join(words[:9]).rstrip(",;:") + "..."

    if len(title) > 90:
        title = title[:87].rstrip() + "..."
    return title or f"Untitled {category.replace('_', ' ')}"


def _jaccard_similarity(tokens_a: set[str], tokens_b: set[str]) -> float:
    if not tokens_a or not tokens_b:
        return 0.0
    union = tokens_a | tokens_b
    return len(tokens_a & tokens_b) / len(union)


class DeterministicMemoryExtractor(BaseMemoryExtractor):
    """Zero-cost, offline, deterministic extractor with bilingual ID + EN rules."""

    def __init__(self, max_items: int = 20) -> None:
        self.max_items = max_items

    def extract(self, contribution: ParsedContribution) -> list[ExtractedMemoryDraft]:
        statements = _split_candidate_statements(contribution)
        drafts: list[ExtractedMemoryDraft] = []
        seen_token_sets: list[set[str]] = []

        for statement in statements:
            if _is_filler(statement):
                continue

            classified = _classify_statement(statement)
            if classified is None:
                continue

            category, confidence = classified
            token_set = set(tokenize_keywords(statement))
            if not token_set:
                continue

            # Deduplicate near-identical statements within the same contribution
            if any(_jaccard_similarity(token_set, prev) >= 0.78 for prev in seen_token_sets):
                continue

            seen_token_sets.append(token_set)
            drafts.append(
                ExtractedMemoryDraft(
                    category=category,
                    title=_make_title(statement, category),
                    content=statement,
                    tags=_extract_tags(statement),
                    confidence_score=confidence,
                    token_count=estimate_tokens(statement),
                )
            )

            if len(drafts) >= self.max_items:
                break

        return drafts
