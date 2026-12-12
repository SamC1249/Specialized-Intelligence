#!/usr/bin/env python3
"""Lint `plan.md` entries.

Every non-comment, non-blank, non-heading line in plan.md that starts
with a dash must match the canonical form:

    - [<Role>-Agent @ YYYY-MM-DDTHH:MM:SSZ] <summary>

Roles are Adversarial-Agent, Coding-Agent, or Reviewer-Agent (per
`AGENTS.md`). This script is a pre-commit hook; it reads plan.md from
the repo root and exits non-zero on any violation, printing the line
number and the offending text.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ENTRY_RE = re.compile(
    r"^- \[(Adversarial-Agent|Coding-Agent|Reviewer-Agent) @ "
    r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\] .+"
)


def main(path: Path) -> int:
    if not path.exists():
        print(f"{path}: not found", file=sys.stderr)
        return 1
    bad: list[tuple[int, str]] = []
    for i, raw in enumerate(path.read_text().splitlines(), start=1):
        line = raw.rstrip()
        if not line.startswith("- "):
            continue
        if ENTRY_RE.match(line):
            continue
        bad.append((i, line))
    if bad:
        print(f"{path}: {len(bad)} malformed plan.md entries:", file=sys.stderr)
        for i, line in bad:
            print(f"  line {i}: {line}", file=sys.stderr)
        print(
            "\nExpected format: "
            "'- [Role-Agent @ YYYY-MM-DDTHH:MM:SSZ] summary' "
            "where Role is Adversarial, Coding, or Reviewer.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("plan.md")
    raise SystemExit(main(target))
