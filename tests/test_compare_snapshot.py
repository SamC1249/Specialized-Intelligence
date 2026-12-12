"""Pin the fixture-driven comparison output to a committed snapshot.

Why: see §3 and §4.6 of `docs/plan-2026-12-12.md`. The seed PR shipped
`reports/baseline-2026-06-20.json` but nothing in CI prevents a future
quality-metric or aggregation refactor from silently drifting that
baseline. A snapshot test turns any drift into a reviewer-visible diff.

If an intentional change moves the numbers, regenerate the snapshot
with:

    python -m specint compare --fixtures --terms cooking recipe \
        --notes fixture-snapshot \
        --output tests/snapshots/fixture-compare.json

and commit the diff in the same PR.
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

FIX = Path(__file__).parent / "fixtures"
SNAPSHOT = Path(__file__).parent / "snapshots" / "fixture-compare.json"
QUERY = SourceQuery(terms=["cooking", "recipe"], max_results=25)


def _run_fixture_pipeline() -> dict:
    by_source = {
        "wikimedia": WikimediaCommonsSource().parse(
            json.loads((FIX / "wikimedia/search_pasta.json").read_text()), QUERY
        ),
        "archive_org": ArchiveOrgSource().parse(
            json.loads((FIX / "archive_org/search_cooking.json").read_text()), QUERY
        ),
        "peertube": PeerTubeSource().parse(
            json.loads((FIX / "peertube/search_cooking.json").read_text()), QUERY
        ),
        "common_crawl": CommonCrawlRecipeSource().parse(
            {
                "html": (FIX / "common_crawl/recipe_page.html").read_text(),
                "url": "https://example.test/recipes/garlic-butter-pasta",
            },
            QUERY,
        ),
    }
    rows = run_comparison(QUERY, by_source, notes="fixture-snapshot")
    return {
        "query": QUERY.model_dump(mode="json"),
        "rows": [r.model_dump(mode="json") for r in rows],
    }


def test_fixture_compare_matches_snapshot():
    assert SNAPSHOT.exists(), (
        f"missing snapshot at {SNAPSHOT}; regenerate it per the docstring in this file"
    )
    produced = _run_fixture_pipeline()
    expected = json.loads(SNAPSHOT.read_text())
    assert produced == expected, (
        "fixture-compare output drifted from the committed snapshot. "
        "If this change is intentional, regenerate tests/snapshots/fixture-compare.json "
        "and commit the diff alongside your change."
    )
