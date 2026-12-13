# PHVSpec — Perceptual Video Hash Benchmark (Tech Coalition)

- Source: https://technologycoalition.org/wp-content/uploads/Tech-Coalition-Video-Hash-Benchmark-Paper.pdf
- Authors / org: Tech Coalition.
- Year: 2025
- Why we care:
  - Independent benchmark of perceptual video-hash families (TMK+PDQF,
    vPDQ, SSVH) against VCDB (528 core videos, 8,708 partial-copy
    pairs, 100 k distractors) and FIVR-200K (200 k YouTube URLs,
    12,361 known matches).
  - Gives us concrete target numbers for the frame-level dedup stage:
    at 90 %+ precision, free algorithms reach 0.24–0.60 recall
    depending on hash family.
- How we could implement:
  - Record VCDB/FIVR as **future-work benchmarks** in
    `src/specint/compare/harness.py` — our `BenchmarkResult` schema
    already supports naming source datasets, we just need a
    `benchmark_dedup` subcommand once we have frames.
  - Prefer `vPDQ` for the first frame-level dedup pass: free
    license, 0.41 recall on VCDB at 0.98 precision, fast
    (0.0026 s / match).
- What it does *not* give us:
  - Hash-only; no semantic match (e.g. same recipe shot from a
    different angle). For world-model data we may want semantic
    dedup too.
  - VCDB labels are noisy — the paper itself works around subgroup
    mislabels.
- Follow-ups:
  - When adding frame-level dedup, open an issue to script VCDB
    ingestion so we can rerun their table on our stack.
