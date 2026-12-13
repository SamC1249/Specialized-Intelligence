# `docs/artifacts/` — research notes & ideation log

Short, dated notes on primary sources (papers, dataset cards, public
docs). Each note follows the same template:

```
# <title>

- Source: <URL>
- Authors / org: <...>
- Year: <...>
- Why we care: 1–3 bullets tying the work to Specialized-Intelligence
  deliverables (see `AGENTS.md`).
- How we could implement: concrete, scoped-to-this-repo idea.
- What it does *not* give us: honest limits.
- Follow-ups: things the next adversarial plan should attack.
```

Notes are intentionally short (≤1 page). The goal is a browsable index
of frontier ideas, not a reproduction of the papers.

## Current notes

- `notes-solarwm-2026.md` — SolarWM open data engine for long-horizon
  video world models (14 source datasets, `kept` / `rejected` /
  `tier` partitions, reproducible processing).
- `notes-densestep2m-2026.md` — DenseStep2M training-free pipeline for
  dense instructional-video annotation; the "≥75 % instructional"
  filter is directly reusable.
- `notes-action100m-2026.md` — Action100M + V-JEPA 2 hierarchical
  temporal segmentation; a reference pipeline for the eventual frame
  stage.
- `notes-internet2egoexo-2026.md` — practical open-source pipeline that
  already does license filtering, language packs, and target-hours
  budgeting on YouTube.
- `notes-mlt-dedup-2026.md` — online near-duplicate video dedup with
  sparse clip-level embeddings.
- `notes-phvspec-2025.md` — perceptual video-hash benchmark; concrete
  precision/recall targets on VCDB/FIVR for our future dedup layer.
- `notes-c5-commoncrawl-cc.md` — C5 Common-Crawl Creative-Commons
  pipeline, with `license_location` preference order we should adopt.
- `notes-webdatacommons-schema-2024.md` — Web Data Commons October
  2024 `Recipe` subset; the pragmatic replacement for a raw-WARC
  Common Crawl scrape.
- `notes-contamination-video-benchmarks.md` — cluster-based leakage
  prevention + "real-vs-real" benchmarking caveats for AI-generated
  video detectors (reads over to world-model eval too).
