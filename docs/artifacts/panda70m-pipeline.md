# Panda-70M data pipeline (and why we can borrow the recipe but not the data)

> Paper: https://arxiv.org/html/2402.19479 (CVPR 2024).
> Repo: https://github.com/snap-research/panda-70m .
> Supplementary: https://openaccess.thecvf.com/content/CVPR2024/supplemental/Chen_Panda-70M_Captioning_70M_CVPR_2024_supplemental.pdf

## Why not just use Panda-70M directly

- Panda-70M is derived from HD-VILA-100M, which in turn is a
 URL-list over YouTube.
- Named in a class-action complaint (Case 3:25-cv-10287, filed April
 2026 in the Northern District of California) that argues the dataset
 license covers only the index files — the YouTube videos themselves
 remain third-party copyrighted works, and their retrieval violates
 YouTube's ToS and anti-circumvention provisions.
- Under our AGENTS.md hard constraints we cannot download, re-host,
 or redistribute Panda-70M clips. We **can** borrow the pipeline and
 run it over our own license-clean media in `pipeline/stage2.py`.

## The pipeline (what we want to copy)

1. **Semantics-aware splitting (Panda §3.1).**
 - Stage A: PySceneDetect `ContentDetector(threshold=25,
 min_scene_len=15)` over the raw video.
 - Stage B: For clips longer than 5 s with no detected cut,
 insert artificial cuts every 5 s. For adjacent clips, re-merge
 if ImageBind frame embeddings are within 0.15 cosine distance
 at the endpoints.
 - Drop clips shorter than 2 s. Trim 10% of the head and tail to
 avoid transitional noise.
 - Reports ~7.9s average clip length vs 4.1s for raw PySceneDetect,
 with "Max Running LPIPS" semantic-consistency score 0.256 vs
 0.247. Our take: this is where the training-sample "useful unit"
 actually gets defined; it is not a free parameter.

2. **Captioning (Panda §3.2).** Multi-teacher: VideoLLaMA + Video-LLaVA + a
 vision-text alignment scorer picks the best per-clip caption. Out
 of scope for us until we have >= 10K license-clean clips.

3. **Oct 2024 desirability annotations (Panda repo).** Per-clip label
 in `{desirable, 0_low_desirable_score, 1_still_foreground_image,
 2_tiny_camera_movement, 3_screen_in_screen, 4_computer_screen_recording}`.
 Published distribution: 80.5% desirable, 6.8% still foreground,
 5.3% screen-in-screen, 5.3% low aesthetic, 1.2% tiny camera motion,
 1.1% screen recording. This is a free operational prior for how
 much of a general web-video pool is actually usable for video
 generation: ~80%. Our yield estimates in
 `docs/artifacts/yield-estimates-2026-12.md` apply the same 0.80
 "desirability tax" to our raw candidate counts.

4. **Shot Boundary Detection (TransNetV2)** is published as per-clip
 interval lists. For single-shot world-model pretraining, retain
 only clips with a one-interval list. Useful downstream signal
 that we should emit alongside our records; irrelevant at the
 metadata-only (stage 1) layer.

## What stage 1 (our current repo) can borrow today

- Nothing from the vision pipeline — it all requires downloading the
 media.
- The **failure-mode taxonomy** (`screen-in-screen`,
 `tiny-camera-movement`, etc.) can seed *metadata-side* exclusion
 heuristics: title/description keywords like "screencast", "slides",
 "unboxing", "tutorial walkthrough" correlate with
 `4_computer_screen_recording`. Worth a text filter in the quality
 scorer. Logged under Coding-Agent follow-ups.

## Legal boundary we must enforce

- `src/specint/pipeline/stage2.py` (to be shipped by Coding-Agent) must
 refuse to run on any record whose `license.is_redistributable` is
 false. Enforced by `tests/test_policy.py` once stage 2 lands.
- No part of our pipeline ever reads `HD-VILA-100M` CSVs or Panda-70M
 clip lists; `tests/test_no_bytes_fetch.py` guards the imports.
