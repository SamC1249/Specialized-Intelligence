# Web Data Commons schema.org VideoObject corpus

**Primary sources:**
- Bizer, Brinkmann, Primpeli, "The Web Data Commons Schema.org Data Set
  Series", WWW'23 Companion (`10.1145/3543873.3587331`).
- Primpeli, Bizer, "The Web Data Commons Schema.org Table Corpora",
  WebConf'24 (`10.1145/3589335.3651441`).
- Infrastructure: Any23 parser (`https://any23.apache.org/`).

## What WDC provides

- WDC parses structured data (JSON-LD, Microdata, RDFa, Microformats)
  out of **every HTML page in Common Crawl** using Any23.
- 2023 release: **97 billion RDF quads** total, of which ~**39 billion
  are in the schema.org class-specific subsets** (one subset per
  schema.org class: Recipe, Product, VideoObject, Event, ...).
- The extraction runs on 250 AWS spot instances with 8 × 3.2 GHz CPUs
  and 16 GB RAM for **4,602 machine-hours** per CC snapshot.
- Each quad = `<subject> <predicate> <object> <source_url>`. The
  fourth element gives us provenance "for free" — exactly what
  `AGENTS.md` Hard Constraint #2 demands.

## Why this is the right scale layer for `common_crawl.py`

Our current Common Crawl adapter only exposes `parse_recipe_html(html,
page_url, query)` — it has no `search()`. That is correct for a seed
PR but it leaves us two options for scale:

1. **Roll our own WAT iterator** (what `cc2dataset` does — see
   `docs/artifacts/cc2dataset-video-text.md`).
2. **Subscribe to WDC's quarterly schema.org VideoObject subset.**
   WDC releases are public downloads under CC0 (they are *metadata
   about* public web pages, not the pages themselves). We simply
   iterate the N-Quads file and emit `VideoRecord` rows for every
   `VideoObject` subject.

Option 2 is **strictly cheaper** for us (zero AWS spend, pre-indexed
by class), at the cost of staleness (quarterly cadence vs. monthly CC).

## What a WDC VideoObject row looks like

```n-quads
<_:b123> <http://schema.org/VideoObject/name> "Garlic Butter Pasta" <https://example.com/recipes/garlic-pasta> .
<_:b123> <http://schema.org/VideoObject/contentUrl> "https://cdn.example.com/g.mp4" <https://example.com/recipes/garlic-pasta> .
<_:b123> <http://schema.org/VideoObject/duration> "PT3M30S" <https://example.com/recipes/garlic-pasta> .
<_:b123> <http://schema.org/VideoObject/uploadDate> "2023-10-11" <https://example.com/recipes/garlic-pasta> .
```

Key observations:

- `contentUrl` is frequently a CDN URL that will 403 under any
  browser-identifying user-agent. Our `VideoRecord.media_url` policy
  (set to `None` unless license is proven permissive) correctly
  neutralizes this.
- The *page* URL (the 4th element of every quad) is the stable
  identity of the record. That is what we already set as
  `VideoRecord.url` in `common_crawl.py`.
- `license` is a VideoObject field in schema.org but is set on <1 %
  of pages. We must infer license from the *page* (meta tag, JSON-LD
  license on the Recipe, or `<link rel="license">`) — see
  `docs/artifacts/commoncrawl-creativecommons-c5.md`.

## Implementation leverage

- **Plan item 2 (Unified license classifier):** the "license location
  tier" idea is implementable because WDC's output already
  disambiguates page-level vs. embedded-license. Our classifier
  should accept a `source_location` enum
  `{meta_tag, json_ld, link_tag, a_tag}` and reject `a_tag` by default.
- **Future `common_crawl.py` scale path:** add `WDCSchemaOrgSource`
  (new slug: `wdc_videoobject`) that accepts a local `.gz` of WDC
  quads and emits `VideoRecord` rows. Keep the existing
  `CommonCrawlRecipeSource.parse` for single-page unit tests (that
  path is still useful for low-scale discovery of specific recipe
  domains that don't make it into WDC's top hosts).
- **Provenance invariant:** every record from WDC must set
  `Provenance.extractor = "specint.sources.wdc_videoobject"` and
  include the WDC snapshot ID (e.g. `"schema-org-2023-12"`) in the
  `query` field. The invariant test in `tests/test_invariants.py`
  can be extended to require snapshot IDs for WDC-sourced records.
