"""`python -m specint` CLI."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path

from specint.compare import run_comparison
from specint.domains import DOMAINS, get_domain
from specint.records import SourceQuery, VideoRecord
from specint.sources import REGISTRY

DEFAULT_TERMS = ["cooking", "recipe"]
DEFAULT_FIXTURES_DIR = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
_FIXTURE_KIND: dict[str, str] = {
    "wikimedia": "json",
    "archive_org": "json",
    "peertube": "json",
    "common_crawl": "html",
}


def _cmd_sources(_: argparse.Namespace) -> int:
    for slug, cls in sorted(REGISTRY.items()):
        print(f"{slug}\t{cls.__module__}.{cls.__name__}")
    return 0


def _cmd_domains(_: argparse.Namespace) -> int:
    for slug, domain in sorted(DOMAINS.items()):
        langs = ",".join(domain.languages())
        print(f"{slug}\t{langs}\t{domain.description}")
    return 0


def _resolve_terms(args: argparse.Namespace) -> tuple[list[str], str | None]:
    if args.terms:
        return list(args.terms), args.domain
    if args.domain or args.language:
        domain = get_domain(args.domain)
        terms = domain.terms_for(args.language)
        if not terms:
            terms = domain.terms_for("en")
        return terms, domain.slug
    return list(DEFAULT_TERMS), None


def _load_fixture(slug: str, query: SourceQuery, fixtures_dir: Path) -> list[VideoRecord]:
    kind = _FIXTURE_KIND.get(slug)
    if kind is None:
        return []
    src_dir = fixtures_dir / slug
    if not src_dir.is_dir():
        return []
    cls = REGISTRY[slug]
    src = cls()
    records: list[VideoRecord] = []
    glob = "*.json" if kind == "json" else "*.html"
    for path in sorted(src_dir.glob(glob)):
        try:
            if kind == "json":
                raw = json.loads(path.read_text())
            else:
                raw = {
                    "html": path.read_text(),
                    "url": f"https://example.test/{slug}/{path.stem}",
                }
            records.extend(src.parse(raw, query))
        except Exception:
            continue
    return records


def _cmd_compare(args: argparse.Namespace) -> int:
    terms, domain_slug = _resolve_terms(args)
    query = SourceQuery(terms=terms, max_results=args.max_results, language=args.language)
    only = set(args.only) if args.only else None
    domain = get_domain(domain_slug) if domain_slug else None

    by_source: dict[str, list] = {}
    if args.fixtures:
        fixtures_dir = Path(args.fixtures_dir) if args.fixtures_dir else DEFAULT_FIXTURES_DIR
        for slug in REGISTRY:
            if only and slug not in only:
                continue
            by_source[slug] = _load_fixture(slug, query, fixtures_dir)
    elif os.environ.get("SPECINT_RUN_INTEGRATION") != "1":
        print(
            "refusing to hit live network without SPECINT_RUN_INTEGRATION=1; pass --fixtures for an offline dry run.",
            file=sys.stderr,
        )
        return 2
    else:
        for slug, cls in REGISTRY.items():
            if only and slug not in only:
                continue
            try:
                records = list(cls().search(query))
            except Exception as exc:  # pragma: no cover - integration only
                print(f"[warn] {slug} failed: {exc}", file=sys.stderr)
                records = []
            by_source[slug] = records

    rows = run_comparison(query, by_source, notes=args.notes or "", domain=domain)
    payload = {
        "query": query.model_dump(mode="json"),
        "domain": domain_slug,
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


_DELTA_KEYS = (
    "n_records",
    "n_license_clean",
    "n_unique",
    "n_cross_source_dupes",
    "total_duration_s",
    "mean_quality",
    "p50_quality",
    "p90_quality",
    "unique_authors",
)


def _index_rows(rows: list[dict]) -> dict[str, dict]:
    return {row["source"]: row for row in rows}


def _cmd_delta(args: argparse.Namespace) -> int:
    baseline = json.loads(Path(args.baseline).read_text())
    candidate = json.loads(Path(args.candidate).read_text())
    base_rows = _index_rows(baseline.get("rows", []))
    cand_rows = _index_rows(candidate.get("rows", []))

    sources = sorted(set(base_rows) | set(cand_rows))
    delta_rows: list[dict] = []
    regressions: list[str] = []
    for source in sources:
        base = base_rows.get(source, {})
        cand = cand_rows.get(source, {})
        row: dict = {"source": source}
        for k in _DELTA_KEYS:
            b = float(base.get(k, 0) or 0)
            c = float(cand.get(k, 0) or 0)
            row[k] = {"baseline": b, "candidate": c, "delta": c - b}
        delta_rows.append(row)
        mq = row["mean_quality"]["delta"]
        if mq < -args.threshold:
            regressions.append(f"{source}: mean_quality {mq:+.4f}")

    payload = {
        "baseline_path": str(args.baseline),
        "candidate_path": str(args.candidate),
        "threshold": args.threshold,
        "regressions": regressions,
        "rows": delta_rows,
    }
    print(json.dumps(payload, indent=2, sort_keys=True))
    if args.output:
        Path(args.output).write_text(json.dumps(payload, indent=2, sort_keys=True))
    if regressions and args.fail_on_regression:
        return 3
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="specint")
    sub = p.add_subparsers(dest="command", required=True)

    p_sources = sub.add_parser("sources", help="list registered sources")
    p_sources.set_defaults(func=_cmd_sources)

    p_domains = sub.add_parser("domains", help="list registered domains")
    p_domains.set_defaults(func=_cmd_domains)

    p_cmp = sub.add_parser("compare", help="run the comparison harness")
    p_cmp.add_argument("--terms", nargs="*", help="search terms (overrides --domain)")
    p_cmp.add_argument("--domain", help="domain slug (default: cooking)")
    p_cmp.add_argument("--language", help="BCP-47 seed-term pack for the domain")
    p_cmp.add_argument("--only", nargs="*", help="restrict to these source slugs")
    p_cmp.add_argument("--max-results", type=int, default=25)
    p_cmp.add_argument(
        "--fixtures",
        action="store_true",
        help="offline mode: parse checked-in fixtures instead of hitting the network",
    )
    p_cmp.add_argument(
        "--fixtures-dir", help="override the fixture directory (default: tests/fixtures/)"
    )
    p_cmp.add_argument("--output", help="output JSON path")
    p_cmp.add_argument("--notes", help="free-form note attached to every row")
    p_cmp.set_defaults(func=_cmd_compare)

    p_delta = sub.add_parser("delta", help="diff two comparison reports per source")
    p_delta.add_argument("baseline", help="path to baseline JSON report")
    p_delta.add_argument("candidate", help="path to candidate JSON report")
    p_delta.add_argument(
        "--threshold",
        type=float,
        default=0.0,
        help="warn/fail if mean_quality drops by more than this (per source)",
    )
    p_delta.add_argument(
        "--fail-on-regression",
        action="store_true",
        help="exit 3 if any source regresses beyond --threshold",
    )
    p_delta.add_argument("--output", help="also write the delta JSON here")
    p_delta.set_defaults(func=_cmd_delta)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
