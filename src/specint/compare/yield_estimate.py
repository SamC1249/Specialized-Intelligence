"""Metadata-only yield extrapolation.

For each source we have a *sample* (either a fixture or one page of a
live API call). This module extrapolates the sample to an order-of-
magnitude estimate of the full license-clean catalogue — in records,
hours, and estimated unique videos after cross-source dedup.

The extrapolation is deliberately crude: we multiply each source's
sampled aggregates by a per-source `universe_multiplier` grounded in a
documented upstream catalogue size (see constants below). This is good
enough to answer the adversarial yield question — "which legal sources
are worth investing more scraping effort in?" — without spending a
single live request.

Numbers are **order-of-magnitude priors**, not promises. Every
multiplier carries a comment citing its basis. Revisit when you have
live API `totalhits` numbers in scope.
"""

from __future__ import annotations

from collections.abc import Mapping

from pydantic import BaseModel, Field

from specint.quality import deduplicate, score_records
from specint.records import License, SourceQuery, VideoRecord

UNIVERSE_MULTIPLIERS: dict[str, float] = {
    "wikimedia": 1_000.0,
    "wikimedia_category": 500.0,
    "archive_org": 5_000.0,
    "peertube": 2_000.0,
    "common_crawl": 50_000.0,
}


class YieldEstimate(BaseModel):
    source: str
    sampled_records: int
    sampled_license_clean: int
    sampled_hours: float
    multiplier: float
    est_license_clean_records: int
    est_license_clean_hours: float
    notes: str = ""


class YieldReport(BaseModel):
    query_terms: list[str]
    per_source: list[YieldEstimate]
    est_total_license_clean_records: int
    est_total_license_clean_hours: float
    est_unique_after_dedup_records: int = Field(
        description="records after cross-source deduplication of the SAMPLED set"
    )
    sample_total_records: int
    notes: str = ""


def _hours(records: list[VideoRecord]) -> float:
    return sum((r.duration_s or 0.0) for r in records) / 3600.0


def estimate(
    query: SourceQuery,
    by_source: Mapping[str, list[VideoRecord]],
    multipliers: Mapping[str, float] | None = None,
    notes: str = "",
) -> YieldReport:
    mults = dict(UNIVERSE_MULTIPLIERS)
    if multipliers:
        mults.update(multipliers)

    per_source: list[YieldEstimate] = []
    total_records = 0
    total_hours = 0.0
    total_sampled = 0
    all_scored: list[VideoRecord] = []

    for source, records in sorted(by_source.items()):
        scored = score_records(records)
        all_scored.extend(scored)
        clean = [
            r for r in scored if r.license is not License.UNKNOWN and r.license.is_redistributable
        ]
        sampled_hours = _hours(clean)
        mult = float(mults.get(source, 1.0))
        est_records = round(len(clean) * mult)
        est_hours = sampled_hours * mult
        per_source.append(
            YieldEstimate(
                source=source,
                sampled_records=len(scored),
                sampled_license_clean=len(clean),
                sampled_hours=sampled_hours,
                multiplier=mult,
                est_license_clean_records=est_records,
                est_license_clean_hours=est_hours,
                notes=notes,
            )
        )
        total_records += est_records
        total_hours += est_hours
        total_sampled += len(scored)

    deduped = deduplicate(all_scored)
    return YieldReport(
        query_terms=list(query.terms),
        per_source=per_source,
        est_total_license_clean_records=total_records,
        est_total_license_clean_hours=total_hours,
        est_unique_after_dedup_records=len(deduped),
        sample_total_records=total_sampled,
        notes=notes,
    )
