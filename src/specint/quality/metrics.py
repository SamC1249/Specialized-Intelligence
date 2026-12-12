"""Metadata-only quality scoring.

Each scoring component returns a value in [0, 1]; the final score is a
weighted sum, also in [0, 1]. Scoring is deliberately *metadata-only* so
we can rank a backlog of millions of candidates before deciding which to
actually download.

Components:
  - license_clean     : 1 if license is redistributable, else 0.
  - duration          : peaks at 5 minutes (procedural sweet spot for a
                        single recipe), penalizes very short and very long.
  - resolution        : >=720p ramps from 0 to 1.
  - text_density      : combined length of title + description + recipe_steps.
  - has_steps         : 1 if recipe_steps non-empty (procedural supervision).
  - procedural_density: count of imperative "cooking verbs" in title/
                        description/recipe_steps, normalised. Dense step-
                        text is the single strongest metadata predictor of
                        world-model utility we have without frames.
  - language_signal   : BCP-47 language tag OR English function-word
                        density in title+description. See
                        `specint.quality.language`.

Adding a component:
  1. Implement a new `_score_*` function returning a float in [0, 1].
  2. Add it to `WEIGHTS` with a documented rationale.
  3. Update tests in `tests/test_quality.py` with the new lower/upper
     bounds.
"""

from __future__ import annotations

from collections.abc import Iterable

from specint.quality.language import known_language_signal
from specint.records import VideoRecord

WEIGHTS: dict[str, float] = {
    "license_clean": 0.30,
    "duration": 0.10,
    "resolution": 0.15,
    "text_density": 0.10,
    "has_steps": 0.10,
    "procedural_density": 0.15,
    "language_signal": 0.10,
}

COOKING_VERBS: frozenset[str] = frozenset(
    {
        "add",
        "bake",
        "beat",
        "blend",
        "boil",
        "broil",
        "brown",
        "chop",
        "combine",
        "cook",
        "cool",
        "cover",
        "cut",
        "deglaze",
        "dice",
        "drain",
        "drizzle",
        "flip",
        "fold",
        "fry",
        "garnish",
        "grate",
        "grill",
        "heat",
        "knead",
        "melt",
        "mince",
        "mix",
        "pour",
        "press",
        "preheat",
        "reduce",
        "remove",
        "rinse",
        "roast",
        "saute",
        "season",
        "sear",
        "serve",
        "simmer",
        "slice",
        "sprinkle",
        "stir",
        "strain",
        "taste",
        "toast",
        "toss",
        "transfer",
        "whisk",
        "zest",
    }
)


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


def _score_has_steps(record: VideoRecord) -> float:
    return 1.0 if record.recipe_steps else 0.0


def _score_procedural_density(record: VideoRecord) -> float:
    tokens: list[str] = []
    for field in (record.title, record.description, *record.recipe_steps):
        if not field:
            continue
        tokens.extend(w.strip(".,;:!?()[]\"'").lower() for w in field.split())
    if not tokens:
        return 0.0
    hits = sum(1 for t in tokens if t in COOKING_VERBS)
    density = hits / max(len(tokens), 1)
    return min(1.0, density * 20)


def _score_language_signal(record: VideoRecord) -> float:
    return known_language_signal(record)


_COMPONENTS = {
    "license_clean": _score_license,
    "duration": _score_duration,
    "resolution": _score_resolution,
    "text_density": _score_text_density,
    "has_steps": _score_has_steps,
    "procedural_density": _score_procedural_density,
    "language_signal": _score_language_signal,
}


def score_record(record: VideoRecord) -> float:
    total_weight = sum(WEIGHTS.values())
    raw = sum(WEIGHTS[name] * fn(record) for name, fn in _COMPONENTS.items())
    return raw / total_weight if total_weight else 0.0


def score_records(records: Iterable[VideoRecord]) -> list[VideoRecord]:
    return [r.with_quality(score_record(r)) for r in records]


def score_breakdown(record: VideoRecord) -> dict[str, float]:
    """Return the raw [0,1] value of every component — handy for debugging."""
    return {name: fn(record) for name, fn in _COMPONENTS.items()}
