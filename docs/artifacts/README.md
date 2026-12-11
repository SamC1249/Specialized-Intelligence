# docs/artifacts/

Research notes and paper summaries. Each file is a short, opinionated
digest of an external artifact (paper, dataset, pipeline) that is
directly useful to the Specialized-Intelligence mission.

Format: every note ends with an **Implementation leverage** section
that names one or more concrete TODOs in the current adversarial plan
(`docs/plan-YYYY-MM-DD.md`). If a note has no leverage section, it
should not be in this folder — put it in a personal scratchpad
instead.

## Index (2026-12-11)

| File | Topic | Most-cited leverage |
| --- | --- | --- |
| `openvid-1m.md` | OpenVid-1M (ICLR'25) — 1 M CC-BY-4.0 video/text pairs, 2,051 h, 433 K at 1080p. | Baseline for "what good looks like" at legal-corpus scale. |
| `panda-70m-pipeline.md` | Panda-70M curation pipeline (shot-split → CLIP/SigLIP aesthetic → OCR text filter → optical-flow motion filter → VLM recaption → VideoCLIP-XL alignment). | Concrete filter stack to copy *without* their non-commercial license. |
| `ht-step-howto100m.md` | HT-Step (NeurIPS'23 D&B): 116 k temporal step annotations over 20 k HowTo100M cooking videos aligned to a 4,958-step wikiHow taxonomy. | Procedural-density scorer + wikiHow taxonomy for step-level labels. |
| `web-data-commons-videoobject.md` | Web Data Commons 2023 schema.org corpus (97 B RDF quads via Any23 over Common Crawl). | How to extract VideoObject at CC scale in one AWS run. |
| `cc2dataset-video-text.md` | rom1504/cc2dataset — 300 M video/text pairs after dedup from Common Crawl WATs at 70 k CPU-core-hours. | Stage-1 blueprint for our `common_crawl` source's `search()`. |
| `tmk-pdqf-video-dedup.md` | TMK+PDQF (Facebook) whole-video perceptual hash + vPDQ frame-level hash. | Phase-2 dedup when title+duration fingerprint collides. |
| `transnetv2-shot-detection.md` | TransNetV2 shot-boundary detection (27×48 RGB, 100-frame windows). | Clip-level segmentation before any downstream ingest. |
| `commoncrawl-creativecommons-c5.md` | BramVanroy/CommonCrawl-CreativeCommons (C5) — license location tiering (meta > json-ld > link > a). | License-classifier confidence tiers in `src/specint/licenses.py`. |
| `youtube-cc-license-filter.md` | YouTube Data API `videoLicense=creativeCommon` yield math and label-trust caveats. | How far 5 k search/day gets us; why we must stay metadata-only. |
| `epic-kitchens-ego4d-licenses.md` | EPIC-KITCHENS (CC-BY-NC-4.0) and Ego4D (institutional license, no redistribution). | Benchmarks we *cannot* ingest but *should* reference. |
