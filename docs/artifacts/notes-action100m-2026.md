# Action100M — A Large-scale Video Action Dataset

- Source: https://arxiv.org/abs/2601.10592
- Authors / org: Action100M team (V-JEPA 2 line).
- Year: 2026
- Why we care:
  - 1.2M internet instructional videos → ~100M temporally localized
    segments with open-vocabulary action captions.
  - License on the dataset release itself is CC BY 4.0, which is
    compatible with our allowlist for *metadata reuse* even if we
    cannot ship their videos.
  - Hierarchical temporal segmentation via V-JEPA 2 embeddings is the
    state-of-the-art shape of a frame-level stage we will eventually
    need. Tree-of-Captions + aggregator LLM is directly transferable.
- How we could implement:
  - Record their segment-level JSON schema in `docs/artifacts/` so
    that when we promote to frames, our `SegmentRecord` subtype is
    compatible with existing eval harnesses.
  - Use their reported scaling law (open-vocab segment yield
    per video hour) to size the ingestion budget required for our
    cooking slice.
- What it does *not* give us:
  - No raw media release, no legal claim over the source videos —
    they annotate others' content.
  - Pipeline depends on V-JEPA 2 + GPT-OSS-120B, i.e. heavy GPUs; not
    the right v0 for us.
- Follow-ups:
  - Benchmark our (eventual) procedural-density filter by comparing
    coverage against Action100M's `brief_action` vocabulary on the
    overlap of permissive-license videos.
