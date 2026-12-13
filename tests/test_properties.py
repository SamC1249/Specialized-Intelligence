"""Property-based tests for the pure core — records + quality scorer.

These tests enforce invariants that make cross-source comparison honest:

  * `score_record` output is deterministic and in [0, 1].
  * License-tier dominates: a non-redistributable record never
    out-scores an otherwise-identical redistributable one.
  * `BenchmarkResult` field types round-trip through JSON without loss.
  * License coercion from Wikimedia-style short names is a total
    function (never raises, always returns a `License` member).

Hypothesis tests are capped to small examples so they run in <1 s and
stay offline (no fixture I/O, no HTTP).
"""

from __future__ import annotations

from datetime import UTC, datetime

from hypothesis import given, settings
from hypothesis import strategies as st

from specint.quality import score_record
from specint.records import (
    BenchmarkResult,
    License,
    Provenance,
    VideoRecord,
)
from specint.sources.wikimedia import _coerce_license

HYPOTHESIS_SETTINGS = settings(max_examples=50, deadline=None)

_PROV = Provenance(extractor="t", fetched_at=datetime.now(UTC), query="q")


def _record(
    *,
    license_: License,
    duration_s: float | None,
    height: int | None,
    title: str,
    description: str,
    recipe_steps: tuple[str, ...],
) -> VideoRecord:
    return VideoRecord(
        id="t:1",
        source="t",
        source_native_id="1",
        url="https://example.test/1",
        title=title,
        description=description,
        duration_s=duration_s,
        height=height,
        license=license_,
        recipe_steps=list(recipe_steps),
        provenance=_PROV,
    )


_license_strategy = st.sampled_from(list(License))
_duration_strategy = st.one_of(
    st.none(), st.floats(min_value=0.0, max_value=7200.0, allow_nan=False, allow_infinity=False)
)
_height_strategy = st.one_of(st.none(), st.integers(min_value=0, max_value=8192))
_title_strategy = st.text(min_size=0, max_size=120)
_desc_strategy = st.text(min_size=0, max_size=400)
_steps_strategy = st.lists(st.text(min_size=0, max_size=40), min_size=0, max_size=10).map(tuple)


@HYPOTHESIS_SETTINGS
@given(
    license_=_license_strategy,
    duration_s=_duration_strategy,
    height=_height_strategy,
    title=_title_strategy,
    description=_desc_strategy,
    recipe_steps=_steps_strategy,
)
def test_score_in_unit_interval(license_, duration_s, height, title, description, recipe_steps):
    rec = _record(
        license_=license_,
        duration_s=duration_s,
        height=height,
        title=title,
        description=description,
        recipe_steps=recipe_steps,
    )
    s = score_record(rec)
    assert 0.0 <= s <= 1.0


@HYPOTHESIS_SETTINGS
@given(
    duration_s=_duration_strategy,
    height=_height_strategy,
    title=_title_strategy,
    description=_desc_strategy,
    recipe_steps=_steps_strategy,
)
def test_score_is_deterministic(duration_s, height, title, description, recipe_steps):
    rec = _record(
        license_=License.CC_BY,
        duration_s=duration_s,
        height=height,
        title=title,
        description=description,
        recipe_steps=recipe_steps,
    )
    assert score_record(rec) == score_record(rec)


@HYPOTHESIS_SETTINGS
@given(
    duration_s=_duration_strategy,
    height=_height_strategy,
    title=_title_strategy,
    description=_desc_strategy,
    recipe_steps=_steps_strategy,
    bad_license=st.sampled_from([License.UNKNOWN, License.RESTRICTED]),
    good_license=st.sampled_from(
        [
            License.CC0,
            License.CC_BY,
            License.CC_BY_SA,
            License.PUBLIC_DOMAIN,
            License.OTHER_FREE,
        ]
    ),
)
def test_redistributable_license_never_scores_below_restricted(
    duration_s,
    height,
    title,
    description,
    recipe_steps,
    bad_license,
    good_license,
):
    bad = _record(
        license_=bad_license,
        duration_s=duration_s,
        height=height,
        title=title,
        description=description,
        recipe_steps=recipe_steps,
    )
    good = _record(
        license_=good_license,
        duration_s=duration_s,
        height=height,
        title=title,
        description=description,
        recipe_steps=recipe_steps,
    )
    assert score_record(good) >= score_record(bad)


_LICENSE_SHORTNAME_STRATEGY = st.one_of(
    st.sampled_from(
        [
            "CC0",
            "CC0 1.0",
            "CC-BY",
            "CC-BY 4.0",
            "CC BY-SA",
            "CC-BY-SA 3.0",
            "CC-BY-NC",
            "CC BY-NC-ND",
            "Public Domain",
            "PD",
            "GFDL",
            "",
            "   ",
            "attribution",
        ]
    ),
    st.text(min_size=0, max_size=32),
    st.none(),
)


@HYPOTHESIS_SETTINGS
@given(_LICENSE_SHORTNAME_STRATEGY)
def test_license_coercion_total_function(short_name):
    result = _coerce_license(short_name)
    assert isinstance(result, License)
    if short_name and isinstance(short_name, str):
        upper = short_name.upper().replace(" ", "")
        if "BY-NC" in upper or "BYNC" in upper or "BY-ND" in upper or "BYND" in upper:
            assert result is License.RESTRICTED


@HYPOTHESIS_SETTINGS
@given(
    n_records=st.integers(min_value=0, max_value=200),
    n_license_clean=st.integers(min_value=0, max_value=200),
    total_duration_s=st.floats(
        min_value=0.0, max_value=1_000_000.0, allow_nan=False, allow_infinity=False
    ),
    mean_quality=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    unique_authors=st.integers(min_value=0, max_value=200),
)
def test_benchmark_result_json_roundtrip(
    n_records, n_license_clean, total_duration_s, mean_quality, unique_authors
):
    row = BenchmarkResult(
        source="t",
        query_terms=["cooking"],
        n_records=n_records,
        n_license_clean=min(n_license_clean, n_records),
        total_duration_s=total_duration_s,
        mean_quality=mean_quality,
        p50_quality=mean_quality,
        p90_quality=mean_quality,
        unique_authors=unique_authors,
    )
    dumped = row.model_dump(mode="json")
    rebuilt = BenchmarkResult.model_validate(dumped)
    assert rebuilt == row
