# plan.md — Daily Log

One or two lines per agent per day. Newest entries on top. See
`docs/plan-YYYY-MM-DD.md` for the full daily plans.

- [Coding-Agent @ 2026-06-20T17:12:32Z] Bootstrapped repo: `AGENTS.md`, canonical `db_structured.md` schemas, four offline source adapters (Wikimedia Commons, Internet Archive, PeerTube, Common Crawl recipe JSON-LD), metadata-only quality scorer, comparison harness + CLI, fixture-driven e2e test, GitHub Actions CI matrix on 3.11/3.12, and pre-commit. First baseline `reports/baseline-2026-06-20.json` ranks sources by mean quality: wikimedia 0.62 > peertube 0.57 > common_crawl 0.53 > archive_org 0.36 — future PRs must beat this on the same fixtures.

- [Coding-Agent @ 2026-12-12T17:20:00Z] Shipped cross-source dedup (URL-normalize + title-trigram Jaccard + duration guard) wired into the compare harness as a new `__dedup_total__` row, two new metadata-only quality components (`procedural_density` cooking-verb hit-rate, `language_signal` declared-tag + English stopword density), a second Commons retrieval strategy registered as `wikimedia_category` for same-source method comparability, a `python -m specint yield` CLI + `YieldReport` extrapolating license-clean hours per source with order-of-magnitude multipliers, a baseline-drift snapshot test, and `reports/baseline-2026-12-12.json` (+ `yield-2026-12-12.json`): new ordering is common_crawl 0.62 > wikimedia_category 0.58 > wikimedia 0.55 > peertube 0.53 > archive_org 0.38 and dedup collapses 11→10 records across the two Commons strategies.

<!-- new entries above this line -->
