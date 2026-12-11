"""Metadata-only quality scoring.

Each scoring component returns a value in [0, 1]; the final score is a
weighted sum, also in [0, 1]. Scoring is deliberately *metadata-only* so
we can rank a backlog of millions of candidates before deciding which to
actually download.

Components (current):
  - license_clean       : 1 if license is redistributable, else 0.
  - duration            : peaks at 5 minutes (procedural sweet spot for
                          a single recipe), penalizes very short and very
                          long clips.
  - resolution          : >=720p ramps from 0 to 1.
  - text_density        : combined length of title + description +
                          recipe_steps, capped.
  - procedural_density  : continuous replacement for the earlier
                          `has_steps` binary. Rewards step count,
                          median step length, and a crude imperative-verb
                          ratio. Still 100% metadata-only.

The procedural-density signal is the whole reason cooking video is a
frontier world-model target — it's the only metric here that tries to
proxy "how much procedural supervision is on the page".

Adding a component:
  1. Implement a new `_score_*` function returning a float in [0, 1].
  2. Add it to `WEIGHTS` with a documented rationale.
  3. Update tests in `tests/test_quality.py` with the new bounds.
"""

from __future__ import annotations

import re
from collections.abc import Iterable

from specint.records import VideoRecord

WEIGHTS: dict[str, float] = {
    "license_clean": 0.35,
    "duration": 0.15,
    "resolution": 0.15,
    "text_density": 0.15,
    "procedural_density": 0.20,
}

_IMPERATIVE_VERBS = frozenset(
    {
        "add",
        "bake",
        "beat",
        "blend",
        "boil",
        "break",
        "broil",
        "brown",
        "brush",
        "chill",
        "chop",
        "coat",
        "combine",
        "cook",
        "cool",
        "cover",
        "cream",
        "crush",
        "cut",
        "dice",
        "dip",
        "drain",
        "drizzle",
        "dust",
        "fill",
        "flip",
        "fold",
        "freeze",
        "fry",
        "garnish",
        "glaze",
        "grate",
        "grill",
        "heat",
        "knead",
        "layer",
        "marinate",
        "mash",
        "measure",
        "melt",
        "microwave",
        "mince",
        "mix",
        "pat",
        "peel",
        "place",
        "poach",
        "pour",
        "preheat",
        "prepare",
        "press",
        "puree",
        "reduce",
        "remove",
        "rinse",
        "roast",
        "roll",
        "saute",
        "sauté",
        "scoop",
        "season",
        "serve",
        "set",
        "shape",
        "sieve",
        "sift",
        "simmer",
        "skim",
        "slice",
        "soak",
        "spread",
        "sprinkle",
        "steam",
        "stir",
        "strain",
        "stuff",
        "taste",
        "temper",
        "toast",
        "toss",
        "transfer",
        "turn",
        "warm",
        "whip",
        "whisk",
    }
)

_WORD_RE = re.compile(r"[A-Za-z]+", re.UNICODE)


def _score_license(record: VideoRecord) -> float:
    return 1.0 if record.license.is_redistributable else 0.0


def _score_duration(record: VideoRecord) -> float:
    d = record.duration_s
    if d is None or d <= 0:
        return 0.0
    target = 300.0
    if d <= target:
        return d / target
    return max(0.0, 1.0 - (d - target) / (target * 12))


def _score_resolution(record: VideoRecord) -> float:
    h = record.height
    if h is None or h <= 0:
        return 0.0
    if h >= 1080:
        return 1.0
    if h >= 720:
        return 0.8
    if h >= 480:
        return 0.5
    return 0.2


def _score_text_density(record: VideoRecord) -> float:
    chars = len(record.title) + len(record.description)
    chars += sum(len(s) for s in record.recipe_steps)
    if chars <= 0:
        return 0.0
    target = 800.0
    return min(1.0, chars / target)


def _imperative_verb_ratio(text: str) -> float:
    """Fraction of ASCII words that look like imperative cooking verbs.

    Crude, English-biased on purpose: it's a cheap signal, not a parser.
    Returns 0.0 for empty/non-ASCII-only text; we still reward other
    procedural-density components (count, length) in that case so
    non-English recipes are not wholly penalised.
    """
    if not text:
        return 0.0
    words = _WORD_RE.findall(text.lower())
    if not words:
        return 0.0
    hits = sum(1 for w in words if w in _IMPERATIVE_VERBS)
    return min(1.0, hits / max(1, len(words)) * 4.0)


def procedural_density(record: VideoRecord) -> float:
    """Continuous replacement for the old binary `has_steps` component."""
    steps = record.recipe_steps
    if not steps:
        return 0.0

    count = len(steps)
    count_component = min(1.0, count / 10.0)

    lengths = sorted(len(s) for s in steps if s)
    if not lengths:
        return 0.0
    mid = lengths[len(lengths) // 2]
    length_component = min(1.0, mid / 120.0)

    joined = " ".join(steps)
    verb_component = _imperative_verb_ratio(joined)

    return 0.4 * count_component + 0.35 * length_component + 0.25 * verb_component


_COMPONENTS = {
    "license_clean": _score_license,
    "duration": _score_duration,
    "resolution": _score_resolution,
    "text_density": _score_text_density,
    "procedural_density": procedural_density,
}


def score_components(record: VideoRecord) -> dict[str, float]:
    """Return per-component scores. Useful for debugging + diversity reports."""
    return {name: fn(record) for name, fn in _COMPONENTS.items()}


def score_record(record: VideoRecord) -> float:
    total_weight = sum(WEIGHTS.values())
    raw = sum(WEIGHTS[name] * fn(record) for name, fn in _COMPONENTS.items())
    return raw / total_weight if total_weight else 0.0


def score_records(records: Iterable[VideoRecord]) -> list[VideoRecord]:
    return [r.with_quality(score_record(r)) for r in records]


__all__ = [
    "WEIGHTS",
    "procedural_density",
    "score_components",
    "score_record",
    "score_records",
]
