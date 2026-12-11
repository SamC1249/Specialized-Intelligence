"""Cross-source dedup unit tests. Offline, no fixtures with HTTP."""

from __future__ import annotations

from datetime import UTC, datetime

from specint.dedup import DedupTrace, dedup_records, normalize_title
from specint.records import License, Provenance, VideoRecord


def _rec(**overrides) -> VideoRecord:
    base = dict(
        id="s:1",
        source="s",
        source_native_id="1",
        url="https://example.test/1",
        title="Cooking Pasta Carbonara",
        description="",
        provenance=Provenance(extractor="t", fetched_at=datetime.now(UTC), query=""),
    )
    base.update(overrides)
    return VideoRecord(**base)


def test_normalize_title_strips_accents_case_punct():
    assert normalize_title("Café ÀLA GRÉCQUE!") == "cafe ala grecque"
    assert normalize_title("  Cooking  pasta ") == "cooking pasta"
    assert normalize_title("") == ""


def test_dedup_empty_returns_empty():
    r = dedup_records([])
    assert r.kept == []
    assert r.traces == []
    assert r.savings_ratio == 0.0


def test_dedup_single_record_untouched():
    r = _rec()
    out = dedup_records([r])
    assert out.kept == [r]
    assert out.traces == []
    assert out.savings_ratio == 0.0


def test_dedup_merges_cross_source_mirror_by_duration():
    wiki = _rec(
        id="wikimedia:1",
        source="wikimedia",
        title="Cooking Pasta Carbonara",
        duration_s=312.0,
        license=License.CC_BY_SA,
    )
    ia = _rec(
        id="archive_org:1",
        source="archive_org",
        title="cooking PASTA carbonara!",
        duration_s=315.0,
        license=License.UNKNOWN,
    )
    out = dedup_records([wiki, ia])
    assert len(out.kept) == 1
    assert out.kept[0].id == "wikimedia:1"
    assert len(out.traces) == 1
    assert isinstance(out.traces[0], DedupTrace)
    assert out.traces[0].duplicate_id == "archive_org:1"
    assert out.traces[0].winner_id == "wikimedia:1"
    assert 0.0 < out.savings_ratio < 1.0


def test_dedup_keeps_distinct_when_duration_disagrees():
    a = _rec(id="a:1", title="Cooking Pasta", duration_s=100.0)
    b = _rec(id="b:1", title="Cooking Pasta", duration_s=600.0)
    out = dedup_records([a, b])
    assert len(out.kept) == 2
    assert out.traces == []


def test_dedup_matches_on_author_when_durations_missing():
    a = _rec(id="a:1", title="Knife Skills", duration_s=None, author="Public Kitchen")
    b = _rec(id="b:1", title="Knife Skills", duration_s=None, author="Public Kitchen")
    out = dedup_records([a, b])
    assert len(out.kept) == 1


def test_dedup_distinct_titles_untouched():
    a = _rec(id="a:1", title="Cooking Pasta", duration_s=300.0)
    b = _rec(id="b:1", title="Baking Bread", duration_s=300.0)
    out = dedup_records([a, b])
    assert len(out.kept) == 2


def test_dedup_prefers_license_clean_winner():
    bad = _rec(
        id="bad:1",
        title="Open Movie Spring",
        duration_s=720.0,
        license=License.UNKNOWN,
        quality_score=0.9,
    )
    good = _rec(
        id="good:1",
        title="Open Movie Spring",
        duration_s=720.0,
        license=License.CC_BY,
        quality_score=0.5,
    )
    out = dedup_records([bad, good])
    assert len(out.kept) == 1
    assert out.kept[0].id == "good:1"
