"""Multilingual seed-term unit tests."""

from __future__ import annotations

from specint.i18n import COOKING_SEED_TERMS, SUPPORTED_LANGUAGES, expand_terms


def test_cooking_seed_terms_cover_target_languages():
    for lang in ("en", "es", "fr", "ja", "zh", "hi"):
        assert lang in COOKING_SEED_TERMS
        assert len(COOKING_SEED_TERMS[lang]) >= 3
        assert all(isinstance(t, str) and t for t in COOKING_SEED_TERMS[lang])


def test_supported_languages_matches_dict():
    assert set(SUPPORTED_LANGUAGES) == set(COOKING_SEED_TERMS)
    assert list(SUPPORTED_LANGUAGES) == sorted(SUPPORTED_LANGUAGES)


def test_expand_terms_defaults_to_english():
    terms = expand_terms(None)
    assert terms == COOKING_SEED_TERMS["en"]


def test_expand_terms_combines_and_dedupes():
    a = expand_terms(["en", "en"])
    assert a == COOKING_SEED_TERMS["en"]
    b = expand_terms(["en", "es"])
    assert set(COOKING_SEED_TERMS["en"]).issubset(b)
    assert set(COOKING_SEED_TERMS["es"]).issubset(b)
    assert len(b) == len(set(b))


def test_expand_terms_ignores_unknown_languages():
    terms = expand_terms(["en", "klingon"])
    assert terms == COOKING_SEED_TERMS["en"]


def test_expand_terms_order_stable():
    terms1 = expand_terms(["en", "fr"])
    terms2 = expand_terms(["en", "fr"])
    assert terms1 == terms2
