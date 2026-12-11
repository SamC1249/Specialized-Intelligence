from datetime import UTC, datetime

from specint.quality import procedural_density, score_components, score_record, score_records
from specint.records import License, Provenance, VideoRecord


def _rec(**overrides) -> VideoRecord:
    base = dict(
        id="t:1",
        source="t",
        source_native_id="1",
        url="https://example.test/1",
        title="Some cooking video",
        description="",
        provenance=Provenance(extractor="t", fetched_at=datetime.now(UTC), query=""),
    )
    base.update(overrides)
    return VideoRecord(**base)


def test_score_minimum_record_is_low():
    r = _rec()
    assert 0.0 <= score_record(r) < 0.2


def test_score_uses_license_and_resolution():
    bare = _rec()
    rich = _rec(
        license=License.CC_BY,
        duration_s=300.0,
        height=1080,
        description="A 5-minute knife skills tutorial." * 10,
        recipe_steps=[
            "Preheat the oven to 400 degrees Fahrenheit for at least ten minutes.",
            "Chop two medium onions and saute them in olive oil until translucent.",
            "Add garlic, stir for thirty seconds, then deglaze the pan with white wine.",
            "Simmer the sauce for fifteen minutes, stirring occasionally to prevent sticking.",
        ],
    )
    assert score_record(rich) > score_record(bare)
    assert score_record(rich) > 0.7


def test_score_records_attaches_quality():
    r = _rec(license=License.CC0, duration_s=300.0, height=1080)
    [scored] = score_records([r])
    assert scored.quality_score is not None
    assert 0.0 <= scored.quality_score <= 1.0


def test_procedural_density_zero_without_steps():
    r = _rec()
    assert procedural_density(r) == 0.0


def test_procedural_density_monotonic_in_step_count():
    few = _rec(recipe_steps=["chop", "cook"])
    many = _rec(
        recipe_steps=[
            "chop onions",
            "saute onions",
            "add garlic",
            "stir",
            "add tomatoes",
            "simmer sauce",
            "taste and adjust seasoning",
            "serve immediately",
        ]
    )
    assert procedural_density(many) > procedural_density(few)


def test_procedural_density_rewards_verb_imperatives():
    terse = _rec(recipe_steps=["xx " * 30, "yy " * 30, "zz " * 30])
    verby = _rec(
        recipe_steps=[
            "Preheat the oven and prepare the baking sheet with parchment paper.",
            "Chop vegetables and toss them with olive oil, salt, and pepper.",
            "Roast for twenty-five minutes and stir once halfway through.",
        ]
    )
    assert procedural_density(verby) > procedural_density(terse)


def test_score_components_returns_all_component_values():
    r = _rec(license=License.CC0, duration_s=300.0, height=1080)
    comps = score_components(r)
    assert set(comps) == {
        "license_clean",
        "duration",
        "resolution",
        "text_density",
        "procedural_density",
    }
    assert all(0.0 <= v <= 1.0 for v in comps.values())
