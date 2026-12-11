"""Cross-source deduplication for `VideoRecord`s.

The problem: Internet Archive, PeerTube instances, and Common Crawl
recipe pages frequently re-wrap the same Wikimedia Commons or Blender
Foundation video. Counting those as distinct inflates yield numbers and
pollutes diversity metrics. This module collapses obvious duplicates
with a pure, deterministic key function so dedup can be unit-tested
without network.

Design constraints:
  - Pure. No I/O. Input list order determines the tie-break winner.
  - Reversible. We return both the kept records and the trace of
    (duplicate_id, winner_id, reason) so future reviewers can audit a
    collapse.
  - Conservative. We dedup only when both the normalized title *and*
    (duration within ±5% or both durations unknown and author matches)
    agree. Everything else stays as two records.

Winner rule (deterministic):
  1. Prefer the license-clean record over an UNKNOWN/RESTRICTED one.
  2. Prefer the record with the higher `quality_score` if present.
  3. Prefer the longer `duration_s` (more content).
  4. Fall back to lexicographic `id`.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass, field

from specint.records import VideoRecord

_PUNCT_RE = re.compile(r"[^\w\s]+", re.UNICODE)
_WS_RE = re.compile(r"\s+")

DEFAULT_DURATION_TOLERANCE = 0.05


def normalize_title(title: str) -> str:
    """Lowercase, strip accents, collapse whitespace, drop punctuation."""
    if not title:
        return ""
    nfkd = unicodedata.normalize("NFKD", title)
    ascii_only = nfkd.encode("ascii", "ignore").decode("ascii")
    lowered = ascii_only.lower()
    no_punct = _PUNCT_RE.sub(" ", lowered)
    return _WS_RE.sub(" ", no_punct).strip()


def _durations_match(
    a: float | None, b: float | None, tol: float = DEFAULT_DURATION_TOLERANCE
) -> bool:
    if a is None and b is None:
        return True
    if a is None or b is None:
        return False
    if a <= 0 or b <= 0:
        return False
    larger = max(a, b)
    return abs(a - b) / larger <= tol


def _records_are_duplicates(
    r1: VideoRecord, r2: VideoRecord, tol: float = DEFAULT_DURATION_TOLERANCE
) -> bool:
    t1 = normalize_title(r1.title)
    t2 = normalize_title(r2.title)
    if not t1 or t1 != t2:
        return False
    if _durations_match(r1.duration_s, r2.duration_s, tol):
        return True
    a1 = (r1.author or "").strip().lower()
    a2 = (r2.author or "").strip().lower()
    return bool(a1 and a1 == a2)


def _score_for_winner(r: VideoRecord) -> tuple[int, float, float, str]:
    """Larger tuple wins. See winner rule in the module docstring."""
    clean = 1 if r.license.is_redistributable else 0
    quality = float(r.quality_score or 0.0)
    duration = float(r.duration_s or 0.0)
    return (clean, quality, duration, "")


def _pick_winner(records: list[VideoRecord]) -> VideoRecord:
    scored = sorted(
        records,
        key=lambda r: (_score_for_winner(r), r.id),
        reverse=True,
    )
    return scored[0]


@dataclass(frozen=True)
class DedupTrace:
    duplicate_id: str
    winner_id: str
    reason: str


@dataclass(frozen=True)
class DedupResult:
    kept: list[VideoRecord]
    traces: list[DedupTrace] = field(default_factory=list)

    @property
    def savings_ratio(self) -> float:
        total = len(self.kept) + len(self.traces)
        if total == 0:
            return 0.0
        return len(self.traces) / total


def dedup_records(
    records: Iterable[VideoRecord],
    tol: float = DEFAULT_DURATION_TOLERANCE,
) -> DedupResult:
    """Collapse obvious duplicates. Preserves relative order of kept records."""
    items = list(records)
    if not items:
        return DedupResult(kept=[])

    clusters: list[list[VideoRecord]] = []
    for r in items:
        placed = False
        for cluster in clusters:
            if _records_are_duplicates(cluster[0], r, tol):
                cluster.append(r)
                placed = True
                break
        if not placed:
            clusters.append([r])

    kept: list[VideoRecord] = []
    traces: list[DedupTrace] = []
    kept_ids: set[str] = set()
    for cluster in clusters:
        winner = _pick_winner(cluster) if len(cluster) > 1 else cluster[0]
        kept.append(winner)
        kept_ids.add(winner.id)
        if len(cluster) > 1:
            for r in cluster:
                if r.id == winner.id:
                    continue
                reason = (
                    f"title='{normalize_title(r.title)}'"
                    f" dur={r.duration_s} vs {winner.duration_s}"
                    f" author={r.author!r} vs {winner.author!r}"
                )
                traces.append(DedupTrace(duplicate_id=r.id, winner_id=winner.id, reason=reason))

    kept.sort(key=lambda r: items.index(r))
    return DedupResult(kept=kept, traces=traces)


__all__ = [
    "DEFAULT_DURATION_TOLERANCE",
    "DedupResult",
    "DedupTrace",
    "dedup_records",
    "normalize_title",
]
