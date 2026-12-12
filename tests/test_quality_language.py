from datetime import UTC, datetime

from specint.quality.language import english_signal, known_language_signal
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


def test_english_signal_zero_for_empty():
    assert english_signal("") == 0.0
    assert english_signal("   ") == 0.0


def test_english_signal_zero_for_non_latin():
    assert english_signal("日本語のクッキング動画") == 0.0


def test_english_signal_high_for_english():
    s = english_signal("How to cook the perfect pasta with a simple sauce in the pan")
    assert s >= 0.7


def test_english_signal_midrange_for_latin_but_not_english():
    s = english_signal("Receta de tortilla espanola tradicional casera paso")
    assert 0.3 <= s <= 0.6


def test_known_language_signal_prefers_declared_tag():
    assert known_language_signal(_rec(language="en", title="x")) == 1.0
    assert known_language_signal(_rec(language="de", title="x")) == 0.6


def test_known_language_signal_falls_back_to_text():
    r = _rec(title="How to make an omelette and the fluffiest scrambled eggs")
    assert known_language_signal(r) >= 0.7
