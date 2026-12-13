# MLT-Dedup — Large-scale Online Video Deduplication

- Source: https://dl.acm.org/doi/10.1145/3770855.3818450
- Authors / org: ACMMM 2026 industry track.
- Year: 2026
- Why we care:
  - Reports **91 % reduction in online repetition at 90 % precision**
    with multi-level (sparse clip-level + dense frame-level)
    embeddings plus a differential-feature spatial-temporal matcher.
  - Two-stage shape — cheap sparse retrieval, expensive
    pairwise match — is the right factoring for our pipeline:
    metadata hash now, embedding later, pairwise re-check at harvest
    time only for high-value sources.
  - Index capacity scales 5× from the sparse representation; directly
    informs our dedup budget planning.
- How we could implement:
  - P2 deliverable: `quality/dedup.py` (metadata-only v0) computes a
    `normalized_title + duration_bucket` hash and surfaces
    `n_near_duplicates` in every `BenchmarkResult`.
  - When we have frames, the natural upgrade is the sparse clip-level
    encoder; until then, metadata dedup is a free lower bound.
- What it does *not* give us:
  - Pipeline is tuned on a closed 24M-video in-house corpus.
    Absolute numbers (91 %) do not transfer; we should re-measure on
    our fixtures.
  - No dataset release.
- Follow-ups:
  - Benchmark our hash dedup against VCDB/FIVR-200K (see
    `notes-phvspec-2025.md`) to establish a precision/recall floor
    we must beat before shipping a learned dedup layer.
