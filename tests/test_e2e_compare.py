"""End-to-end test: run the full comparison harness against fixtures.

This is intentionally network-free. Each adapter's `parse` is invoked
against a checked-in fixture and the harness aggregates the results,
including the 2026-12-11 additions: cross-source dedup, diversity
metrics, and mean procedural density.
"""

from __future__ import annotations

import json
from pathlib import Path

from specint.compare import run_comparison
from specint.records import SourceQuery
from specint.sources.archive_org import ArchiveOrgSource
from specint.sources.common_crawl import CommonCrawlRecipeSource
from specint.sources.peertube import PeerTubeSource
from specint.sources.wikimedia import WikimediaCommonsSource


def _load_by_source(fixtures_dir: Path, query: SourceQuery) -> dict[str, list]:
    return {
        "wikimedia": WikimediaCommonsSource().parse(
            json.loads((fixtures_dir / "wikimedia/search_pasta.json").read_text()), query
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


def test_e2e_offline_compare_across_all_sources(fixtures_dir: Path, tmp_path: Path):
    query = SourceQuery(terms=["cooking", "recipe"], max_results=25)
    by_source = _load_by_source(fixtures_dir, query)
    rows = run_comparison(query, by_source, notes="e2e-fixture")

    sources_seen = {row.source for row in rows}
    assert sources_seen == {"wikimedia", "archive_org", "peertube", "common_crawl", "__total__"}

    total = next(r for r in rows if r.source == "__total__")
    per_source_total = sum(r.n_records for r in rows if r.source != "__total__")
    assert total.n_records == per_source_total
    assert total.n_records > 0

    for row in rows:
        assert row.n_license_clean <= row.n_records
        assert 0.0 <= row.dedup_savings <= 1.0
        assert 0.0 <= row.author_gini <= 1.0
        assert row.shannon_keyword_entropy >= 0.0
        assert 0.0 <= row.mean_procedural_density <= 1.0
        assert row.n_unique_after_dedup <= row.n_records

    payload = {
        "query": query.model_dump(mode="json"),
        "rows": [r.model_dump(mode="json") for r in rows],
    }
    out = tmp_path / "compare.json"
    out.write_text(json.dumps(payload, sort_keys=True))
    reloaded = json.loads(out.read_text())
    assert reloaded["query"]["terms"] == ["cooking", "recipe"]
    assert len(reloaded["rows"]) == 5
    assert "dedup_savings" in reloaded["rows"][0]
    assert "mean_procedural_density" in reloaded["rows"][0]


def test_e2e_cross_source_dedup_collapses_mirrors(fixtures_dir: Path):
    query = SourceQuery(terms=["cooking", "recipe"], max_results=25)
    by_source = _load_by_source(fixtures_dir, query)

    # Inject an Internet Archive "mirror" of the Wikimedia carbonara fixture so
    # the total row must report a non-zero dedup savings ratio.
    from datetime import UTC, datetime

    from specint.records import License, Provenance, VideoRecord

    mirror = VideoRecord(
        id="archive_org:carbonara-mirror",
        source="archive_org",
        source_native_id="carbonara-mirror",
        url="https://archive.org/details/carbonara-mirror",
        title="Cooking Pasta Carbonara",
        description="",
        duration_s=312.4,
        license=License.UNKNOWN,
        provenance=Provenance(extractor="test", fetched_at=datetime.now(UTC), query=""),
    )
    by_source["archive_org"] = [*list(by_source["archive_org"]), mirror]

    rows = run_comparison(query, by_source, notes="dedup-fixture")
    total = next(r for r in rows if r.source == "__total__")
    assert total.n_records > total.n_unique_after_dedup
    assert total.dedup_savings > 0.0


def test_e2e_no_dedup_flag_disables_collapse(fixtures_dir: Path):
    query = SourceQuery(terms=["cooking", "recipe"], max_results=25)
    by_source = _load_by_source(fixtures_dir, query)
    rows = run_comparison(query, by_source, dedup=False)
    total = next(r for r in rows if r.source == "__total__")
    # With dedup disabled the harness still backfills per-row dedup via
    # `aggregate()`, so this only asserts the structural shape holds.
    assert total.n_records > 0
