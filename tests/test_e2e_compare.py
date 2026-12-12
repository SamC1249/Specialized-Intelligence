"""End-to-end test: run the full comparison harness against fixtures.

This is intentionally network-free. Each adapter's `parse` is invoked
against a checked-in fixture and the harness aggregates the results.
The test asserts the structural invariants we care about even as new
sources are added.
"""

from __future__ import annotations

import json
from pathlib import Path

from specint.cli import load_fixture_records
from specint.compare import run_comparison
from specint.records import SourceQuery
from specint.sources.archive_org import ArchiveOrgSource
from specint.sources.common_crawl import CommonCrawlRecipeSource
from specint.sources.peertube import PeerTubeSource
from specint.sources.wikimedia import WikimediaCommonsSource
from specint.sources.wikimedia_category import WikimediaCategorySource


def test_e2e_offline_compare_across_all_sources(fixtures_dir: Path, tmp_path: Path):
    query = SourceQuery(terms=["cooking", "recipe"], max_results=25)

    by_source = {
        "wikimedia": WikimediaCommonsSource().parse(
            json.loads((fixtures_dir / "wikimedia/search_pasta.json").read_text()), query
        ),
        "wikimedia_category": WikimediaCategorySource().parse(
            json.loads(
                (fixtures_dir / "wikimedia_category/category_videos_of_cooking.json").read_text()
            ),
            query,
        ),
        "archive_org": ArchiveOrgSource().parse(
            json.loads((fixtures_dir / "archive_org/search_cooking.json").read_text()), query
        ),
        "peertube": PeerTubeSource().parse(
            json.loads((fixtures_dir / "peertube/search_cooking.json").read_text()), query
        ),
        "common_crawl": CommonCrawlRecipeSource().parse(
            {
                "html": (fixtures_dir / "common_crawl/recipe_page.html").read_text(),
                "url": "https://example.test/recipes/garlic-butter-pasta",
            },
            query,
        ),
    }

    rows = run_comparison(query, by_source, notes="e2e-fixture")

    sources_seen = {row.source for row in rows}
    assert sources_seen == {
        "wikimedia",
        "wikimedia_category",
        "archive_org",
        "peertube",
        "common_crawl",
        "__total__",
        "__dedup_total__",
    }

    total = next(r for r in rows if r.source == "__total__")
    per_source_total = sum(
        r.n_records for r in rows if r.source not in ("__total__", "__dedup_total__")
    )
    assert total.n_records == per_source_total
    assert total.n_records > 0

    dedup = next(r for r in rows if r.source == "__dedup_total__")
    assert dedup.n_records <= total.n_records
    # The two Wikimedia strategies both ingest "Cooking pasta carbonara.webm"
    # from the same Commons file — dedup must collapse at least one duplicate.
    assert dedup.n_records < total.n_records

    for row in rows:
        assert row.n_license_clean <= row.n_records

    payload = {
        "query": query.model_dump(mode="json"),
        "rows": [r.model_dump(mode="json") for r in rows],
    }
    out = tmp_path / "compare.json"
    out.write_text(json.dumps(payload, sort_keys=True))
    reloaded = json.loads(out.read_text())
    assert reloaded["query"]["terms"] == ["cooking", "recipe"]
    assert len(reloaded["rows"]) == 7


def test_load_fixture_records_covers_every_registered_source():
    query = SourceQuery(terms=["cooking", "recipe"], max_results=25)
    recs = load_fixture_records(query)
    assert set(recs.keys()) >= {
        "wikimedia",
        "wikimedia_category",
        "archive_org",
        "peertube",
        "common_crawl",
    }
    for slug, items in recs.items():
        assert all(r.source == slug for r in items)
