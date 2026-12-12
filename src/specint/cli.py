"""`python -m specint` CLI."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from specint.compare import estimate, run_comparison
from specint.records import SourceQuery, VideoRecord
from specint.sources import REGISTRY
from specint.sources.archive_org import ArchiveOrgSource
from specint.sources.common_crawl import CommonCrawlRecipeSource
from specint.sources.peertube import PeerTubeSource
from specint.sources.wikimedia import WikimediaCommonsSource
from specint.sources.wikimedia_category import WikimediaCategorySource

DEFAULT_TERMS = ["cooking", "recipe"]


def _fixture_root() -> Path:
    env = os.environ.get("SPECINT_FIXTURES_DIR")
    if env:
        return Path(env)
    return Path(__file__).resolve().parents[2] / "tests" / "fixtures"


def load_fixture_records(query: SourceQuery) -> dict[str, list[VideoRecord]]:
    root = _fixture_root()
    out: dict[str, list[VideoRecord]] = {}

    wiki_path = root / "wikimedia" / "search_pasta.json"
    if wiki_path.exists():
        out["wikimedia"] = WikimediaCommonsSource().parse(json.loads(wiki_path.read_text()), query)

    cat_path = root / "wikimedia_category" / "category_videos_of_cooking.json"
    if cat_path.exists():
        out["wikimedia_category"] = WikimediaCategorySource().parse(
            json.loads(cat_path.read_text()), query
        )

    ia_path = root / "archive_org" / "search_cooking.json"
    if ia_path.exists():
        out["archive_org"] = ArchiveOrgSource().parse(json.loads(ia_path.read_text()), query)

    pt_path = root / "peertube" / "search_cooking.json"
    if pt_path.exists():
        out["peertube"] = PeerTubeSource().parse(json.loads(pt_path.read_text()), query)

    cc_path = root / "common_crawl" / "recipe_page.html"
    if cc_path.exists():
        out["common_crawl"] = CommonCrawlRecipeSource().parse(
            {
                "html": cc_path.read_text(),
                "url": "https://example.test/recipes/garlic-butter-pasta",
            },
            query,
        )

    return out


def _cmd_sources(_: argparse.Namespace) -> int:
    for slug, cls in sorted(REGISTRY.items()):
        print(f"{slug}\t{cls.__module__}.{cls.__name__}")
    return 0


class _RefuseLive(RuntimeError):
    """Signal to the CLI entry points that we declined to touch the network."""


def _collect_records(args: argparse.Namespace, query: SourceQuery) -> dict[str, list[VideoRecord]]:
    only = set(args.only) if args.only else None
    by_source: dict[str, list[VideoRecord]]

    if args.fixtures:
        by_source = load_fixture_records(query)
        for slug in REGISTRY:
            by_source.setdefault(slug, [])
    elif os.environ.get("SPECINT_RUN_INTEGRATION") != "1":
        print(
            "refusing to hit live network without SPECINT_RUN_INTEGRATION=1; "
            "pass --fixtures for an offline dry run.",
            file=sys.stderr,
        )
        raise _RefuseLive()
    else:
        by_source = {}
        for slug, cls in REGISTRY.items():
            if only and slug not in only:
                continue
            try:
                by_source[slug] = list(cls().search(query))
            except Exception as exc:  # pragma: no cover - integration only
                print(f"[warn] {slug} failed: {exc}", file=sys.stderr)
                by_source[slug] = []

    if only:
        by_source = {k: v for k, v in by_source.items() if k in only}
    return by_source


def _cmd_compare(args: argparse.Namespace) -> int:
    terms = args.terms or DEFAULT_TERMS
    query = SourceQuery(terms=terms, max_results=args.max_results)
    try:
        by_source = _collect_records(args, query)
    except _RefuseLive:
        return 2
    rows = run_comparison(query, by_source, notes=args.notes or "")
    payload = {
        "query": query.model_dump(mode="json"),
        "rows": [r.model_dump(mode="json") for r in rows],
    }
    out_path = (
        Path(args.output)
        if args.output
        else Path("reports") / f"compare-{date.today().isoformat()}.json"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def _cmd_yield(args: argparse.Namespace) -> int:
    terms = args.terms or DEFAULT_TERMS
    query = SourceQuery(terms=terms, max_results=args.max_results)
    try:
        by_source = _collect_records(args, query)
    except _RefuseLive:
        return 2
    report = estimate(query, by_source, notes=args.notes or "")
    payload = report.model_dump(mode="json")
    out_path = (
        Path(args.output)
        if args.output
        else Path("reports") / f"yield-{date.today().isoformat()}.json"
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, indent=2, sort_keys=True))
    print(json.dumps(payload, indent=2, sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="specint")
    sub = p.add_subparsers(dest="command", required=True)

    p_sources = sub.add_parser("sources", help="list registered sources")
    p_sources.set_defaults(func=_cmd_sources)

    p_cmp = sub.add_parser("compare", help="run the comparison harness")
    p_cmp.add_argument("--terms", nargs="*", help="search terms")
    p_cmp.add_argument("--only", nargs="*", help="restrict to these source slugs")
    p_cmp.add_argument("--max-results", type=int, default=25)
    p_cmp.add_argument("--fixtures", action="store_true", help="offline mode (no network)")
    p_cmp.add_argument("--output", help="output JSON path")
    p_cmp.add_argument("--notes", help="free-form note attached to every row")
    p_cmp.set_defaults(func=_cmd_compare)

    p_yield = sub.add_parser("yield", help="extrapolate license-clean hours per source")
    p_yield.add_argument("--terms", nargs="*", help="search terms")
    p_yield.add_argument("--only", nargs="*", help="restrict to these source slugs")
    p_yield.add_argument("--max-results", type=int, default=25)
    p_yield.add_argument("--fixtures", action="store_true", help="offline mode (no network)")
    p_yield.add_argument("--output", help="output JSON path")
    p_yield.add_argument("--notes", help="free-form note attached to every row")
    p_yield.set_defaults(func=_cmd_yield)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
