# V-JEPA 2 and VideoMix22M (VM22M)

> arXiv: https://arxiv.org/html/2506.09985 (June 2025, Meta FAIR).
> Repo: https://github.com/facebookresearch/vjepa2 .

## TL;DR

V-JEPA 2 is a self-supervised video encoder family (ViT-L through ViT-g,
300M–1B params) pretrained on `VideoMix22M`, a 22M-sample mixture of
five public sources with per-source sampling weights. The critical
methodological claim for *our* repo is not the encoder; it is that
**retrieval-based curation of a large uncurated pool against a
target-distribution of smaller curated datasets** matches the full
mixture at ViT-L and compounds with it at ViT-g.

## The mixture

| Source | Samples | Hours | Weight | Curated? |
| --- | --- | --- | --- | --- |
| SSv2 (ego, Goyal 2017) | 168K | 168 | 0.056 | No |
| Kinetics (exo, Carreira 2019) | 733K | 614 | 0.188 | No |
| HowTo100M (exo, Miech 2019) | 1.1M | 134K | 0.318 | No |
| YT-Temporal-1B (exo, Zellers 2022) | 19M | 1.6M | 0.188 | **Yes** |
| ImageNet (images, Deng 2009) | 1M | n/a | 0.250 | No |

The curation for YT1B is a cluster-based retrieval loop: extract
scenes, embed each scene, then pull scenes whose embeddings sit in
clusters close to the union of Kinetics + SSv2 + COIN + EpicKitchen
training distributions — explicitly **not** the validation sets.
This recovers a target-shaped subset from an otherwise noisy pool.

## Why it matters for Specialized-Intelligence

- Our current `quality/metrics.py` score is one-dimensional and has
 no notion of a *target distribution*. H3 in `docs/plan-2026-12-12.md`
 proposes a text-only target-matched scorer as the smallest possible
 analogue.
- We can bootstrap our target centroid from the Common-Pile-style
 openly-licensed subset of Kinetics-like action classes
 (`chopping`, `stirring`, `plating`, `kneading`, `whisking`, ...)
 as keyword anchors, then grow to embeddings when we accept a
 sentence-transformers dependency.
- **Legal note:** HowTo100M is Apache-2.0 on the index files only —
 the clips still live on YouTube and are subject to YouTube's ToS.
 V-JEPA 2 is a Meta-internal reproduction; nothing about the
 pretraining release licenses the underlying YouTube media to us.
 We use the *recipe* of weighted mixing + target-matched curation,
 not the HowTo100M URL list.

## Follow-ups we should file

- "Can a pure-metadata target-matched scorer recover the top-K that
 an embedding-based one would?" — our H3 experiment.
- "Would re-captioning our fixture videos with a strong VLM reproduce
 Koala-36M's long-caption gain?" — out of scope today, flagged for a
 later plan after we have >= 1,000 license-clean records to try it on.
