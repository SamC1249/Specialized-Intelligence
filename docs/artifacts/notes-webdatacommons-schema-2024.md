# Web Data Commons — October 2024 Schema.org Recipe Subset

- Source: https://webdatacommons.org/structureddata/2024-12/stats/schema_org_subsets.html
- Authors / org: Web Data Commons (U Mannheim).
- Year: 2024-10 extraction, 2024-12 release.
- Why we care:
  - Pre-extracted class-specific subsets from Common Crawl in
    N-Quads. The `Recipe` subset alone is 258,349,284 quads /
    2,746,545 unique URLs / 37,304 hosts / 3.84 GB (21 files). We
    can filter triples where the subject is `schema:VideoObject`
    attached to a `schema:Recipe`, giving a canonical "recipe
    page that also embeds a VideoObject" set.
  - N-Quads carries the source URL in the 4th position — provenance
    is already attached, which satisfies `AGENTS.md` without extra
    scraping.
  - Quads are available per pay-level-domain, so we can
    de-concentrate harvests away from a single host (e.g. yummly.com)
    and keep diversity high.
- How we could implement:
  - P1 deliverable: `sources/webdatacommons_recipe.py` streams one
    chunk of the Recipe subset and emits `VideoRecord`s only when
    (a) the page contains a `schema:VideoObject`, and (b) a
    `schema:license` URL is attached to either the recipe or the
    video and matches our permissive-license table.
  - Fixture: a trimmed ~1 kB N-Quads snippet in
    `tests/fixtures/webdatacommons/recipe_sample.nq`.
- What it does *not* give us:
  - Snapshot is only re-published every few months; the dataset is
    not live. For "internet-scale" claims we must note recency.
  - Not deduplicated across formats (microdata vs JSON-LD) — same
    recipe can appear twice.
- Follow-ups:
  - Once P1 lands, write a one-off `scripts/wdc_recipe_count.py` that
    reports: distinct hosts, distinct videos, license-tag coverage
    percentage, and feed that into the regression baseline.
