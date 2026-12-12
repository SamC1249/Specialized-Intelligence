"""Static guard: no YouTube/CDN bytes-fetching library may be imported from `src/`.

Rationale: see `docs/artifacts/webvid-and-the-lawsuits.md`. Resolving
a stored video ID to its media bytes against a site whose ToS
disallows it is the specific failure mode that produced the Panda-70M
class-action complaint (Case 3:25-cv-10287, N.D. Cal., Apr 2026).

Future media-touching code must land under
`src/specint/pipeline/stage2.py` (not shipped yet) and must gate on
`SPECINT_RUN_STAGE2=1` AND `license.is_redistributable`.

This test does a textual scan rather than a dynamic import so it
catches offending code before it runs (a dynamic `importlib` call
would bypass a runtime check).
"""

from __future__ import annotations

import re
from pathlib import Path

SRC = Path(__file__).parent.parent / "src"

FORBIDDEN_MODULES = (
    "yt_dlp",
    "yt-dlp",
    "youtube_dl",
    "pytube",
    "pafy",
    "scdl",
)

FORBIDDEN_DATASET_FILENAMES = (
    "HD-VILA-100M",
    "HD-VG-130M",
    "HowTo100M",
    "Panda-70M",
    "Koala-36M",
    "VidGen-1M",
    "LVD-2M",
    "OpenVid-1M",
    "WebVid-10M",
)


def _python_files() -> list[Path]:
    return [p for p in SRC.rglob("*.py") if p.is_file()]


def test_no_forbidden_module_imports():
    offenders: list[tuple[str, str]] = []
    import_re = re.compile(r"(?:^|\n)\s*(?:import|from)\s+([A-Za-z0-9_]+)")
    for path in _python_files():
        text = path.read_text()
        for match in import_re.finditer(text):
            mod = match.group(1)
            for bad in FORBIDDEN_MODULES:
                if mod.lower() == bad.lower().replace("-", "_"):
                    offenders.append((str(path.relative_to(SRC.parent)), mod))
    assert offenders == [], (
        "disallowed YouTube/CDN bytes-fetching libraries are imported in src/: "
        f"{offenders}. Any media-touching code must land under "
        "src/specint/pipeline/stage2.py and gate on SPECINT_RUN_STAGE2=1."
    )


def test_no_forbidden_dataset_filename_references():
    offenders: list[tuple[str, str]] = []
    for path in _python_files():
        text = path.read_text()
        for bad in FORBIDDEN_DATASET_FILENAMES:
            if bad in text:
                offenders.append((str(path.relative_to(SRC.parent)), bad))
    assert offenders == [], (
        "references to YouTube-derived URL-list datasets appear in src/: "
        f"{offenders}. See docs/artifacts/webvid-and-the-lawsuits.md for why "
        "we do not ingest HD-VILA/HD-VG/HowTo100M/Panda-70M/Koala-36M/etc. "
        "Discuss them in docs/, not in code."
    )
