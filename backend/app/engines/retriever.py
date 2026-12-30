from collections import Counter
import math

from app.engines.token_utils import estimate_tokens, tokenize_keywords
from app.engines.types import MemoryRecord, RetrievedMemory

_CATEGORY_BOOST: dict[str, float] = {
    "preference": 0.08,
    "decision": 0.06,
    "open_task": 0.03,
    "fact": 0.0,
}


def _compute_tf(tokens: list[str]) -> dict[str, float]:
    if not tokens:
        return {}
    counts = Counter(tokens)
    total = float(len(tokens))
    return {term: count / total for term, count in counts.items()}


def _cosine_similarity(vec_a: dict[str, float], vec_b: dict[str, float]) -> float:
    if not vec_a or not vec_b:
        return 0.0
    common = set(vec_a.keys()) & set(vec_b.keys())
    dot = sum(vec_a[term] * vec_b[term] for term in common)
    norm_a = math.sqrt(sum(v * v for v in vec_a.values()))
    norm_b = math.sqrt(sum(v * v for v in vec_b.values()))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def retrieve_relevant_memories(
    query: str,
    memories: list[MemoryRecord],
    *,
    top_k: int = 8,
    max_tokens: int | None = None,
) -> list[RetrievedMemory]:
    """Rank active memories using smoothed TF-IDF + Cosine Similarity + priority boosts."""
    active_memories = [m for m in memories if m.status == "active"]
    if not active_memories:
        return []

    query_tokens = tokenize_keywords(query)
    doc_tokens_list = [
        tokenize_keywords(f"{m.title} {m.content} {' '.join(m.tags)}")
        for m in active_memories
    ]

    # Build smoothed IDF across active memories + query
    corpus = doc_tokens_list + ([query_tokens] if query_tokens else [])
    num_docs = len(corpus)
    doc_freq: Counter[str] = Counter()
    for tokens in corpus:
        for term in set(tokens):
            doc_freq[term] += 1

    idf = {
        term: math.log((num_docs + 1) / (freq + 1)) + 1.0
        for term, freq in doc_freq.items()
    }

    query_tf = _compute_tf(query_tokens)
    query_vec = {term: tf * idf.get(term, 1.0) for term, tf in query_tf.items()}

    scored: list[RetrievedMemory] = []
    for memory, doc_tokens in zip(active_memories, doc_tokens_list):
        doc_tf = _compute_tf(doc_tokens)
        doc_vec = {term: tf * idf.get(term, 1.0) for term, tf in doc_tf.items()}

        cosine = _cosine_similarity(query_vec, doc_vec) if query_tokens else 0.0
        pin_boost = 0.25 if memory.is_pinned else 0.0
        category_boost = _CATEGORY_BOOST.get(memory.category, 0.0)

        # Keep base score bounded and interpretable
        final_score = round(min(1.0, cosine + pin_boost + category_boost), 4)
        scored.append(RetrievedMemory(memory=memory, relevance_score=final_score))

    # Sort by relevance score descending, then pinned first, then newer id first
    scored.sort(
        key=lambda item: (item.relevance_score, item.memory.is_pinned, item.memory.id),
        reverse=True,
    )

    selected: list[RetrievedMemory] = []
    used_tokens = 0
    for item in scored:
        if len(selected) >= top_k:
            break
        item_tokens = item.memory.token_count or estimate_tokens(item.memory.content)
        if max_tokens is not None and selected and (used_tokens + item_tokens) > max_tokens:
            continue
        selected.append(item)
        used_tokens += item_tokens

    return selected
