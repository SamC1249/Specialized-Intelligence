from datetime import UTC, datetime

from specint.compare.dedup import (
    count_unique,
    cross_source_duplicate_ids,
    fingerprint,
    group_by_fingerprint,
)
from specint.compare.harness import run_comparison
from specint.records import License, Provenance, SourceQuery, VideoRecord


def _rec(**overrides) -> VideoRecord:
    base = dict(
        id="t:1",
        source="wikimedia",
        source_native_id="1",
        url="https://example.test/1",
        title="Garlic Butter Pasta",
        author="Sam Cook",
        duration_s=270.0,
        license=License.CC_BY,
        provenance=Provenance(extractor="t", fetched_at=datetime.now(UTC), query=""),
    )
    base.update(overrides)
    return VideoRecord(**base)


def test_fingerprint_matches_title_duration_author():
    a = _rec()
    b = _rec(id="a:2", source="archive_org", source_native_id="2", duration_s=272.0)
    assert fingerprint(a) == fingerprint(b)


def test_fingerprint_requires_author():
    a = _rec(author=None)
    assert fingerprint(a) is None


def test_fingerprint_requires_duration():
    a = _rec(duration_s=None)
    assert fingerprint(a) is None


def test_cross_source_dedup_picks_first_seen_winner():
    a = _rec(id="archive_org:xx", source="archive_org", source_native_id="xx")
    b = _rec(id="wikimedia:yy", source="wikimedia", source_native_id="yy")
    losers = cross_source_duplicate_ids([a, b])
    assert losers == {b.id}


def test_count_unique_counts_dupes():
    a = _rec(id="archive_org:xx", source="archive_org", source_native_id="xx")
    b = _rec(id="wikimedia:yy", source="wikimedia", source_native_id="yy")
    c = _rec(id="peertube:zz", source="peertube", source_native_id="zz", title="Different Dish")
    n_unique, n_dupes = count_unique([a, b, c])
    assert (n_unique, n_dupes) == (2, 1)


def test_same_source_duplicates_are_not_cross_source_dupes():
    a = _rec(id="wikimedia:a", source="wikimedia", source_native_id="a")
    b = _rec(id="wikimedia:b", source="wikimedia", source_native_id="b")
    assert cross_source_duplicate_ids([a, b]) == set()


def test_harness_total_is_unique_count():
    a = _rec(id="archive_org:xx", source="archive_org", source_native_id="xx")
    b = _rec(id="wikimedia:yy", source="wikimedia", source_native_id="yy")
    c = _rec(
        id="peertube:zz",
        source="peertube",
        source_native_id="zz",
        title="Different Dish",
        author="Other Author",
    )
    rows = run_comparison(
        SourceQuery(terms=["x"]),
        {"archive_org": [a], "wikimedia": [b], "peertube": [c]},
    )
    total = next(r for r in rows if r.source == "__total__")
    assert total.n_records == 2
    assert total.n_unique == 2
    per_source_dupes = sum(r.n_cross_source_dupes for r in rows if r.source != "__total__")
    assert per_source_dupes == 1


def test_group_by_fingerprint_returns_keys():
    a = _rec()
    groups = group_by_fingerprint([a])
    assert list(groups.values()) == [[a]]
