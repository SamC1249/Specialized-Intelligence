"""Cross-source dedup.

Two records are treated as the **same content** if they share:

  * a normalized title (lowercased, alphanumerics only), AND
  * the same duration bucket (floor to 15-second bins), AND
  * a non-empty, matching author.

Rationale for each clause:

  * Titles are the only free-text field every upstream provides and they
    tend to carry the actual dish/tutorial name. Normalization strips
    punctuation and reupload decorations ("[HD]", "(2019 re-up)").
  * Duration is upstream-reported, in seconds, and is the second-most
    reliable fingerprint. We bucket rather than exact-match because two
    re-encodes of the same source can differ by <1s.
  * Requiring a *non-empty* author is the guardrail against over-merging
    short, generic recipes posted by many unrelated authors. A record
    whose author is `None` is always its own fingerprint and can never
    collide with another source's record.

This is deliberately cheaper and more conservative than embedding-based
near-dup detection. When the corpus grows past ~1M records we can
layer a perceptual-hash step on top, scored against this baseline.
"""

from __future__ import annotations

import re
from collections import defaultdict
from collections.abc import Iterable

from specint.records import VideoRecord

_NON_ALNUM = re.compile(r"[^0-9a-z]+")
DURATION_BUCKET_S: float = 15.0

# Tokens that carry no content signal; stripped before fingerprinting so
# "File:Cooking_pasta_carbonara.webm" and
# "Cooking pasta carbonara (re-upload from Wikimedia Commons)" collapse.
_STOPWORDS: frozenset[str] = frozenset(
    {
        "a",
        "an",
        "and",
        "commons",
        "file",
        "from",
        "hd",
        "mirror",
        "mp4",
        "of",
        "ogv",
        "re",
        "reup",
        "reupload",
        "the",
        "to",
        "upload",
        "video",
        "webm",
        "wikimedia",
    }
)
_MIN_TOKENS = 2


def _content_tokens(title: str) -> tuple[str, ...]:
    tokens = [t for t in _NON_ALNUM.sub(" ", title.lower()).split() if t]
    content = [t for t in tokens if t not in _STOPWORDS and not t.isdigit()]
    return tuple(sorted(set(content)))


def _normalize_title(title: str) -> str:
    return " ".join(_content_tokens(title))


def fingerprint(record: VideoRecord) -> tuple[tuple[str, ...], int, str] | None:
    """Return a stable cross-source fingerprint, or `None` if the record
    lacks the minimum fields required to safely merge it with any other
    record (in which case it must be treated as unique)."""
    tokens = _content_tokens(record.title)
    author = (record.author or "").strip().lower()
    if len(tokens) < _MIN_TOKENS or not author or record.duration_s is None:
        return None
    bucket = int(record.duration_s // DURATION_BUCKET_S)
    return (tokens, bucket, author)


def group_by_fingerprint(
    records: Iterable[VideoRecord],
) -> dict[tuple[tuple[str, ...], int, str], list[VideoRecord]]:
    groups: dict[tuple[tuple[str, ...], int, str], list[VideoRecord]] = defaultdict(list)
    for r in records:
        fp = fingerprint(r)
        if fp is None:
            continue
        groups[fp].append(r)
    return dict(groups)


def cross_source_duplicate_ids(records: Iterable[VideoRecord]) -> set[str]:
    """IDs of records that share a fingerprint with at least one other
    record from a *different* source. First-seen (by source+id lexical
    order) wins and is NOT included in the returned set."""
    items = list(records)
    groups = group_by_fingerprint(items)
    losers: set[str] = set()
    for group in groups.values():
        sources = {r.source for r in group}
        if len(sources) < 2:
            continue
        winner = min(group, key=lambda r: (r.source, r.id))
        for r in group:
            if r.id != winner.id:
                losers.add(r.id)
    return losers


def count_unique(records: Iterable[VideoRecord]) -> tuple[int, int]:
    """Return `(n_unique, n_cross_source_dupes)` for a flat list."""
    items = list(records)
    losers = cross_source_duplicate_ids(items)
    return len(items) - len(losers), len(losers)
