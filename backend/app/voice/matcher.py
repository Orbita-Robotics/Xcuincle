"""Recognized text -> voice trigger. Accent-insensitive, tolerant of small recognition errors."""
from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher

DEFAULT_THRESHOLD = 0.82


def normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    no_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    cleaned = re.sub(r"[^a-z0-9 ]", " ", no_accents.lower())
    return " ".join(cleaned.split())


def score(text: str, phrase: str) -> float:
    """Best similarity between the phrase and any window of the text with a similar word count."""
    t_words, p_words = normalize(text).split(), normalize(phrase).split()
    if not t_words or not p_words:
        return 0.0
    p = " ".join(p_words)
    best = 0.0
    for n in {max(1, len(p_words) - 1), len(p_words), len(p_words) + 1}:
        for i in range(0, max(1, len(t_words) - n + 1)):
            window = " ".join(t_words[i : i + n])
            best = max(best, SequenceMatcher(None, window, p).ratio())
    return best


def match(text: str, phrases: dict[str, str], threshold: float = DEFAULT_THRESHOLD) -> tuple[str, float] | None:
    """phrases maps trigger id -> phrase. Returns (trigger_id, score) of the best match, if any."""
    best: tuple[str, float] | None = None
    for trigger_id, phrase in phrases.items():
        s = score(text, phrase)
        if s >= threshold and (best is None or s > best[1]):
            best = (trigger_id, s)
    return best
