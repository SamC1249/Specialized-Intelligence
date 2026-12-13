import json
from pathlib import Path

from specint.cli import main


def test_cli_sources_lists_registry(capsys):
    rc = main(["sources"])
    assert rc == 0
    out = capsys.readouterr().out
    for slug in ("wikimedia", "archive_org", "peertube", "common_crawl"):
        assert slug in out


def test_cli_compare_fixtures_writes_json(tmp_path: Path, capsys):
    out = tmp_path / "report.json"
    rc = main(["compare", "--fixtures", "--terms", "cooking", "--output", str(out)])
    assert rc == 0
    payload = json.loads(out.read_text())
    assert "query" in payload
    assert "rows" in payload
    sources = {row["source"] for row in payload["rows"]}
    assert "__total__" in sources


def test_cli_compare_refuses_live_without_env(monkeypatch, tmp_path: Path):
    monkeypatch.delenv("SPECINT_RUN_INTEGRATION", raising=False)
    rc = main(["compare", "--terms", "cooking", "--output", str(tmp_path / "out.json")])
    assert rc == 2


def test_cli_domains_lists_registry(capsys):
    rc = main(["domains"])
    assert rc == 0
    out = capsys.readouterr().out
    assert "cooking" in out
    assert "surgery" in out


def test_cli_compare_with_domain_and_language(tmp_path: Path):
    out = tmp_path / "report.json"
    rc = main(
        [
            "compare",
            "--fixtures",
            "--domain",
            "cooking",
            "--language",
            "fr",
            "--output",
            str(out),
        ]
    )
    assert rc == 0
    payload = json.loads(out.read_text())
    assert payload["domain"] == "cooking"
    assert "cuisine" in payload["query"]["terms"]


def test_cli_delta_reports_regressions(tmp_path: Path, capsys):
    base = tmp_path / "baseline.json"
    cand = tmp_path / "candidate.json"
    base.write_text(
        json.dumps(
            {
                "rows": [
                    {"source": "wikimedia", "mean_quality": 0.60, "n_records": 2},
                    {"source": "__total__", "mean_quality": 0.50, "n_records": 5},
                ]
            }
        )
    )
    cand.write_text(
        json.dumps(
            {
                "rows": [
                    {"source": "wikimedia", "mean_quality": 0.40, "n_records": 2},
                    {"source": "__total__", "mean_quality": 0.55, "n_records": 5},
                ]
            }
        )
    )
    rc = main(["delta", str(base), str(cand), "--threshold", "0.05", "--fail-on-regression"])
    assert rc == 3
    out = capsys.readouterr().out
    payload = json.loads(out)
    regressions = " ".join(payload["regressions"])
    assert "wikimedia" in regressions


def test_cli_delta_no_regression_exits_zero(tmp_path: Path):
    base = tmp_path / "baseline.json"
    cand = tmp_path / "candidate.json"
    base.write_text(json.dumps({"rows": [{"source": "wikimedia", "mean_quality": 0.60}]}))
    cand.write_text(json.dumps({"rows": [{"source": "wikimedia", "mean_quality": 0.61}]}))
    rc = main(["delta", str(base), str(cand), "--fail-on-regression", "--threshold", "0.0"])
    assert rc == 0
