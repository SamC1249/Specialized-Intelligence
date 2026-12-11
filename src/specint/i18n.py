"""Multilingual seed terms for the cooking / food-video domain.

The seed plan (`docs/plan-2026-06-20.md`) explicitly flagged
multilingual search as a follow-up. This module centralizes the seed
sets so every source adapter can expand into them in one line.

Design notes:
  - Terms are deliberately *short* and high-recall. Each source API
    will OR them together; precision is handled later by quality
    scoring.
  - BCP-47 language codes.
  - We intentionally keep the list small per language (≤8) so a single
    CLI invocation doesn't blow out upstream rate limits.
  - Adding a language: PR with the new list plus a one-line note on who
    verified the terms; tests here assert the invariants.
"""

from __future__ import annotations

from collections.abc import Iterable

COOKING_SEED_TERMS: dict[str, list[str]] = {
    "en": ["cooking", "recipe", "kitchen", "baking", "food preparation"],
    "es": ["cocina", "receta", "comida", "repostería", "preparación"],
    "fr": ["cuisine", "recette", "pâtisserie", "repas", "gastronomie"],
    "ja": ["料理", "レシピ", "調理", "お菓子作り", "家庭料理"],
    "zh": ["烹饪", "菜谱", "食谱", "烘焙", "家常菜"],
    "hi": ["खाना पकाना", "रेसिपी", "रसोई", "व्यंजन", "पकवान"],
}

SUPPORTED_LANGUAGES: tuple[str, ...] = tuple(sorted(COOKING_SEED_TERMS))


def expand_terms(languages: Iterable[str] | None = None) -> list[str]:
    """Return a de-duplicated, order-stable list of seed terms.

    If `languages` is None or empty, defaults to English only. Unknown
    languages are silently ignored (we log nothing — pure function).
    """
    langs = list(languages) if languages else ["en"]
    seen: set[str] = set()
    out: list[str] = []
    for lang in langs:
        for term in COOKING_SEED_TERMS.get(lang, []):
            if term not in seen:
                seen.add(term)
                out.append(term)
    return out


__all__ = ["COOKING_SEED_TERMS", "SUPPORTED_LANGUAGES", "expand_terms"]
