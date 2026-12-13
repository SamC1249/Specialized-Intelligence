"""Source adapters. Each adapter subclasses `BaseSource`.

Adding a new source:
  1. Create a new module in this package.
  2. Implement `parse(raw)` (pure) and `search(query)` (may do I/O).
  3. Register it in `REGISTRY` below.
  4. Add a fixture under `tests/fixtures/<source>/` and a unit test.
  5. Register a fixture loader in `FIXTURE_LOADERS` so
     `python -m specint compare --fixtures` picks up the new source
     automatically for CI regression checks.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from specint.records import SourceQuery, VideoRecord
from specint.sources.archive_org import ArchiveOrgSource
from specint.sources.base import BaseSource
from specint.sources.common_crawl import CommonCrawlRecipeSource
from specint.sources.peertube import PeerTubeSource
from specint.sources.wikimedia import WikimediaCommonsSource

REGISTRY: dict[str, type[BaseSource]] = {
    "wikimedia": WikimediaCommonsSource,
    "archive_org": ArchiveOrgSource,
    "peertube": PeerTubeSource,
    "common_crawl": CommonCrawlRecipeSource,
}

# `FIXTURE_LOADERS[slug](fixtures_dir, query) -> list[VideoRecord]`.
# Must stay in sync with `tests/fixtures/<slug>/`.
FixtureLoader = Callable[[Path, SourceQuery], list[VideoRecord]]


def _wikimedia_fixture(fixtures_dir: Path, query: SourceQuery) -> list[VideoRecord]:
    raw = json.loads((fixtures_dir / "wikimedia/search_pasta.json").read_text())
    return WikimediaCommonsSource().parse(raw, query)


def _archive_org_fixture(fixtures_dir: Path, query: SourceQuery) -> list[VideoRecord]:
    raw = json.loads((fixtures_dir / "archive_org/search_cooking.json").read_text())
    return ArchiveOrgSource().parse(raw, query)


def _peertube_fixture(fixtures_dir: Path, query: SourceQuery) -> list[VideoRecord]:
    raw = json.loads((fixtures_dir / "peertube/search_cooking.json").read_text())
    return PeerTubeSource().parse(raw, query)


def _common_crawl_fixture(fixtures_dir: Path, query: SourceQuery) -> list[VideoRecord]:
    html = (fixtures_dir / "common_crawl/recipe_page.html").read_text()
    raw = {"html": html, "url": "https://example.test/recipes/garlic-butter-pasta"}
    return CommonCrawlRecipeSource().parse(raw, query)


FIXTURE_LOADERS: dict[str, FixtureLoader] = {
    "wikimedia": _wikimedia_fixture,
    "archive_org": _archive_org_fixture,
    "peertube": _peertube_fixture,
    "common_crawl": _common_crawl_fixture,
}


def default_fixtures_dir() -> Path:
    """Resolve the on-disk fixtures directory relative to the repo root."""
    return (Path(__file__).resolve().parents[3] / "tests" / "fixtures").resolve()


def load_fixture_records(
    query: SourceQuery,
    *,
    fixtures_dir: Path | None = None,
    only: set[str] | None = None,
) -> dict[str, list[VideoRecord]]:
    """Load fixture-driven `VideoRecord`s for every registered source.

    Used by the e2e tests and by `python -m specint compare --fixtures`
    so CI runs the *same* parse path as the test suite and the
    comparison harness produces a report that can be regression-gated
    against a frozen baseline.
    """
    root = fixtures_dir or default_fixtures_dir()
    out: dict[str, list[VideoRecord]] = {}
    for slug, loader in FIXTURE_LOADERS.items():
        if only and slug not in only:
            continue
        out[slug] = loader(root, query)
    return out


__all__ = [
    "FIXTURE_LOADERS",
    "REGISTRY",
    "ArchiveOrgSource",
    "BaseSource",
    "CommonCrawlRecipeSource",
    "FixtureLoader",
    "PeerTubeSource",
    "WikimediaCommonsSource",
    "default_fixtures_dir",
    "load_fixture_records",
]
