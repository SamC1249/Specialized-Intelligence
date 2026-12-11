# OpenVid-1M (ICLR 2025)

**Primary source:** Nan et al., "OpenVid-1M: A Large-Scale High-Quality
Dataset for Text-to-video Generation", ICLR 2025.
Project: https://github.com/NJU-PCALab/OpenVid-1M —
Mirror on HF: `nkp37/OpenVid-1M`.

## What it is

- **1,000,000 curated video / caption clips.**
- **433 K clips at 1080p** (the OpenVidHD-0.4M split, ~4.5 TB).
- **~2,051 hours** of footage total, across cooking, scenery, people,
  objects, etc.
- **License: CC-BY-4.0.** This is the critical bit: it is one of the
  very few large-scale video datasets we could, in principle, use
  under our hard constraints (attribution + cite). Most "big" video
  corpora are non-commercial (Panda-70M, HD-VILA-100M) or require
  institutional sign-off (Ego4D).

## How it was built

OpenVid is a **curated subset of pre-existing corpora** — primarily
Panda-70M, plus ChronoMagic, CelebV-HQ, and Open-Sora-plan — not a
fresh crawl. The curation pass is:

1. Pull clips from the source corpora at ≥512×512.
2. Score each clip for aesthetics, clarity, and motion.
3. Re-caption with a strong vision-language model (so captions are
   expressive, not the parent dataset's noisy ASR).
4. Keep only clips whose caption-video alignment passes a
   VideoCLIP-style filter.

Crucially, the **CC-BY-4.0 license applies to OpenVid's selections,
captions, and metadata — not to the underlying video files**, which
inherit whatever the parent corpus (HD-VILA-100M, Panda-70M, ...)
originally required. This is the typical "clean subset over dirty
superset" pattern we can mirror.

## Why it matters for Specialized-Intelligence

1. **Yield benchmark.** Any legal cooking subset we assemble should be
   compared against "OpenVid filtered to cooking". If we can produce
   fewer hours but with equivalent quality signals (shot continuity,
   aesthetic, motion), that proves our pipeline competes.
2. **Caption generation is the hard part.** OpenVid's own paper
   confirms that the *caption* is what makes a clip training-useful,
   not the pixels. Our metadata-only scorer today mostly uses title
   + description length as a proxy; we should add an explicit
   caption-quality component (length, vocabulary density, verb
   count) in v2 of the scorer.
3. **Resolution isn't a quality signal in isolation.** OpenVid keeps
   both 512 and 1080p clips because downstream models train at both.
   Our current `_score_resolution` penalizes <720p linearly; that's
   likely wrong.

## Implementation leverage

- Plan item 1 (Ablation harness): include an OpenVid-aligned "aesthetic-
  only" weight profile so we can report our ranking under the same
  scoring philosophy OpenVid uses.
- Plan item 4 (Procedural-density quality component): use OpenVid's
  caption-length distribution (publicly available on HF) as a target
  calibration curve for `_score_text_density`.
- Future `sources/openvid.py`: treat the OpenVidHD CSV as a lookup
  table of known-CC-BY clips. We never host the pixels; we store the
  `(clip_id, parent_url, caption, duration, aesthetic_score)` row.
  This is our cleanest "known-good" baseline.
