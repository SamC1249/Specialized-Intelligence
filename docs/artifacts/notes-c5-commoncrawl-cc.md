# C5 — Common Crawl Creative-Commons Corpus

- Source: https://github.com/bramvanroy/commoncrawl-creativecommons
- Authors / org: Bram Vanroy.
- Year: 2024–2026 (ongoing)
- Why we care:
  - Builds a license-annotated subset of Common Crawl by parsing each
    page into a tree and tracking **where** the license was found
    (`meta_tag` > `json-ld` > `link_tag` > `a_tag`; `head`/`footer`
    tiebreakers). This is the right way to attach confidence to a
    license tag and avoid the classic false positives from "footer
    links to CC-BY" pages that only use CC-BY for a single image.
  - Columns include `license_abbr`, `license_version`,
    `license_location`, `license_in_head`, `license_in_footer`,
    `potential_licenses`, `license_disagreement` — a vocabulary we
    should adopt directly in our `License` / `Provenance` types.
  - Avoids regex-only approaches (Dolma-CCCC, C4Corpus) that cannot
    report location/confidence.
- How we could implement:
  - Upgrade `sources/common_crawl.py` to inspect the DOM tree, not
    just one `<script type="application/ld+json">` block: record a
    `license_location` and `license_in_head` in `Provenance`.
  - Add `license_disagreement: bool` to `VideoRecord` so the
    comparison harness can filter on it.
  - Default our pipeline to **reject** `cc-unknown` license_abbr and
    `a_tag`-only licenses unless the source domain is on a
    whitelist.
- What it does *not* give us:
  - C5 is text-first; `VideoObject` extraction is a bolt-on. We still
    need our own `schema.org/VideoObject` filter.
  - Volume depends on crawl choice; the shape is right, the numbers
    need re-measuring.
- Follow-ups:
  - Add `license_in_head` + `license_location` to the P2 regression
    gate so a PR that lowers location precedence (e.g. starts
    trusting `a_tag`) fails loudly.
