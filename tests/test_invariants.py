"""Repo-wide invariants.

Each test here encodes a rule from AGENTS.md or db_structured.md that
must hold across *every* source, *every* record, and *every* committed
report. These tests are intentionally cheap and offline so CI fails
fast on a regression.

Invariants under test:

1. **Provenance is mandatory** — AGENTS.md Hard Constraint #2. Every
   adapter must populate `VideoRecord.provenance` with a non-empty
   `extractor` string that matches its module path.
2. **License.UNKNOWN is never redistributable** — db_structured.md.
   A record with `License.UNKNOWN` must always have
   `media_url is None`.
3. **`run_comparison` is deterministic** — AGENTS.md Comparison-First
   Rule. Two invocations on the same inputs must produce byte-identical
   JSON serializations.
4. **Committed `reports/*.json` round-trip through `BenchmarkResult`** —
   so schema drift breaks CI, not downstream analysis.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from specint.compare import run_comparison
from specint.records import BenchmarkResult, License, SourceQuery, VideoRecord
from specint.sources.archive_org import ArchiveOrgSource
from specint.sources.common_crawl import CommonCrawlRecipeSource
from specint.sources.peertube import PeerTubeSource
from specint.sources.wikimedia import WikimediaCommonsSource

REPO_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = REPO_ROOT / "reports"


def _parse_all_sources(fixtures_dir: Path, query: SourceQuery) -> dict[str, list[VideoRecord]]:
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


def test_invariant_every_record_has_provenance(fixtures_dir: Path):
    query = SourceQuery(terms=["cooking"], max_results=10)
    by_source = _parse_all_sources(fixtures_dir, query)

    for slug, records in by_source.items():
        assert records, f"source {slug} produced zero records from its fixture"
        for rec in records:
            prov = rec.provenance
            assert prov is not None, f"{slug}: missing provenance on {rec.id}"
            assert prov.extractor, f"{slug}: empty provenance.extractor on {rec.id}"
            assert prov.extractor.startswith("specint.sources."), (
                f"{slug}: extractor {prov.extractor!r} does not point at a specint.sources module"
            )
            assert prov.fetched_at is not None, f"{slug}: missing fetched_at on {rec.id}"


def test_invariant_unknown_license_is_never_redistributable(fixtures_dir: Path):
    query = SourceQuery(terms=["cooking"], max_results=10)
    by_source = _parse_all_sources(fixtures_dir, query)

    for slug, records in by_source.items():
        for rec in records:
            if rec.license is License.UNKNOWN:
                assert not rec.license.is_redistributable, (
                    f"{slug}: License.UNKNOWN.is_redistributable must be False"
                )
                assert rec.media_url is None, (
                    f"{slug}: UNKNOWN-licensed record {rec.id} must have media_url=None,"
                    f" got {rec.media_url!r}"
                )


def test_invariant_run_comparison_is_deterministic(fixtures_dir: Path):
    query = SourceQuery(terms=["cooking", "recipe"], max_results=25)
    by_source = _parse_all_sources(fixtures_dir, query)

    rows_a = run_comparison(query, by_source, notes="determinism-check")
    rows_b = run_comparison(query, by_source, notes="determinism-check")

    payload_a = json.dumps(
        [r.model_dump(mode="json") for r in rows_a], sort_keys=True, separators=(",", ":")
    )
    payload_b = json.dumps(
        [r.model_dump(mode="json") for r in rows_b], sort_keys=True, separators=(",", ":")
    )
    assert payload_a == payload_b, "run_comparison is not deterministic for identical inputs"


@pytest.mark.parametrize(
    "report_path",
    sorted(REPORTS_DIR.glob("*.json")) if REPORTS_DIR.exists() else [],
    ids=lambda p: p.name,
)
def test_invariant_committed_reports_roundtrip_schema(report_path: Path):
    payload = json.loads(report_path.read_text())
    rows = payload.get("rows")
    assert isinstance(rows, list) and rows, f"{report_path.name}: no rows"

    for row in rows:
        reparsed = BenchmarkResult.model_validate(row)
        assert reparsed.n_license_clean <= reparsed.n_records, (
            f"{report_path.name}: n_license_clean > n_records on source={row.get('source')!r}"
        )
        assert 0.0 <= reparsed.mean_quality <= 1.0, (
            f"{report_path.name}: mean_quality out of [0, 1] on source={row.get('source')!r}"
        )
