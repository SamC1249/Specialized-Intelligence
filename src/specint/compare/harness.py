"""Systematic comparison harness.

Given a `SourceQuery` and a set of (source_slug, list_of_records) pairs —
typically produced by feeding offline fixtures or live `search()` calls
through `quality.score_records` — emit a deterministic list of
`BenchmarkResult` rows: one per source plus an aggregate `__total__`.

Cross-source dedup (see `dedup.py`) runs over the union of all scored
records. The per-source row reports `n_cross_source_dupes` for records
this source lost to another source's first-seen winner, and `n_unique`
for the remainder. The `__total__` row sums unique records globally,
not the raw per-source counts, so improvements to dedup show up as a
smaller total rather than a larger one — the honest direction.

The CLI wraps this so `python -m specint compare` always produces a
reproducible, JSON-serialisable artifact under `reports/`.
"""

from __future__ import annotations

import statistics
from collections.abc import Iterable, Mapping

from specint.compare.dedup import cross_source_duplicate_ids
from specint.domains import Domain
from specint.quality import score_records
from specint.records import BenchmarkResult, License, SourceQuery, VideoRecord


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    s = sorted(values)
    k = max(0, min(len(s) - 1, round((pct / 100.0) * (len(s) - 1))))
    return s[k]


def aggregate(
    source: str,
    query_terms: list[str],
    records: Iterable[VideoRecord],
    duplicate_ids: set[str] | None = None,
    notes: str = "",
) -> BenchmarkResult:
    items = list(records)
    if not items:
        return BenchmarkResult.empty(source, query_terms, notes=notes)

    qualities = [r.quality_score or 0.0 for r in items]
    durations = [r.duration_s or 0.0 for r in items]
    license_clean = sum(
        1 for r in items if r.license is not License.UNKNOWN and r.license.is_redistributable
    )
    authors = {r.author for r in items if r.author}
    dupes = duplicate_ids or set()
    n_cross_dupes = sum(1 for r in items if r.id in dupes)
    n_unique = len(items) - n_cross_dupes

    return BenchmarkResult(
        source=source,
        query_terms=list(query_terms),
        n_records=len(items),
        n_license_clean=license_clean,
        total_duration_s=float(sum(durations)),
        mean_quality=float(statistics.fmean(qualities)) if qualities else 0.0,
        p50_quality=_percentile(qualities, 50),
        p90_quality=_percentile(qualities, 90),
        unique_authors=len(authors),
        n_unique=n_unique,
        n_cross_source_dupes=n_cross_dupes,
        notes=notes,
    )


def _apply_domain_bonus(records: list[VideoRecord], domain: Domain | None) -> list[VideoRecord]:
    if domain is None:
        return records
    out: list[VideoRecord] = []
    for r in records:
        base = r.quality_score or 0.0
        bonus = domain.bonus(r)
        final = min(1.0, base + bonus)
        out.append(r.with_quality(final))
    return out


def run_comparison(
    query: SourceQuery,
    by_source: Mapping[str, list[VideoRecord]],
    notes: str = "",
    domain: Domain | None = None,
) -> list[BenchmarkResult]:
    """Score, aggregate per source, and append a `__total__` row.

    `__total__` reports unique counts across sources; see `dedup.py`.
    """
    rows: list[BenchmarkResult] = []
    all_scored: list[VideoRecord] = []
    for _source, records in sorted(by_source.items()):
        scored = _apply_domain_bonus(score_records(records), domain)
        all_scored.extend(scored)

    duplicate_ids = cross_source_duplicate_ids(all_scored)

    by_source_scored: dict[str, list[VideoRecord]] = {}
    for r in all_scored:
        by_source_scored.setdefault(r.source, []).append(r)

    for source in sorted(by_source.keys()):
        scored = by_source_scored.get(source, [])
        rows.append(aggregate(source, query.terms, scored, duplicate_ids, notes=notes))

    unique_records = [r for r in all_scored if r.id not in duplicate_ids]
    total_row = aggregate("__total__", query.terms, unique_records, set(), notes=notes)
    rows.append(total_row)
    return rows
