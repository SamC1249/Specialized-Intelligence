from datetime import UTC, datetime

import pytest
from specint.domains import DOMAINS, MAX_BONUS_CONTRIBUTION, get_domain
from specint.records import Provenance, VideoRecord


def _rec(**overrides) -> VideoRecord:
    base = dict(
        id="t:1",
        source="t",
        source_native_id="1",
        url="https://example.test/1",
        title="",
        description="",
        provenance=Provenance(extractor="t", fetched_at=datetime.now(UTC), query=""),
    )
    base.update(overrides)
    return VideoRecord(**base)


def test_cooking_domain_has_multilingual_terms():
    cooking = get_domain("cooking")
    assert cooking.terms_for("en")
    assert cooking.terms_for("fr") != cooking.terms_for("en")
    assert cooking.terms_for("ja")
    assert "料理" in cooking.terms_for("ja")


def test_unknown_language_falls_back_to_en():
    cooking = get_domain("cooking")
    assert cooking.terms_for("klingon") == cooking.terms_for("en")


def test_bonus_is_capped_at_max_contribution():
    cooking = get_domain("cooking")
    rich = _rec(
        title="Sauté and simmer: chop, dice, mince, fold, whisk",
        description="A deglaze and reduce tutorial",
        recipe_steps=["chop onion", "sauté garlic", "simmer 20 minutes"],
    )
    bonus = cooking.bonus(rich)
    assert 0.0 < bonus <= MAX_BONUS_CONTRIBUTION


def test_bonus_is_zero_on_empty_record():
    for domain in DOMAINS.values():
        assert domain.bonus(_rec()) == pytest.approx(0.0)


def test_surgery_domain_registered_as_proof_of_generalization():
    surgery = get_domain("surgery")
    assert surgery.slug == "surgery"
    assert surgery.terms_for("en")


def test_get_domain_unknown_raises():
    with pytest.raises(KeyError):
        get_domain("not-a-domain")
