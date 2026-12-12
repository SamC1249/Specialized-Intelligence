"""Wikimedia Commons category-member retrieval.

Same underlying API as `wikimedia.py`, but uses
`generator=categorymembers` against a seed category (e.g.
`Category:Videos_of_cooking`) instead of free-text search.

Why register it as a *separate* source: it answers an adversarial
question the search-based adapter does not — "does human-curated
categorisation beat lexical search on yield-by-quality?". The comparison
harness ranks both on the same fixtures, and the cross-source
deduplicator collapses the inevitable overlap.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Any

from specint.records import SourceQuery, VideoRecord
from specint.sources.base import BaseSource
from specint.sources.wikimedia import API_URL, WikimediaCommonsSource

DEFAULT_CATEGORIES: tuple[str, ...] = (
    "Category:Videos_of_cooking",
    "Category:Cooking_videos",
    "Category:Videos_of_food_preparation",
)


class WikimediaCategorySource(BaseSource):
    slug = "wikimedia_category"

    def __init__(self, categories: tuple[str, ...] = DEFAULT_CATEGORIES, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.categories = categories
        self._delegate = WikimediaCommonsSource(client=self._client)

    def parse(self, raw: Any, query: SourceQuery) -> list[VideoRecord]:
        records = self._delegate.parse(raw, query)
        return [
            r.model_copy(
                update={
                    "source": "wikimedia_category",
                    "id": f"wikimedia_category:{r.source_native_id}",
                }
            )
            for r in records
        ]

    def search(self, query: SourceQuery) -> Iterable[VideoRecord]:
        out: list[VideoRecord] = []
        for category in self.categories:
            params = {
                "action": "query",
                "format": "json",
                "generator": "categorymembers",
                "gcmtitle": category,
                "gcmtype": "file",
                "gcmlimit": str(min(query.max_results, 50)),
                "prop": "imageinfo",
                "iiprop": "url|size|mime|extmetadata",
            }
            try:
                resp = self.client().get(API_URL, params=params)
                resp.raise_for_status()
                payload = resp.json()
            except Exception:
                continue
            out.extend(self.parse(payload, query))
        return out
