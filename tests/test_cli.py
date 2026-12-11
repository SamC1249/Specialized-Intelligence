import json
from pathlib import Path

from specint.cli import main


def test_cli_sources_lists_registry(capsys):
    rc = main(["sources"])
    assert rc == 0
    out = capsys.readouterr().out
    for slug in ("wikimedia", "archive_org", "peertube", "common_crawl"):
        assert slug in out


def test_cli_languages_lists_seed_terms(capsys):
    rc = main(["languages"])
    assert rc == 0
    out = capsys.readouterr().out
    for lang in ("en", "es", "fr", "ja", "zh", "hi"):
        assert lang in out


def test_cli_compare_fixtures_writes_json(tmp_path: Path):
    out = tmp_path / "report.json"
    rc = main(["compare", "--fixtures", "--terms", "cooking", "--output", str(out)])
    assert rc == 0
    payload = json.loads(out.read_text())
    assert "query" in payload
    assert "rows" in payload
    sources = {row["source"] for row in payload["rows"]}
    assert "__total__" in sources
    # new BenchmarkResult fields must be present on every row
    for row in payload["rows"]:
        assert "dedup_savings" in row
        assert "shannon_keyword_entropy" in row
        assert "author_gini" in row
        assert "mean_procedural_density" in row


def test_cli_compare_language_expands_terms(tmp_path: Path):
    out = tmp_path / "report.json"
    rc = main(["compare", "--fixtures", "--languages", "en", "es", "--output", str(out)])
    assert rc == 0
    payload = json.loads(out.read_text())
    assert "cocina" in payload["query"]["terms"]
    assert "cooking" in payload["query"]["terms"]


def test_cli_compare_no_dedup_flag(tmp_path: Path):
    out = tmp_path / "report.json"
    rc = main(["compare", "--fixtures", "--terms", "cooking", "--no-dedup", "--output", str(out)])
    assert rc == 0


def test_cli_compare_refuses_live_without_env(monkeypatch, tmp_path: Path):
    monkeypatch.delenv("SPECINT_RUN_INTEGRATION", raising=False)
    rc = main(["compare", "--terms", "cooking", "--output", str(tmp_path / "out.json")])
    assert rc == 2
