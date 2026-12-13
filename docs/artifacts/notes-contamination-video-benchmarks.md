# Video-Benchmark Contamination & Leakage

Two complementary 2026 papers inform our evaluation hygiene.

## Find the Leak, Fix the Split (cluster-based split prevention)

- Source: https://arxiv.org/html/2511.13944v2
- Year: 2026
- Mechanism: cluster visually similar frames first, then assign whole
  clusters to {train, val, test} splits. AMI and V-measure quantify
  the cluster-vs-label agreement.
- Direct use: when we eventually promote from metadata to frames, the
  train/val/test split must happen at the **cluster** (not record)
  level. Our `VideoRecord.id` is already stable enough to attach a
  `cluster_id` later without schema churn.

## Where the Real Clips Came From (origin-corpus leakage in AIGC detectors)

- Source: https://arxiv.org/html/2606.31004v2
- Year: 2026
- Mechanism: shows that even AI-generated video detectors can hit
  AUC 0.999 purely from codec-level artifacts tied to the real-clip
  origin. Mitigation: re-encode every clip with a fixed frame-type
  pattern before training/eval.
- Direct use (world-model side):
  - When our downstream team evaluates on, say, Kinetics-700 or
    EgoSchema, **our harvested corpus must not share raw clips, hosts,
    or encoding fingerprints with the eval set**. Our provenance
    already tracks source URL, and we should also track `dump` /
    crawl date / host (see `notes-c5-commoncrawl-cc.md`).
  - Add a `contamination_audit` subcommand that cross-references our
    harvested URLs against the URL lists of public video benchmarks
    (Kinetics, Ego4D, HowTo100M, DenseStep2M).

## Operational implications for Specialized-Intelligence

- P3 for the regression gate: a PR that would add a URL already
  present in `tests/fixtures/_known_benchmark_urls.txt` should fail
  unless explicitly tagged as "benchmark-known".
- `BenchmarkResult` should gain a `n_benchmark_overlap: int` column so
  leakage shows up on the leaderboard, not just in a one-off audit.
