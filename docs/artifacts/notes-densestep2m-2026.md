# DenseStep2M — Scalable, Training-Free Pipeline for Dense Instructional Video Annotation

- Source: https://doi.org/10.1145/3767308.3836270 (SIGGRAPH Asia 2026)
  and https://arxiv.org/html/2604.26565v1
- Authors / org: SIGGRAPH Asia 2026 paper, group not critical here.
- Year: 2026
- Why we care:
  - Direct evidence that even curated instructional corpora
    (HowTo100M) are dominated by non-instructional time: their pipeline
    retains a video only if ≥75 % of its duration is instructional.
  - Three-step filter — ASR re-transcription (WhisperX), LLM
    segmentation (Qwen2.5-72B), visual alignment (Qwen2.5-VL-7B) —
    produces ~100 k videos and 2 M steps from HowTo100M.
  - "Procedural density" from title + description + recipe steps is
    our current coarse proxy; DenseStep2M is the gold standard once
    we have frames.
- How we could implement:
  - P2 deliverable in `docs/plan-2026-12-13.md`:
    `quality/procedural.py` computes a cheap metadata-only
    approximation of their filter — language-aware imperative-verb
    count + step-delimiter count + ASR-availability flag.
  - When we eventually download frames, Stage 1 (ASR-only) of
    DenseStep2M is almost free and trivially reproducible offline.
- What it does *not* give us:
  - Their pipeline assumes auth-free YouTube downloads, which our
    legal allowlist forbids. We can only replicate the filter on
    permissively-licensed sources.
  - Thresholds (75 %, 72B-model-dependent scoring) are tuned to their
    corpus; we would need our own fixture-based calibration.
- Follow-ups:
  - Build a 100-example hand-labeled set of "procedural vs
    non-procedural" titles/descriptions across cooking + surgery
    domains to calibrate our metadata-only approximation.
