"""Domain plugins. See `base.py` for the interface."""

from __future__ import annotations

from specint.domains.base import MAX_BONUS_CONTRIBUTION, Domain
from specint.domains.cooking import COOKING
from specint.domains.surgery import SURGERY

DOMAINS: dict[str, Domain] = {
    COOKING.slug: COOKING,
    SURGERY.slug: SURGERY,
}

DEFAULT_DOMAIN = COOKING.slug


def get_domain(slug: str | None) -> Domain:
    if slug is None:
        return DOMAINS[DEFAULT_DOMAIN]
    try:
        return DOMAINS[slug]
    except KeyError as exc:
        raise KeyError(f"unknown domain: {slug!r}; known: {sorted(DOMAINS)}") from exc


__all__ = ["DEFAULT_DOMAIN", "DOMAINS", "MAX_BONUS_CONTRIBUTION", "Domain", "get_domain"]
