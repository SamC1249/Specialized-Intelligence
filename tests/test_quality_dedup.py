from datetime import UTC, datetime

from specint.quality import dedup_stats, deduplicate, normalize_url, score_records
from specint.records import License, Provenance, VideoRecord


def _rec(
    *,
    rid: str,
    url: str,
    title: str,
    source: str = "test",
    duration: float | None = 300.0,
    license_: License = License.CC_BY,
    quality: float | None = None,
    media_url: str | None = None,
) -> VideoRecord:
    r = VideoRecord(
        id=rid,
        source=source,
        source_native_id=rid.split(":", 1)[-1],
        url=url,
        media_url=media_url,
        title=title,
        description="",
        duration_s=duration,
        height=1080,
        license=license_,
        provenance=Provenance(extractor="t", fetched_at=datetime.now(UTC), query=""),
    )
    if quality is not None:
        r = r.with_quality(quality)
    return r


def test_normalize_url_strips_tracking_and_www():
    a = "https://www.Example.com/videos/pasta/?utm_source=x&id=7#frag"
    b = "http://example.com/videos/pasta?id=7"
    assert normalize_url(a) == normalize_url(b)


def test_dedup_collapses_identical_urls_across_sources():
    a = _rec(
        rid="wikimedia:1",
        source="wikimedia",
        url="https://commons.wikimedia.org/wiki/File:Pasta.webm",
        title="Cooking pasta carbonara",
        quality=0.5,
    )
    b = _rec(
        rid="wikimedia_category:1",
        source="wikimedia_category",
        url="https://commons.wikimedia.org/wiki/File:Pasta.webm",
        title="Cooking pasta carbonara",
        quality=0.8,
    )
    kept = deduplicate([a, b])
    assert len(kept) == 1
    assert kept[0].source == "wikimedia_category"  # higher quality wins


def test_dedup_collapses_near_identical_titles_with_matching_duration():
    a = _rec(
        rid="s1:1",
        source="s1",
        url="https://a.test/x",
        title="Knife skills basic chopping tutorial",
        duration=400.0,
    )
    b = _rec(
        rid="s2:1",
        source="s2",
        url="https://b.test/y",
        title="knife skills basic chopping tutorial!",
        duration=410.0,
    )
    assert len(deduplicate([a, b])) == 1


def test_dedup_keeps_distinct_titles():
    a = _rec(
        rid="s1:1", source="s1", url="https://a.test/1", title="Making sourdough bread at home"
    )
    b = _rec(
        rid="s2:1", source="s2", url="https://b.test/2", title="Deglazing a pan with white wine"
    )
    assert len(deduplicate([a, b])) == 2


def test_dedup_respects_duration_disagreement():
    a = _rec(
        rid="s1:1",
        source="s1",
        url="https://a.test/1",
        title="Roast chicken sunday dinner",
        duration=60.0,
    )
    b = _rec(
        rid="s2:1",
        source="s2",
        url="https://b.test/2",
        title="roast chicken sunday dinner",
        duration=2000.0,
    )
    assert len(deduplicate([a, b])) == 2  # trailer vs full video


def test_dedup_stats_returns_before_after():
    scored = score_records(
        [
            _rec(rid="a:1", source="a", url="https://x.test/1", title="chocolate cake recipe"),
            _rec(rid="b:1", source="b", url="https://x.test/1", title="chocolate cake recipe"),
            _rec(rid="c:1", source="c", url="https://y.test/2", title="french baguette"),
        ]
    )
    before, after = dedup_stats(scored)
    assert (before, after) == (3, 2)
