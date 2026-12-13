"""Surgical / procedural-medicine domain — proof of generalization.

No surgery-specific scraper exists yet. This domain is intentionally
minimal: it demonstrates that adding a new "difficult video" target
costs only a seed-terms dict, not changes to the source adapters or the
comparison harness. A future adversarial plan can expand it or replace
it.
"""

from __future__ import annotations

from specint.domains.base import Domain
from specint.records import VideoRecord

_KEYWORDS = {"suture", "incision", "laparoscopy", "anastomosis", "scalpel"}


def _procedure_mentions(record: VideoRecord) -> float:
    haystack = " ".join([record.title, record.description]).lower()
    if not haystack.strip():
        return 0.0
    hits = sum(1 for k in _KEYWORDS if k in haystack)
    return min(1.0, hits / 3.0)


SURGERY = Domain(
    slug="surgery",
    description="Surgical procedure footage from open medical-education archives.",
    seed_terms={
        "en": [
            "surgical technique",
            "laparoscopic",
            "open educational surgery",
            "procedure training",
        ],
    },
    bonus_fn=_procedure_mentions,
)
