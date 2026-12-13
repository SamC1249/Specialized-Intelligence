"""Unit tests for `scripts/check_regression.py`.

Run as a plain module import; no subprocess, no IO beyond tmp_path.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from check_regression import compare_reports, main  # noqa: E402


def _row(source: str, **kwargs):
    row = {
        "source": source,
        "mean_quality": 0.5,
        "n_license_clean": 1,
        "total_duration_s": 100.0,
        "n_records": 1,
        "p50_quality": 0.5,
        "p90_quality": 0.5,
        "unique_authors": 1,
        "query_terms": ["cooking"],
        "notes": "",
    }
    row.update(kwargs)
    return row


def _by_source(rows):
    return {r["source"]: r for r in rows}


def test_no_regression_when_metrics_match():
    base = _by_source([_row("wikimedia")])
    cand = _by_source([_row("wikimedia")])
    assert compare_reports(base, cand, abs_tol=0.05) == []


def test_small_drop_within_tolerance_is_ok():
    base = _by_source([_row("wikimedia", mean_quality=0.60)])
    cand = _by_source([_row("wikimedia", mean_quality=0.57)])
    assert compare_reports(base, cand, abs_tol=0.05) == []


def test_large_drop_triggers_failure():
    base = _by_source([_row("wikimedia", mean_quality=0.60)])
    cand = _by_source([_row("wikimedia", mean_quality=0.30)])
    failures = compare_reports(base, cand, abs_tol=0.05)
    assert any("mean_quality regressed" in f for f in failures)


def test_missing_source_triggers_failure():
    base = _by_source([_row("wikimedia"), _row("peertube")])
    cand = _by_source([_row("wikimedia")])
    failures = compare_reports(base, cand, abs_tol=0.05)
    assert any("peertube" in f and "missing" in f for f in failures)


def test_new_source_in_candidate_is_allowed():
    base = _by_source([_row("wikimedia")])
    cand = _by_source([_row("wikimedia"), _row("youtube_cc")])
    assert compare_reports(base, cand, abs_tol=0.05) == []


def test_cli_reports_regression(tmp_path):
    base_path = tmp_path / "base.json"
    cand_path = tmp_path / "cand.json"
    base_path.write_text(json.dumps({"rows": [_row("wikimedia", mean_quality=0.80)]}))
    cand_path.write_text(json.dumps({"rows": [_row("wikimedia", mean_quality=0.20)]}))
    code = main(
        [
            "--baseline",
            str(base_path),
            "--candidate",
            str(cand_path),
            "--abs-tol",
            "0.05",
        ]
    )
    assert code == 1


def test_cli_passes_on_clean(tmp_path):
    base_path = tmp_path / "base.json"
    cand_path = tmp_path / "cand.json"
    rows = {"rows": [_row("wikimedia")]}
    base_path.write_text(json.dumps(rows))
    cand_path.write_text(json.dumps(rows))
    code = main(
        [
            "--baseline",
            str(base_path),
            "--candidate",
            str(cand_path),
        ]
    )
    assert code == 0
