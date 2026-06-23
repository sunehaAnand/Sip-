import re
from collections import Counter

_STOPWORDS = {
    "the", "a", "an", "and", "or", "but", "if", "of", "to", "in", "on", "for",
    "with", "is", "are", "was", "were", "be", "been", "being", "this", "that",
    "it", "as", "at", "by", "from", "has", "have", "had", "not", "no", "its",
    "their", "his", "her", "they", "he", "she", "we", "you", "i",
}
_WORD_RE = re.compile(r"[a-zA-Z]{3,}")


def extract_keywords(text: str, max_keywords: int = 5) -> list[str]:
    """Deterministic frequency-based keyword extraction.

    Placeholder for the full M02 AI-assisted keyword pipeline (CLAUDE.md §6) —
    upstream adapters don't supply keywords yet, but the classification prompt
    expects them, so this gives a cheap, reproducible candidate list.
    """
    words = [w.lower() for w in _WORD_RE.findall(text) if w.lower() not in _STOPWORDS]
    counts = Counter(words)
    return [word for word, _ in counts.most_common(max_keywords)]
