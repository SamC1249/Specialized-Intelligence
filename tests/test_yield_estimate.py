from datetime import UTC, datetime

from specint.compare import estimate
from specint.records import License, Provenance, SourceQuery, VideoRecord


def _rec(source: str, native: str, duration: float, license_: License) -> VideoRecord:
    return VideoRecord(
        id=f"{source}:{native}",
        source=source,
        source_native_id=native,
        url=f"https://{source}.test/{native}",
        title=f"Video {native}",
        duration_s=duration,
        license=license_,
        provenance=Provenance(extractor="t", fetched_at=datetime.now(UTC), query=""),
    )


def test_yield_scales_license_clean_hours_only():
    q = SourceQuery(terms=["cooking"], max_results=10)
    by_source = {
        "wikimedia": [
            _rec("wikimedia", "1", 300.0, License.CC_BY),
            _rec("wikimedia", "2", 600.0, License.RESTRICTED),
        ],
    }
    report = estimate(q, by_source, multipliers={"wikimedia": 10.0}, notes="unit")
    assert len(report.per_source) == 1
    row = report.per_source[0]
    assert row.sampled_license_clean == 1
    assert row.est_license_clean_records == 10
    assert abs(row.est_license_clean_hours - (300.0 / 3600.0) * 10.0) < 1e-6
    assert report.est_total_license_clean_records == 10
    assert report.sample_total_records == 2


def test_yield_counts_unique_after_dedup():
    q = SourceQuery(terms=["x"])
    by_source = {
        "a": [_rec("a", "1", 300.0, License.CC_BY)],
        "b": [_rec("b", "1", 300.0, License.CC_BY)],
    }
    by_source["b"][0] = by_source["b"][0].model_copy(update={"url": by_source["a"][0].url})
    report = estimate(q, by_source)
    assert report.est_unique_after_dedup_records == 1
