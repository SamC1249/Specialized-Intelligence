"""Cooking / food-prep domain — the current narrow target.

Seed terms are hand-picked for yield on the four live sources we
already support. They are *intentionally* generic verbs and nouns, not
dish names: dish-name queries bias toward Western cuisine. Non-English
packs are curated (not machine-translated) to pick terms real speakers
use on upload pages.
"""

from __future__ import annotations

from specint.domains.base import Domain
from specint.records import VideoRecord

_PROCEDURAL_VERBS = {
    "chop",
    "dice",
    "mince",
    "saute",
    "sauté",
    "simmer",
    "boil",
    "fry",
    "roast",
    "bake",
    "whisk",
    "fold",
    "knead",
    "proof",
    "temper",
    "deglaze",
    "reduce",
    "braise",
    "sear",
    "poach",
}


def _procedural_density(record: VideoRecord) -> float:
    haystack = " ".join([record.title, record.description, *record.recipe_steps]).lower()
    if not haystack.strip():
        return 0.0
    hits = sum(1 for v in _PROCEDURAL_VERBS if v in haystack)
    return min(1.0, hits / 6.0)


COOKING = Domain(
    slug="cooking",
    description="Food preparation and cooking tutorials for world-model training.",
    seed_terms={
        "en": ["cooking", "recipe", "how to cook", "kitchen", "chef"],
        "fr": ["cuisine", "recette", "cuisiner", "chef cuisinier"],
        "es": ["cocina", "receta", "cocinar", "chef"],
        "ja": ["料理", "レシピ", "作り方"],
    },
    bonus_fn=_procedural_density,
)
