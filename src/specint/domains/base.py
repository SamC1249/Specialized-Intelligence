"""Domain plugin interface.

The project's mission is "difficult video" generally; cooking is the
current narrow target. A `Domain` captures three things a new target
needs to be first-class:

  1. Seed search terms, per BCP-47 language. Adapters consume these via
     `SourceQuery.terms`, so a new domain works with every registered
     source without edits to the adapter code.
  2. An optional `bonus_score(record)` that returns a float in [0, 1]
     expressing *domain-specific* usefulness (e.g. "mentions cutting
     technique"). The comparison harness multiplies it by a capped
     weight before adding it to the metadata-only quality score, so a
     domain cannot unilaterally inflate a record's final score beyond
     `MAX_BONUS_CONTRIBUTION`.
  3. A `description` string for the CLI's `domains` listing.

Adding a new domain:
  1. Create a module in this package.
  2. Instantiate `Domain(...)`.
  3. Register it in `DOMAINS` in `__init__.py`.
  4. Add at least one language's worth of seed terms.
  5. Add a regression test in `tests/test_domains.py`.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from specint.records import VideoRecord

MAX_BONUS_CONTRIBUTION: float = 0.1


BonusFn = Callable[[VideoRecord], float]


def _zero_bonus(_: VideoRecord) -> float:
    return 0.0


@dataclass(frozen=True)
class Domain:
    slug: str
    description: str
    seed_terms: dict[str, list[str]] = field(default_factory=dict)
    bonus_fn: BonusFn = _zero_bonus

    def terms_for(self, language: str | None) -> list[str]:
        if language and language in self.seed_terms:
            return list(self.seed_terms[language])
        return list(self.seed_terms.get("en", []))

    def languages(self) -> list[str]:
        return sorted(self.seed_terms.keys())

    def bonus(self, record: VideoRecord) -> float:
        raw = float(self.bonus_fn(record))
        clamped = max(0.0, min(1.0, raw))
        return clamped * MAX_BONUS_CONTRIBUTION
