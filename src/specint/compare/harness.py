"""Systematic comparison harness.

Given a `SourceQuery` and a set of `(source_slug, list_of_records)`
pairs — typically produced by feeding offline fixtures or live
`search()` calls through `quality.score_records` — emit a deterministic
list of `BenchmarkResult` rows: one per source plus an aggregate
`__total__`.

Compared to the seed version (2026-06-20), this harness also:

  * runs cross-source deduplication on the aggregate row so yield
    numbers reflect unique videos, not per-source copies;
  * records diversity metrics (Shannon entropy over normalized
    keywords, Gini coefficient over author counts);
  * exposes the per-source mean procedural-density score so future
    PRs can diff that axis directly.

The CLI wraps this so `python -m specint compare` always produces a
reproducible, JSON-serialisable artifact under `reports/`.
"""

from __future__ import annotations

import math
import re
import statistics
import unicodedata
from collections import Counter
from collections.abc import Iterable, Mapping

from specint.dedup import dedup_records
from specint.quality import score_records
from specint.quality.metrics import procedural_density
from specint.records import BenchmarkResult, License, SourceQuery, VideoRecord

_KEYWORD_PUNCT_RE = re.compile(r"[^\w\s]+", re.UNICODE)
_KEYWORD_WS_RE = re.compile(r"\s+")


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    if len(values) == 1:
        return values[0]
    s = sorted(values)
    k = max(0, min(len(s) - 1, round((pct / 100.0) * (len(s) - 1))))
    return s[k]


def _normalize_keyword(kw: str) -> str:
    if not kw:
        return ""
    nfkd = unicodedata.normalize("NFKD", kw)
    ascii_only = nfkd.encode("ascii", "ignore").decode("ascii")
    lowered = ascii_only.lower()
    no_punct = _KEYWORD_PUNCT_RE.sub(" ", lowered)
    return _KEYWORD_WS_RE.sub(" ", no_punct).strip()


def shannon_entropy_over_keywords(records: Iterable[VideoRecord]) -> float:
    counts: Counter[str] = Counter()
    for r in records:
        for kw in r.keywords:
            n = _normalize_keyword(kw)
            if n:
                counts[n] += 1
    total = sum(counts.values())
    if total <= 0:
        return 0.0
    entropy = 0.0
    for c in counts.values():
        p = c / total
        entropy -= p * math.log2(p)
    return entropy


def author_gini(records: Iterable[VideoRecord]) -> float:
    """Gini coefficient over per-author record counts.

    0.0 means perfectly uniform (every author contributes equally), 1.0
    means a single author dominates. We treat missing authors as a
    single synthetic "__unknown__" bucket so pipelines that drop author
    metadata get penalised.
    """
    counts: Counter[str] = Counter()
    for r in records:
        counts[(r.author or "__unknown__").strip().lower() or "__unknown__"] += 1
    values = sorted(counts.values())
    n = len(values)
    if n == 0:
        return 0.0
    if n == 1:
        return 0.0
    total = sum(values)
    if total == 0:
        return 0.0
    cumulative = 0
    weighted = 0
    for i, v in enumerate(values, start=1):
        cumulative += v
        weighted += i * v
    return (2 * weighted) / (n * total) - (n + 1) / n


def mean_procedural_density(records: Iterable[VideoRecord]) -> float:
    items = list(records)
    if not items:
        return 0.0
    return float(statistics.fmean(procedural_density(r) for r in items))


def aggregate(
    source: str,
    query_terms: list[str],
    records: Iterable[VideoRecord],
    notes: str = "",
    n_unique_after_dedup: int | None = None,
    dedup_savings: float | None = None,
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

    if n_unique_after_dedup is None or dedup_savings is None:
        dr = dedup_records(items)
        n_unique_after_dedup = len(dr.kept)
        dedup_savings = dr.savings_ratio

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
        notes=notes,
        n_unique_after_dedup=n_unique_after_dedup,
        dedup_savings=dedup_savings,
        shannon_keyword_entropy=shannon_entropy_over_keywords(items),
        author_gini=author_gini(items),
        mean_procedural_density=mean_procedural_density(items),
    )


def run_comparison(
    query: SourceQuery,
    by_source: Mapping[str, list[VideoRecord]],
    notes: str = "",
    dedup: bool = True,
) -> list[BenchmarkResult]:
    """Score, aggregate per source, then emit a cross-source `__total__`.

    When `dedup=True` the aggregate row reports post-dedup unique counts
    and savings ratio; the per-source rows always report their own
    intra-source dedup (duplicates *within* a single source API).
    """
    rows: list[BenchmarkResult] = []
    all_scored: list[VideoRecord] = []
    for source, records in sorted(by_source.items()):
        scored = score_records(records)
        all_scored.extend(scored)
        rows.append(aggregate(source, query.terms, scored, notes=notes))

    if dedup:
        dr = dedup_records(all_scored)
        rows.append(
            aggregate(
                "__total__",
                query.terms,
                all_scored,
                notes=notes,
                n_unique_after_dedup=len(dr.kept),
                dedup_savings=dr.savings_ratio,
            )
        )
    else:
        rows.append(aggregate("__total__", query.terms, all_scored, notes=notes))
    return rows


__all__ = [
    "aggregate",
    "author_gini",
    "mean_procedural_density",
    "run_comparison",
    "shannon_entropy_over_keywords",
]
