# SolarWM — Open Data and Scalable Training for Long-Horizon Video World Models

- Source: https://arxiv.org/html/2609.02886v1 (also
  https://huggingface.co/datasets/junchaoh-cs/SolarWM-Data)
- Authors / org: Junchao Hu et al.
- Year: 2026
- Why we care:
  - Canonical reference for "data engine as a product": 14 source
    datasets are converted into a single frame-aligned contract
    (visual observation, metric camera geometry, captions, quality
    metadata, selection decisions, provenance).
  - Explicitly keeps the `rejected` partition with `kept`,
    `kept_tier`, `reject_reasons` fields — exactly the audit trail
    `AGENTS.md` demands.
  - Media retains upstream licenses; there is no blanket license — so
    SolarWM's pipeline shape, not its corpus, is what we should copy.
- How we could implement:
  - Extend `VideoRecord` with `kept: bool`, `kept_tier: {"high",
    "xhigh", "rejected"}`, and `reject_reasons: list[str]`. Today we
    silently drop non-qualifying records; SolarWM shows we should
    keep them in the compare report so threshold changes are a
    deterministic rerun, not a re-scrape.
  - Mirror the "owner" concept: a single upstream dataset can
    produce multiple processing partitions (e.g. `wikimedia-cooking`
    vs `wikimedia-cooking-clean`).
- What it does *not* give us:
  - Zero legal cover for redistribution. Their raw-WDS is
    permission-gated. We cannot copy their media handling.
  - It is a *consumer* of other corpora, not a scraper — orthogonal
    to the source-adapter layer we are building.
- Follow-ups:
  - Mine `releases-v1/licenses/source-registry.json` schema for a
    design reference when we add our own provenance aggregator.
