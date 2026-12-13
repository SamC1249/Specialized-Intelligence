"""Benchmark-regression gate.

Given a candidate comparison report (JSON written by `python -m specint
compare`) and a frozen baseline report, fail if any per-source metric has
regressed beyond `--abs-tol`. Comparison is per-source and per-metric;
new sources in the candidate are allowed; missing sources in the
candidate are flagged.

Hard-wired metrics (all "higher is better"):
  - mean_quality
  - n_license_clean
  - total_duration_s

Exit codes:
  0  no regression
  1  regression detected (fail CI)
  2  argument / IO error

Run locally:
  python -m specint compare --fixtures --terms cooking recipe \
      --output reports/ci-compare.json --notes fixture-baseline
  python scripts/check_regression.py \
      --baseline reports/baseline-2026-06-20.json \
      --candidate reports/ci-compare.json
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

METRICS: tuple[str, ...] = ("mean_quality", "n_license_clean", "total_duration_s")


def _load_rows(path: Path) -> dict[str, dict[str, Any]]:
    data = json.loads(path.read_text())
    rows = data.get("rows") or []
    return {row["source"]: row for row in rows if "source" in row}


def compare_reports(
    baseline: dict[str, dict[str, Any]],
    candidate: dict[str, dict[str, Any]],
    abs_tol: float,
) -> list[str]:
    """Return a list of human-readable regression messages; empty = pass."""
    failures: list[str] = []

    for source, base_row in baseline.items():
        cand_row = candidate.get(source)
        if cand_row is None:
            failures.append(f"[{source}] missing from candidate report")
            continue
        for metric in METRICS:
            base_val = float(base_row.get(metric) or 0.0)
            cand_val = float(cand_row.get(metric) or 0.0)
            # Allow drops within tolerance; count only meaningful regressions.
            if cand_val + abs_tol < base_val:
                failures.append(
                    f"[{source}] {metric} regressed: "
                    f"{cand_val:.4f} < {base_val:.4f} - {abs_tol:.4f}"
                )
    return failures


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument(
        "--abs-tol",
        type=float,
        default=0.05,
        help="allowed absolute drop per metric (default: 0.05)",
    )
    args = parser.parse_args(argv)

    for path in (args.baseline, args.candidate):
        if not path.is_file():
            print(f"error: {path} is not a file", file=sys.stderr)
            return 2

    baseline = _load_rows(args.baseline)
    candidate = _load_rows(args.candidate)

    failures = compare_reports(baseline, candidate, abs_tol=args.abs_tol)

    if failures:
        print("REGRESSION DETECTED:", file=sys.stderr)
        for line in failures:
            print(f"  - {line}", file=sys.stderr)
        print(
            "\nIf the drop is intentional, update the baseline file in a dedicated PR.",
            file=sys.stderr,
        )
        return 1

    print(
        f"OK: no per-source metric regressed by more than {args.abs_tol} "
        f"across {len(baseline)} sources."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
