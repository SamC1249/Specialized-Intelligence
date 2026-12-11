# TransNetV2 — shot-boundary detection as the first bulk filter

**Primary sources:**
- Souček, Lokoč, "TransNet V2: An Effective Deep Network Architecture
  for Fast Shot Transition Detection", 2020.
- Reference impl: `soCzech/TransNetV2`.
- Production integration: NVIDIA NeMo Curator
  (`nemo_curator.stages.video.clipping.transnetv2_extraction`).

## How it works in two sentences

Downsample video to **48×27 RGB** at native fps. Feed 100-frame
sliding windows with 50-frame stride into the model; it emits a
per-frame `P(shot transition)`. Apply threshold (**default 0.5**,
production stacks use **0.4**), then `predictions_to_scenes()` to get
`[start_frame, end_frame]` inclusive scene spans.

## Why this is the right first filter

- **Cheap.** 48×27 input means TransNetV2 runs at hundreds of fps on
  a single consumer GPU. It can be the first stage over the entire
  intake, before any CLIP / optical-flow / VLM pass.
- **Deterministic.** Pure feed-forward model with fixed weights.
  Given the same video bytes it produces bit-identical outputs —
  important for our reproducibility invariant.
- **Semantically meaningful at the clip level.** Our downstream world
  model wants single-shot "scene continuity" clips. TransNetV2 is
  how OpenVid, Panda-70M, and NeMo Curator all generate their clip
  spans.

## Production clipping recipe (NeMo Curator defaults)

```python
TransNetV2ClipExtractionStage(
    threshold=0.4,
    min_length_s=2.0,
    max_length_s=10.0,
    max_length_mode="stride",  # or "truncate"
    crop_s=0.5,  # drop dissolves / cross-fades
    gpu_memory_gb=10,
    limit_clips=-1,
)
```

Notes:
- `max_length_mode="stride"` produces a stream of consecutive
  max-length clips when a single shot is very long. This is correct
  for cooking videos where a single multi-minute take covers "sauté
  onions" — we want many samples of that action.
- `crop_s=0.5` removes dissolve / wipe artifacts that leak into the
  first and last half-second of each shot.

## Why we cannot use it in the metadata scorer

TransNetV2 needs the actual pixels. Our metadata scorer is
intentionally offline and byte-free. The right pattern is:

1. Metadata scorer ranks candidates.
2. Top-k are fetched (only if license allows redistribution).
3. TransNetV2 segments each fetched video.
4. Per-clip quality signals (motion, aesthetic, OCR) are computed on
   the segmented clips.
5. Only clips that pass stages 3–4 enter the training corpus.

This mirrors the Panda-70M pipeline exactly; the only thing we
substitute is the *source* (legally permissive) and the *scoring*
(procedural-density emphasized, not aesthetic).

## Implementation leverage

- **Plan item 7 (Determinism test):** when we eventually add
  TransNetV2 segmentation, the test should assert that running it
  twice on the same fixture video produces byte-identical
  `scene_spans` JSON. Model weights must be pinned by SHA.
- **`VideoRecord` extension (future):** add
  `scene_spans: list[tuple[float, float]] | None`. The schema update
  belongs in `db_structured.md` before the first adapter exposes it.
- **Interface design now, impl later:** define
  `src/specint/clipping/segment.py::segment_shots(video_bytes) -> list[(start_s, end_s)]`
  as a pure function with a mocked implementation that reads scene
  spans from a sidecar JSON fixture. This lets us wire the test
  pipeline now and swap in TransNetV2 when we first touch bytes.
- **Fixtures:** check in a *sidecar* JSON of expected scene spans for
  three test videos (`single_take.json`, `three_cuts.json`,
  `dissolve_heavy.json`). These are what the fast tests compare
  against — no model weights required in CI.
