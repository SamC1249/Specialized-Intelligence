# plan.md — Daily Log

One or two lines per agent per day. Newest entries on top. See
`docs/plan-YYYY-MM-DD.md` for the full daily plans.

- [Adversarial-Agent @ 2026-12-12T17:15:00Z] Shipped `docs/plan-2026-12-12.md` (H2/H3/H4 + 5 adversarial questions + Coding-Agent deliverable queue), 6 research artifacts under `docs/artifacts/` (V-JEPA 2/VM22M, Panda-70M pipeline, Common Pile v0.1 governance, WebVid/Panda-70M lawsuits, Common Crawl VideoObject extraction, 2026-12 yield estimates), five hard-invariant tests (`test_policy.py`, `test_no_bytes_fetch.py`, `test_compare_snapshot.py`) + committed snapshot `tests/snapshots/fixture-compare.json`, CLI fix so `--fixtures` actually loads fixtures, new CI `contract-tests` step + snapshot-diff guard, and `scripts/check_plan_log.py` pre-commit hook enforcing this line format.
- [Coding-Agent @ 2026-06-20T17:12:32Z] Bootstrapped repo: `AGENTS.md`, canonical `db_structured.md` schemas, four offline source adapters (Wikimedia Commons, Internet Archive, PeerTube, Common Crawl recipe JSON-LD), metadata-only quality scorer, comparison harness + CLI, fixture-driven e2e test, GitHub Actions CI matrix on 3.11/3.12, and pre-commit. First baseline `reports/baseline-2026-06-20.json` ranks sources by mean quality: wikimedia 0.62 > peertube 0.57 > common_crawl 0.53 > archive_org 0.36 — future PRs must beat this on the same fixtures.

<!-- new entries above this line -->
