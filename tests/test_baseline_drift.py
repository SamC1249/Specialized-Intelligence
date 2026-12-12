"""Baseline snapshot: catch silent quality-formula or adapter regressions.

Re-runs `python -m specint compare --fixtures` in-process and asserts the
resulting per-source aggregates match the committed baseline within a
tight tolerance. If a change is intentional, regenerate the baseline:

    python3 -m specint compare --fixtures --terms cooking recipe \\
        --output reports/baseline-2026-12-12.json \\
        --notes fixture-baseline-v2

and update the date constant below.
"""

from __future__ import annotations

import json
from pathlib import Path

from specint.cli import load_fixture_records
from specint.compare import run_comparison
from specint.records import SourceQuery

BASELINE_PATH = Path(__file__).resolve().parents[1] / "reports" / "baseline-2026-12-12.json"
TOLERANCE = 0.005


def test_baseline_fixture_snapshot_matches():
    assert BASELINE_PATH.exists(), f"missing baseline at {BASELINE_PATH}"
    baseline = json.loads(BASELINE_PATH.read_text())

    query = SourceQuery(**baseline["query"])
    by_source = load_fixture_records(query)
    assert by_source, "fixture loader returned no sources"
    rows = run_comparison(query, by_source, notes="fixture-baseline-v2")

    got = {row.source: row for row in rows}
    expected = {row["source"]: row for row in baseline["rows"]}

    assert set(got.keys()) == set(
        expected.keys()
    ), f"source set drift: {set(got.keys()) ^ set(expected.keys())}"
    for source, row in got.items():
        exp = expected[source]
        assert row.n_records == exp["n_records"], f"{source}: n_records drift"
        assert row.n_license_clean == exp["n_license_clean"], f"{source}: license drift"
        assert (
            abs(row.mean_quality - exp["mean_quality"]) < TOLERANCE
        ), f"{source}: mean_quality drifted {row.mean_quality} vs {exp['mean_quality']}"
        assert (
            abs(row.total_duration_s - exp["total_duration_s"]) < 1.0
        ), f"{source}: duration drift"
