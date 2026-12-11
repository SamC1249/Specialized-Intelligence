# CommonCrawl-CreativeCommons (C5) — license-location confidence tiers

**Primary source:** `BramVanroy/CommonCrawl-CreativeCommons`
(https://github.com/BramVanroy/CommonCrawl-CreativeCommons), aka C5.

## The idea in one paragraph

Previous CC-license-filtering corpora (`common-pile/dolma-cccc`,
C4Corpus) use regular expressions to match license URLs anywhere in
HTML. C5 instead parses the full HTML DOM and tracks **where in the
document each candidate license URL lives**. A license URL in a
`<meta>` tag in `<head>` is vastly more trustworthy than one in an
`<a>` tag mid-body, because the latter is often a comparative
discussion of CC licenses, a footer "resources" link, or a license
for a *picture on the page*, not the page itself.

## The tiering

Per C5's output schema, every CC-license detection carries:

- `license_abbr`: one of
  `{"cc-unknown", "by", "by-sa", "by-nd", "by-nc", "by-nc-sa",
  "by-nc-nd", "zero", "certification", "mark"}`.
- `license_version`: `"3.0"`, `"4.0"`, ...
- `license_location`: **`meta_tag | json-ld | link_tag | a_tag`**.
- `license_in_head`: boolean.
- `license_in_footer`: boolean.
- `potential_licenses`: full list in case of disagreement.

The **tier order** `meta_tag > json-ld > link_tag > a_tag` is C5's
empirical ranking; this translates directly to a confidence score.

## Why this matters right now

Our `sources/common_crawl.py` currently sets `license=UNKNOWN` for
every record because `parse_recipe_html` only looks at the JSON-LD
`VideoObject` block — which almost never carries a `license` field.
The license sits at the *page* level, and the page encodes it via a
mix of:

- `<meta name="license" content="...">` (rare but authoritative).
- JSON-LD `license` property on the page's `WebPage` or `Recipe`
  entity (common on CC-licensed cookbook pages like Wikibooks).
- `<link rel="license" href="https://creativecommons.org/..."/>`.
- `<a href="https://creativecommons.org/licenses/by-sa/...">` body
  link (often untrustworthy — could be a sidebar widget).

If we route all four through a unified classifier with a confidence
tier, our `n_license_clean` on Common Crawl should go from **0** to a
non-trivial number on the existing fixture — a measurable baseline
improvement.

## Implementation leverage

- **Plan item 2 (Unified license classifier):**
  `src/specint/licenses.py` should expose
  `classify_page(html: str, base_url: str) -> PageLicense`
  with `PageLicense = (License, confidence: float, location:
  Literal[meta_tag, json_ld, link_tag, a_tag])`.
- **Confidence floor for redistribution:** only treat a record as
  `is_redistributable=True` if the page-license location is in
  `{meta_tag, json_ld, link_tag}` AND the URL version is 2.0+. This
  excludes the most error-prone `a_tag` signal by default.
- **False-positive budget:** C5 explicitly warns "false positives
  may still occur". Our dedup + attribution tests should include a
  known-false-positive fixture (e.g. a page whose only CC link is in
  a "credits" footer for a third-party photo) and assert we reject
  it under the tier policy.
- **db_structured.md update:** add
  `license_confidence: float` and `license_source: str` fields to
  `VideoRecord`. Default to `0.0` / `"none"` for the four existing
  adapters until they migrate.
- **CI hook:** `tests/test_license_classifier.py` with a parametrized
  table covering each tier and each license variant.
