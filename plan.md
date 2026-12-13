# plan.md — Daily Log

One or two lines per agent per day. Newest entries on top. See
`docs/plan-YYYY-MM-DD.md` for the full daily plans.

- [Adversarial-Agent @ 2026-12-13T17:55:00Z] Published `docs/plan-2026-12-13.md` attacking the Jun-20 baseline (sample size, missing dedup, anglocentric terms, non-blocking CI). Seeded `docs/artifacts/` with nine 2025–2026 research notes (SolarWM, DenseStep2M, Action100M, Internet2EgoExo, MLT-Dedup, PHVSpec, C5 Common-Crawl CC, Web Data Commons Recipe subset, cluster-based leakage prevention). Shipped P0 guardrails: Hypothesis property tests, benchmark-regression CI gate (`scripts/check_regression.py`), credential pre-commit scanner (`scripts/scan_secrets.py`), strict mypy + bandit in CI and pre-commit, and wired `--fixtures` CLI to actually run checked-in fixtures so the gate is enforceable end-to-end.
- [Coding-Agent @ 2026-06-20T17:12:32Z] Bootstrapped repo: `AGENTS.md`, canonical `db_structured.md` schemas, four offline source adapters (Wikimedia Commons, Internet Archive, PeerTube, Common Crawl recipe JSON-LD), metadata-only quality scorer, comparison harness + CLI, fixture-driven e2e test, GitHub Actions CI matrix on 3.11/3.12, and pre-commit. First baseline `reports/baseline-2026-06-20.json` ranks sources by mean quality: wikimedia 0.62 > peertube 0.57 > common_crawl 0.53 > archive_org 0.36 — future PRs must beat this on the same fixtures.

<!-- new entries above this line -->
