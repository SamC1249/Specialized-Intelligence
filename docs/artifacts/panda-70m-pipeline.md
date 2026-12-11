# Panda-70M Curation Pipeline

**Primary sources:**
- Chen et al., "Panda-70M: Captioning 70M Videos with Multiple
  Cross-Modality Teachers" (Snap Research, 2024).
- Pipeline reference: EasyAnimate's `stage_2_video_filtering.sh`
  (`aigc-apps/EasyAnimate`).
- Desirability filter: Panda-70M README update (Oct 2024).

**Legal status:** Panda-70M itself is **Snap Inc. Non-Commercial
Research License**. Its *source* videos come from HD-VILA-100M, which
is likewise non-commercial. We **do not** use Panda-70M or HD-VILA-100M
directly. We *copy the pipeline design* — which is not copyrightable —
and apply it to our legal source allowlist.

## The seven stages that matter

1. **Shot splitting (PySceneDetect → FFmpeg).** Discard clips <3 s,
   recursively split clips >10 s. This is the first-order bulk filter.
2. **TransNetV2 shot-boundary verification.** PySceneDetect under- and
   over-splits; TransNetV2 produces per-frame transition probabilities
   at 27×48 resolution. Apply threshold 0.4; keep scenes with length
   ∈ [2 s, 10 s]; optionally crop 0.5 s off each end to avoid dissolve
   artifacts. See `docs/artifacts/transnetv2-shot-detection.md`.
3. **Semantic consistency filter.** Compute CLIP or DINOv2 similarity
   between first frame, last frame, and keyframes. Reject if the
   minimum pairwise similarity < 0.8. This catches cases where the
   shot detector *missed* a cut.
4. **Aesthetic filter.** Average aesthetic score of 4 uniformly-sampled
   frames via `aesthetic-predictor-v2-5` (SigLIP backbone). Reject
   below 4.0 / 10.
5. **Text-area OCR filter.** EasyOCR on the middle frame. Reject if
   detected text occupies > 2 % of frame area (filters slide-deck
   videos, screencasts, lower-thirds-heavy news footage).
6. **Motion filter.** Inter-frame optical-flow magnitude. Keep clips
   whose mean flow is in [2, 20] — this rejects both "still-image with
   zoom" clips and shaky unusable footage.
7. **Re-captioning.** InternVL2-40B-AWQ (or smaller) produces a dense
   caption. Llama-3.1-70B rewrites it to match video-generation
   training style. VideoCLIP-XL scores (caption, video) alignment;
   reject below 0.20.

**End-to-end yield on Panda-70M:** 80.5 % of clips pass the
desirability filter after the final `TransNetV2` single-shot check.
The six rejected categories are: low-desirability-score (5.28 %),
still-foreground-image (6.82 %), tiny-camera-movement (1.20 %),
screen-in-screen (5.03 %), computer-screen-recording (1.13 %), with
some overlap.

## Implementation leverage

- **Phase 1 (metadata-only, today).** We cannot run TransNetV2, CLIP,
  or optical flow in a metadata-only scorer. But we *can* compute
  proxies from upstream metadata: `duration_s` bounds ([3 s, 600 s]),
  explicit "screencast" / "slides" / "tutorial" keyword de-weighting,
  and language detection to approximate "narrated instructional"
  signal. This becomes the `desirability_prior` component in
  `quality/metrics.py` v2.
- **Phase 2 (first byte-level pass).** When we promote top-k candidates
  from a `BenchmarkResult` to actually fetch, run TransNetV2 on the
  first 90 s only (≈ 2 s of GPU time per clip at batch 1) to confirm
  shot structure. Any clip whose TransNetV2 predicts 0 shot-boundaries
  for its full duration is either a long-take worth keeping or a
  screencast we should reject — disambiguate with optical-flow mean.
- **Phase 3 (captioning).** Our `recipe_steps` field already encodes
  the Panda-70M "re-caption" idea, but sourced *from the page* not
  from a VLM. When we cannot find page-provided steps, fall back to
  Whisper-large-v3 ASR on the clip and align it to a wikiHow step
  taxonomy (HT-Step pattern — see `docs/artifacts/ht-step-howto100m.md`).
- **Ablation hooks.** The ablation CLI (plan item 1) should accept a
  "panda-aesthetic-only" profile that disables every component except
  aesthetic + motion. We need to show our *default* profile beats it
  on procedural-task evals so we are not just reimplementing Panda-70M
  under a different license label.
