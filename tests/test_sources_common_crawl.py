from specint.records import License, SourceQuery
from specint.sources.common_crawl import (
    CommonCrawlRecipeSource,
    parse_iso8601_duration,
    parse_recipe_html,
)


def test_iso8601_duration():
    assert parse_iso8601_duration("PT4M30S") == 270.0
    assert parse_iso8601_duration("PT1H") == 3600.0
    assert parse_iso8601_duration(None) is None
    assert parse_iso8601_duration("not a duration") is None


def test_common_crawl_parse_recipe_html(load_text):
    html = load_text("common_crawl/recipe_page.html")
    records = parse_recipe_html(
        html,
        page_url="https://example.test/recipes/garlic-butter-pasta",
        query=SourceQuery(terms=["pasta"], max_results=10),
    )
    assert len(records) == 1
    r = records[0]
    assert r.source == "common_crawl"
    assert r.duration_s == 270.0
    assert r.height == 1080
    assert r.author == "Sam Cook"
    assert r.license is License.UNKNOWN  # we never auto-trust embedded license
    assert r.media_url is None  # never expose media for unknown license
    assert len(r.recipe_steps) == 4
    assert any("al dente" in s for s in r.recipe_steps)


def test_common_crawl_page_level_cc_license_is_honored(load_text):
    html = load_text("common_crawl/recipe_page_cc_by.html")
    records = parse_recipe_html(
        html,
        page_url="https://example.test/recipes/lentil-dal",
        query=SourceQuery(terms=["dal"], max_results=10),
    )
    assert len(records) == 1
    r = records[0]
    assert r.license is License.CC_BY
    assert str(r.license_url).startswith("https://creativecommons.org/licenses/by/")


def test_common_crawl_rejects_non_cc_rel_license_url(load_text):
    html = load_text("common_crawl/recipe_page.html").replace(
        '<meta charset="utf-8">',
        '<meta charset="utf-8"><link rel="license" href="https://example.com/terms">',
    )
    records = parse_recipe_html(
        html,
        page_url="https://example.test/recipes/garlic-butter-pasta",
        query=SourceQuery(terms=["pasta"], max_results=10),
    )
    assert records and records[0].license is License.UNKNOWN


def test_common_crawl_source_parse_dispatch(load_text):
    src = CommonCrawlRecipeSource()
    raw = {"html": load_text("common_crawl/recipe_page.html"), "url": "https://example.test/r"}
    records = src.parse(raw, SourceQuery(terms=["pasta"]))
    assert len(records) == 1
    assert (
        src.parse(
            {"html": "<html></html>", "url": "https://example.test/r"}, SourceQuery(terms=["pasta"])
        )
        == []
    )
    assert src.parse({}, SourceQuery(terms=["pasta"])) == []
