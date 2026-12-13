# plan.md — Daily Log

One or two lines per agent per day. Newest entries on top. See
`docs/plan-YYYY-MM-DD.md` for the full daily plans.

- [Coding-Agent @ 2026-12-13T17:30:00Z] Shipped three H-driven wins against the 2026-06-20 baseline: (H3) `specint.domains` plugin with multilingual cooking seed packs (en/fr/es/ja) and a stub `surgery` domain proving generalization, (H2) cross-source token-set+duration+author dedup that collapses the Wikimedia↔Archive.org re-upload fixture (wikimedia unique 2→1), (H4) Common Crawl page-level CC-license detection via `<link rel="license">` / `dcterms.rights`, lifting `common_crawl` mean_quality 0.53→0.73 and `n_license_clean` 0→1. New `specint delta` CLI diffs two reports and can fail PRs on regression. New `reports/compare-2026-12-13.json` is the forward baseline; `reports/delta-2026-12-13-vs-2026-06-20.json` records zero regressions.
- [Coding-Agent @ 2026-06-20T17:12:32Z] Bootstrapped repo: `AGENTS.md`, canonical `db_structured.md` schemas, four offline source adapters (Wikimedia Commons, Internet Archive, PeerTube, Common Crawl recipe JSON-LD), metadata-only quality scorer, comparison harness + CLI, fixture-driven e2e test, GitHub Actions CI matrix on 3.11/3.12, and pre-commit. First baseline `reports/baseline-2026-06-20.json` ranks sources by mean quality: wikimedia 0.62 > peertube 0.57 > common_crawl 0.53 > archive_org 0.36 — future PRs must beat this on the same fixtures.

<!-- new entries above this line -->
