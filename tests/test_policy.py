"""Policy invariants our pipeline must never violate.

These tests encode the hard constraints from `AGENTS.md` and
`docs/plan-2026-12-12.md` as executable guards so a future refactor
cannot silently loosen them. Each test asserts a property that would
be legally or operationally dangerous to break:

  1. No `media_url` without a redistributable license.
  2. `common_crawl` never emits `media_url` — the hosting page does
     not own the embedded video.
  3. `License.UNKNOWN` records never count as license-clean.
  4. Every registered source has a non-empty `slug` and parses its
     checked-in fixture into at least one record.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from specint.compare import run_comparison
from specint.quality import score_records
from specint.records import License, SourceQuery
from specint.sources import REGISTRY
from specint.sources.archive_org import ArchiveOrgSource
from specint.sources.common_crawl import CommonCrawlRecipeSource
from specint.sources.peertube import PeerTubeSource
from specint.sources.wikimedia import WikimediaCommonsSource

FIXTURES = Path(__file__).parent / "fixtures"
QUERY = SourceQuery(terms=["cooking", "recipe"], max_results=25)


def _load_all_fixture_records() -> dict[str, list]:
    return {
        "wikimedia": WikimediaCommonsSource().parse(
            json.loads((FIXTURES / "wikimedia/search_pasta.json").read_text()), QUERY
        ),
        "archive_org": ArchiveOrgSource().parse(
            json.loads((FIXTURES / "archive_org/search_cooking.json").read_text()), QUERY
        ),
        "peertube": PeerTubeSource().parse(
            json.loads((FIXTURES / "peertube/search_cooking.json").read_text()), QUERY
        ),
        "common_crawl": CommonCrawlRecipeSource().parse(
            {
                "html": (FIXTURES / "common_crawl/recipe_page.html").read_text(),
                "url": "https://example.test/recipes/garlic-butter-pasta",
            },
            QUERY,
        ),
    }


def test_no_media_without_redistributable_license():
    by_source = _load_all_fixture_records()
    offenders: list[tuple[str, str]] = []
    for slug, records in by_source.items():
        for r in records:
            if r.media_url is not None and not r.license.is_redistributable:
                offenders.append((slug, r.id))
    assert offenders == [], (
        f"records expose media_url under a non-redistributable license: {offenders}"
    )


def test_common_crawl_never_emits_media():
    records = _load_all_fixture_records()["common_crawl"]
    assert records, "common_crawl fixture must parse at least one record"
    for r in records:
        assert r.source == "common_crawl"
        assert r.media_url is None, (
            f"common_crawl must never set media_url (got {r.media_url!r} for {r.id})"
        )
        assert r.license is License.UNKNOWN, (
            "common_crawl must default to License.UNKNOWN — the page does not own the video"
        )


def test_unknown_license_is_not_counted_as_license_clean():
    by_source = _load_all_fixture_records()
    rows = run_comparison(QUERY, by_source, notes="policy-test")

    unknown_by_source: dict[str, int] = {}
    for slug, records in by_source.items():
        unknown_by_source[slug] = sum(1 for r in records if r.license is License.UNKNOWN)

    for row in rows:
        if row.source == "__total__":
            continue
        clean_plus_unknown = row.n_license_clean + unknown_by_source.get(row.source, 0)
        assert row.n_license_clean <= row.n_records - unknown_by_source.get(row.source, 0), (
            f"{row.source}: n_license_clean {row.n_license_clean} must exclude "
            f"UNKNOWN ({unknown_by_source[row.source]}) records out of {row.n_records}; "
            f"clean_plus_unknown={clean_plus_unknown}"
        )


@pytest.mark.parametrize("slug", sorted(REGISTRY))
def test_every_registered_source_has_slug_and_parses_fixture(slug: str):
    cls = REGISTRY[slug]
    assert cls.slug == slug, f"{cls.__name__}.slug ({cls.slug!r}) must match registry key {slug!r}"

    by_source = _load_all_fixture_records()
    assert slug in by_source, f"no fixture loader wired for {slug}"
    assert by_source[slug], (
        f"{slug} fixture must parse to at least one record so CI can detect silent regressions"
    )


def test_quality_scored_records_are_bounded():
    by_source = _load_all_fixture_records()
    for records in by_source.values():
        for r in score_records(records):
            assert r.quality_score is not None
            assert 0.0 <= r.quality_score <= 1.0, (
                f"quality_score out of [0,1] for {r.id}: {r.quality_score}"
            )
