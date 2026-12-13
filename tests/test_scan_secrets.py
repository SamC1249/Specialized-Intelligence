"""Unit tests for `scripts/scan_secrets.py`."""

from __future__ import annotations

import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

from scan_secrets import scan  # noqa: E402


def test_clean_file_is_clean(tmp_path):
    f = tmp_path / "clean.py"
    f.write_text("print('hello world')\n")
    assert scan([f]) == []


def test_catches_google_api_key(tmp_path):
    f = tmp_path / "bad.py"
    f.write_text('KEY = "AIza' + "A" * 35 + '"\n')
    findings = scan([f])
    assert findings
    assert findings[0][2] == "google_api_key"


def test_catches_bearer_header(tmp_path):
    f = tmp_path / "bad.py"
    sample = 'headers = {"Authorization": "Bearer ' + "abcdefghijklmnopqrstuvwx1234" + '"}\n'
    f.write_text(sample)
    findings = scan([f])
    assert findings
    assert any(name == "bearer_header" for _, _, name, _ in findings)


def test_allowlist_literal_suppresses(tmp_path):
    f = tmp_path / "ok.py"
    f.write_text('FAKE = "AIza' + "A" * 35 + '"  # specint-scan-ignore (documented placeholder)\n')
    assert scan([f]) == []
