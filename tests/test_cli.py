import json
from pathlib import Path

from specint.cli import main


def test_cli_sources_lists_registry(capsys):
    rc = main(["sources"])
    assert rc == 0
    out = capsys.readouterr().out
    for slug in ("wikimedia", "wikimedia_category", "archive_org", "peertube", "common_crawl"):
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
    assert "__dedup_total__" in sources


def test_cli_compare_refuses_live_without_env(monkeypatch, tmp_path: Path):
    monkeypatch.delenv("SPECINT_RUN_INTEGRATION", raising=False)
    rc = main(["compare", "--terms", "cooking", "--output", str(tmp_path / "out.json")])
    assert rc == 2


def test_cli_yield_fixtures_writes_report(tmp_path: Path, capsys):
    out = tmp_path / "yield.json"
    rc = main(["yield", "--fixtures", "--terms", "cooking", "recipe", "--output", str(out)])
    assert rc == 0
    payload = json.loads(out.read_text())
    assert "per_source" in payload
    assert "est_total_license_clean_hours" in payload
    assert payload["sample_total_records"] >= 1
    assert payload["est_unique_after_dedup_records"] >= 1


def test_cli_yield_refuses_live_without_env(monkeypatch, tmp_path: Path):
    monkeypatch.delenv("SPECINT_RUN_INTEGRATION", raising=False)
    rc = main(["yield", "--terms", "cooking", "--output", str(tmp_path / "y.json")])
    assert rc == 2
