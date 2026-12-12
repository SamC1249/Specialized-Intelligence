"""Cross-source deduplication.

Two different sources (e.g. Wikimedia Commons API vs Commons category
listing, or a PeerTube instance that mirrors an Archive.org item) can
return the *same* underlying video. For yield estimates and training-set
sizing we must count each underlying work once.

We use a cheap two-stage match:

1. **Normalized URL equality.** Strip scheme, drop `www.`, drop
   fragment, drop tracking query params, and lower-case. Any two records
   whose `url` *or* `media_url` collides after normalization are duplicates.

2. **Title-shingle Jaccard.** Lower-case, strip punctuation, split on
   whitespace, take word trigrams. Two records with Jaccard >=
   `TITLE_JACCARD_THRESHOLD` AND whose durations agree within 10% are
   duplicates. The duration guard avoids collapsing a "roast chicken"
   trailer and the full "roast chicken" video of the same channel.

When duplicates are found we keep the record with the highest
`quality_score` (ties broken by lexicographic source slug for
determinism). This policy is deliberately simple — it is auditable and
fully offline-testable. Fancier perceptual hashes belong in a later PR
once we ingest frames.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from urllib.parse import urlparse

from specint.records import VideoRecord

TITLE_JACCARD_THRESHOLD = 0.7
DURATION_TOLERANCE = 0.10

_TRACKING_PARAMS = frozenset(
    {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "gclid", "fbclid"}
)
_PUNCT_RE = re.compile(r"[^\w\s]+", re.UNICODE)


def normalize_url(url: str | None) -> str:
    if not url:
        return ""
    try:
        parsed = urlparse(str(url))
    except ValueError:
        return str(url).lower()
    host = (parsed.netloc or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = (parsed.path or "").rstrip("/").lower()
    qparts = []
    if parsed.query:
        for pair in parsed.query.split("&"):
            key, _, _ = pair.partition("=")
            if key and key.lower() not in _TRACKING_PARAMS:
                qparts.append(pair.lower())
    query = "&".join(sorted(qparts))
    base = f"{host}{path}"
    return f"{base}?{query}" if query else base


def _title_trigrams(title: str) -> frozenset[tuple[str, str, str]]:
    cleaned = _PUNCT_RE.sub(" ", (title or "").lower())
    tokens = [t for t in cleaned.split() if t]
    if len(tokens) < 3:
        return frozenset({(t, "", "") for t in tokens})
    return frozenset(zip(tokens, tokens[1:], tokens[2:], strict=False))


def _jaccard(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 0.0
    inter = len(a & b)
    union = len(a | b)
    return inter / union if union else 0.0


def _duration_match(a: float | None, b: float | None) -> bool:
    if a is None or b is None:
        return True  # cannot refute a match without data
    if a <= 0 or b <= 0:
        return True
    hi = max(a, b)
    lo = min(a, b)
    return (hi - lo) / hi <= DURATION_TOLERANCE


def _pick_winner(a: VideoRecord, b: VideoRecord) -> VideoRecord:
    qa = a.quality_score or 0.0
    qb = b.quality_score or 0.0
    if qa != qb:
        return a if qa > qb else b
    return a if a.source <= b.source else b


def deduplicate(records: Iterable[VideoRecord]) -> list[VideoRecord]:
    items = list(records)
    kept: list[VideoRecord] = []
    kept_urls: dict[str, int] = {}
    kept_shingles: list[frozenset] = []

    for rec in items:
        urls = {normalize_url(str(rec.url))}
        if rec.media_url:
            urls.add(normalize_url(str(rec.media_url)))
        urls.discard("")

        dup_idx: int | None = None
        for u in urls:
            if u in kept_urls:
                dup_idx = kept_urls[u]
                break

        if dup_idx is None:
            shingle = _title_trigrams(rec.title)
            for idx, other_shingle in enumerate(kept_shingles):
                if _jaccard(shingle, other_shingle) >= TITLE_JACCARD_THRESHOLD and _duration_match(
                    rec.duration_s, kept[idx].duration_s
                ):
                    dup_idx = idx
                    break

        if dup_idx is None:
            kept.append(rec)
            kept_shingles.append(_title_trigrams(rec.title))
            for u in urls:
                kept_urls[u] = len(kept) - 1
        else:
            winner = _pick_winner(kept[dup_idx], rec)
            if winner is not kept[dup_idx]:
                old = kept[dup_idx]
                kept[dup_idx] = winner
                kept_shingles[dup_idx] = _title_trigrams(winner.title)
                old_urls = {normalize_url(str(old.url))}
                if old.media_url:
                    old_urls.add(normalize_url(str(old.media_url)))
                for u in old_urls:
                    if u and kept_urls.get(u) == dup_idx:
                        del kept_urls[u]
                new_urls = {normalize_url(str(winner.url))}
                if winner.media_url:
                    new_urls.add(normalize_url(str(winner.media_url)))
                for u in new_urls:
                    if u:
                        kept_urls[u] = dup_idx
    return kept


def dedup_stats(records: Iterable[VideoRecord]) -> tuple[int, int]:
    items = list(records)
    unique = deduplicate(items)
    return len(items), len(unique)
