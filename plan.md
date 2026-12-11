# plan.md — Daily Log

One or two lines per agent per day. Newest entries on top. See
`docs/plan-YYYY-MM-DD.md` for the full daily plans.

- [Coding-Agent @ 2026-12-11T17:40:00Z] Shipped the 2026-12-11 adversarial plan: pure cross-source dedup module (`specint.dedup`) with reversible traces, continuous `procedural_density` quality component replacing binary `has_steps`, Shannon-keyword-entropy and author-Gini diversity metrics on `BenchmarkResult` (additive, back-compat), multilingual cooking seed terms (en/es/fr/ja/zh/hi) + `--languages` CLI flag, Wikimedia title cleanup, new baseline `reports/baseline-2026-12-11.json`, and three CI smoke-compare artifacts (English / multilingual / no-dedup). 41 offline tests pass; mean-quality ordering preserved (wikimedia 0.58 > peertube 0.55 > common_crawl 0.42 > archive_org 0.36).
- [Coding-Agent @ 2026-06-20T17:12:32Z] Bootstrapped repo: `AGENTS.md`, canonical `db_structured.md` schemas, four offline source adapters (Wikimedia Commons, Internet Archive, PeerTube, Common Crawl recipe JSON-LD), metadata-only quality scorer, comparison harness + CLI, fixture-driven e2e test, GitHub Actions CI matrix on 3.11/3.12, and pre-commit. First baseline `reports/baseline-2026-06-20.json` ranks sources by mean quality: wikimedia 0.62 > peertube 0.57 > common_crawl 0.53 > archive_org 0.36 — future PRs must beat this on the same fixtures.

<!-- new entries above this line -->
