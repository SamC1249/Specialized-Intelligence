"""Pre-commit secret / live-credential scanner.

Scans staged files for obvious credential shapes that must never land in
this repo — in particular inside `tests/fixtures/`, where a real
`Authorization: Bearer ...` header would end up on PyPI the moment we
publish. The scan is intentionally cheap and local; it is not a
substitute for a real secret-scanning service.

Exit codes:
  0  clean
  1  suspicious match found
  2  argument error

Run manually:
  python scripts/scan_secrets.py tests/ src/
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SUSPICIOUS_PATTERNS: dict[str, re.Pattern[str]] = {
    "google_api_key": re.compile(r"AIza[0-9A-Za-z_\-]{35}"),
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "slack_token": re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}"),
    "bearer_header": re.compile(
        r"Authorization['\"]?\s*[:=]?[\s'\",]*Bearer\s+[A-Za-z0-9._\-]{20,}"
    ),
    "private_key_block": re.compile(r"-----BEGIN (RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----"),
    "youtube_api_hint": re.compile(r"[?&]key=AIza[0-9A-Za-z_\-]{35}"),
    "generic_secret_var": re.compile(
        r"(?:api[_-]?key|secret|token|password)\s*[:=]\s*['\"][A-Za-z0-9/_\-]{24,}['\"]",
        re.IGNORECASE,
    ),
}

TEXT_SUFFIXES = {
    ".py",
    ".md",
    ".json",
    ".yaml",
    ".yml",
    ".toml",
    ".cfg",
    ".ini",
    ".txt",
    ".nq",
    ".html",
    ".xml",
}

ALLOWLIST_LITERAL = "specint-scan-ignore"


def _iter_paths(roots: list[Path]) -> list[Path]:
    out: list[Path] = []
    for root in roots:
        if root.is_file():
            out.append(root)
            continue
        if not root.exists():
            continue
        for p in root.rglob("*"):
            if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES:
                out.append(p)
    return out


def scan(paths: list[Path]) -> list[tuple[Path, int, str, str]]:
    findings: list[tuple[Path, int, str, str]] = []
    for path in paths:
        try:
            text = path.read_text(errors="replace")
        except OSError:
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            if ALLOWLIST_LITERAL in line:
                continue
            for name, pattern in SUSPICIOUS_PATTERNS.items():
                if pattern.search(line):
                    findings.append((path, lineno, name, line.strip()[:160]))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, default=[Path(".")])
    args = parser.parse_args(argv)

    files = _iter_paths(args.paths)
    findings = scan(files)

    if findings:
        print("SUSPICIOUS CREDENTIAL-LIKE CONTENT FOUND:", file=sys.stderr)
        for path, lineno, name, line in findings:
            print(f"  {path}:{lineno}: [{name}] {line}", file=sys.stderr)
        print(
            f"\nIf this is a documented example, append the literal "
            f"`{ALLOWLIST_LITERAL}` to that line as a trailing comment "
            f"to suppress.",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
