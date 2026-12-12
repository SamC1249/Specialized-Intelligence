"""Lightweight, dependency-free language-signal heuristics.

Metadata-only language detection — we are ranking millions of records
before deciding what to actually download, so we cannot afford a real
LID model here. The goal is a fast *signal*, not a definitive label.

`english_signal(text)` returns a float in [0, 1]:
  - 0.0  : no text at all, or text is dominated by non-latin characters
           without any English function words.
  - 1.0  : text contains a strong density of common English function
           words and is dominated by latin letters.
  - 0.5  : latin letters but no strong English markers (could be any
           romance/germanic language).

`known_language_signal(record)` combines a declared BCP-47 language tag
with the text-based signal. Declared language wins when present.
"""

from __future__ import annotations

import re

from specint.records import VideoRecord

_WORD_RE = re.compile(r"[a-z']+")

ENGLISH_STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "but",
        "by",
        "for",
        "from",
        "has",
        "have",
        "how",
        "i",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "we",
        "what",
        "when",
        "where",
        "which",
        "while",
        "with",
        "you",
        "your",
        "all",
        "about",
        "into",
        "over",
        "then",
        "than",
        "them",
        "they",
        "will",
    }
)


def _latin_ratio(text: str) -> float:
    if not text:
        return 0.0
    letters = [c for c in text if c.isalpha()]
    if not letters:
        return 0.0
    latin = sum(1 for c in letters if "a" <= c.lower() <= "z")
    return latin / len(letters)


def english_signal(text: str) -> float:
    if not text:
        return 0.0
    words = _WORD_RE.findall(text.lower())
    if not words:
        return 0.0
    stop_hits = sum(1 for w in words if w in ENGLISH_STOPWORDS)
    density = stop_hits / max(len(words), 1)
    latin = _latin_ratio(text)
    if latin < 0.5:
        return 0.0
    if density >= 0.05:
        return min(1.0, 0.5 + density * 5)
    return 0.5


def known_language_signal(record: VideoRecord) -> float:
    if record.language:
        return 1.0 if record.language.lower().startswith("en") else 0.6
    text = " ".join([record.title, record.description, *record.recipe_steps])
    return english_signal(text)
