from app.engines.token_utils import tokenize_keywords
from app.engines.types import ConflictMatch, ExtractedMemoryDraft, MemoryRecord

# Domain slots represent mutually exclusive architectural choices.
_TECH_DOMAINS: dict[str, tuple[str, ...]] = {
    "database": ("mysql", "postgresql", "postgres", "sqlite", "sql server", "sqlserver", "mssql", "mongodb", "oracle", "mariadb"),
    "backend_framework": ("fastapi", "django", "flask", "express", "nestjs", "asp.net", "spring boot", "laravel"),
    "frontend_framework": ("react", "vue", "angular", "svelte", "next.js", "nextjs", "nuxt"),
    "styling": ("tailwind", "tailwindcss", "bootstrap", "material ui", "mui", "chakra", "styled-components"),
    "orm": ("sqlalchemy", "sqlmodel", "prisma", "typeorm", "sequelize", "entity framework", "drizzle"),
    "auth": ("jwt", "session cookie", "oauth", "firebase auth", "auth0", "clerk", "supabase auth"),
    "hosting": ("vercel", "netlify", "railway", "render", "fly.io", "aws", "gcp", "azure", "heroku"),
    "state_management": ("redux", "zustand", "recoil", "jotai", "mobx", "context api", "tanstack query"),
}

_REVISION_SIGNALS: tuple[str, ...] = (
    "pindah dari", "pindah ke", "ganti dari", "ganti ke", "migrasi ke",
    "beralih ke", "bukan lagi", "revisi", "ubah dari", "ubah ke",
    "switch to", "switched to", "switched from", "migrate to", "migrated from",
    "replace", "replacing", "instead of", "drop ", "no longer use", "move from",
)


def _detect_domain_mentions(text: str) -> dict[str, set[str]]:
    lowered = text.lower()
    mentions: dict[str, set[str]] = {}
    for domain, choices in _TECH_DOMAINS.items():
        matched = {choice for choice in choices if choice in lowered}
        if matched:
            mentions[domain] = matched
    return mentions


def _has_revision_signal(text: str) -> bool:
    lowered = text.lower()
    return any(signal in lowered for signal in _REVISION_SIGNALS)


def detect_decision_conflicts(
    new_draft: ExtractedMemoryDraft,
    existing_memories: list[MemoryRecord],
) -> list[ConflictMatch]:
    """Detect active decisions superseded by a newly extracted decision."""
    if new_draft.category != "decision":
        return []

    new_text = f"{new_draft.title} {new_draft.content}"
    new_domains = _detect_domain_mentions(new_text)
    new_tokens = set(tokenize_keywords(new_text))
    has_revision = _has_revision_signal(new_text)

    matches: list[ConflictMatch] = []

    for memory in existing_memories:
        if memory.status != "active" or memory.category != "decision":
            continue

        old_text = f"{memory.title} {memory.content}"
        old_domains = _detect_domain_mentions(old_text)
        old_tokens = set(tokenize_keywords(old_text))

        overlap = new_tokens & old_tokens
        union = new_tokens | old_tokens
        jaccard = (len(overlap) / len(union)) if union else 0.0

        # Check 1: Same technical domain with a different technology choice
        shared_domains = set(new_domains.keys()) & set(old_domains.keys())
        conflict_reason: str | None = None
        score = jaccard

        for domain in shared_domains:
            old_choices = old_domains[domain]
            new_choices = new_domains[domain]
            # Revision when new statement introduces a different choice in the same slot
            # (or explicitly mentions moving from old choice to a new one)
            if new_choices != old_choices and (new_choices - old_choices):
                old_label = ", ".join(sorted(old_choices))
                new_label = ", ".join(sorted(new_choices - old_choices))
                conflict_reason = (
                    f"Revises {domain.replace('_', ' ')} decision ({old_label} -> {new_label})."
                )
                score = max(score, 0.85 if has_revision else 0.72)
                break

        # Check 2: Explicit revision wording + strong topic overlap even outside predefined tech slots
        if conflict_reason is None and has_revision and jaccard >= 0.30 and len(overlap) >= 2:
            conflict_reason = (
                f"Explicit revision wording detected with overlapping topic keywords: "
                f"{', '.join(sorted(list(overlap))[:4])}."
            )
            score = max(score, round(min(0.9, jaccard + 0.35), 2))

        if conflict_reason is not None:
            matches.append(
                ConflictMatch(
                    existing_memory_id=memory.id,
                    reason=conflict_reason,
                    similarity_score=round(score, 3),
                )
            )

    matches.sort(key=lambda item: item.similarity_score, reverse=True)
    return matches
