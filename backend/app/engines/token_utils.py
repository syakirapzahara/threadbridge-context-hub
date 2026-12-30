import math
import re

STOPWORDS: frozenset[str] = frozenset(
    {
        # English
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
        "can", "could", "did", "do", "does", "for", "from", "had", "has", "have",
        "he", "her", "here", "him", "his", "how", "i", "if", "in", "into", "is",
        "it", "its", "just", "me", "more", "my", "no", "not", "now", "of", "on",
        "or", "our", "out", "she", "should", "so", "some", "that", "the", "their",
        "them", "then", "there", "these", "they", "this", "to", "too", "up", "us",
        "very", "was", "we", "were", "what", "when", "where", "which", "who",
        "will", "with", "would", "you", "your",
        # Indonesian
        "ada", "adalah", "agar", "akan", "aku", "atau", "bahwa", "bagi", "bisa",
        "buat", "dan", "dari", "dengan", "di", "itu", "jadi", "juga", "kami",
        "karena", "ke", "kita", "lagi", "lebih", "mau", "mereka", "nya", "oleh",
        "pada", "para", "saat", "saja", "sama", "saya", "sebagai", "sebuah",
        "secara", "sedang", "sehingga", "selain", "semua", "seperti", "sudah",
        "supaya", "tapi", "telah", "tentang", "tetapi", "tidak", "untuk", "yang",
        "yg", "dg", "dgn", "utk", "kalo", "kalau", "biar", "aja", "dong", "nih",
    }
)

_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9+#._-]*", re.IGNORECASE)


def estimate_tokens(text: str) -> int:
    """Estimate LLM token count deterministically (~4 chars per token)."""
    cleaned = text.strip()
    if not cleaned:
        return 0
    char_based = math.ceil(len(cleaned) / 4)
    word_based = math.ceil(len(cleaned.split()) * 1.3)
    return max(1, round((char_based + word_based) / 2))


def tokenize_keywords(text: str) -> list[str]:
    """Normalize text into meaningful lowercase keywords without stopwords."""
    raw_tokens = _TOKEN_RE.findall(text.lower())
    return [
        token.strip("._-")
        for token in raw_tokens
        if len(token.strip("._-")) >= 2 and token.strip("._-") not in STOPWORDS
    ]
