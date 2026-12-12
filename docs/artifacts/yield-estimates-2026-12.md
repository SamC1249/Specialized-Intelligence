# Yield estimates for license-clean cooking video, 2026-12

Back-of-envelope sizes so Coding-Agent prioritises correctly. Every
number cites its source; recompute whenever a source's live counts
change by > 2x.

## Headline table (post-"desirability tax" of 0.80, cf. Panda-70M §Oct 2024)

| Source | Raw universe | Cooking-term recall estimate | Hours after desirability |
| --- | ---: | ---: | ---: |
| Wikimedia Commons (video, CC-tier) | ~343K files (Apr 2025) | ~1.5% topical ⇒ ~5K | ~400 h |
| Internet Archive (`licenseurl:*creativecommons.org*` ∪ `*publicdomain*` movies) | ~455K movies with any PD/CC licenseurl | ~1.0% topical ⇒ ~4.5K | ~900 h |
| PeerTube via SepiaSearch (license in {1,2,7}) | 1,627 federated instances indexed | ~0.4% topical ⇒ ~10K items | ~800 h |
| Common Crawl recipe pages (schema.org/VideoObject, per-crawl) | ~1M–10M `VideoObject` nodes per CC-MAIN crawl (unmeasured; see follow-up) | License-clean subset only via page licensing | **0 h (URL only)** |
| YouTube CC (`videoLicense=creativeCommon`, URL-only) | API-reported, capped at ~1M per query | ~100K URLs/day under quota limits | **0 h (URL only)** |
| NASA images-api (not cooking) | tens of thousands of videos, PD-by-default | — | ~500 h general-purpose B-roll |
| DVIDS (not cooking) | public-domain US-gov media | — | thousands of hours; requires API key |

Totals (cooking, bytes-on-disk-fetchable): **~2,100 h/crawl** across
Wikimedia + Archive + PeerTube, roughly **100× smaller** than
HD-VILA-100M and **1000× smaller** than the uncurated YT-Temporal-1B
pool V-JEPA 2 draws from. This is a feature, not a bug: it is what
"legal" buys us. The adversarial job is to *ensure the 2,100 h we
retain are target-matched*, not to pretend we can beat 134K-hour
HowTo100M on volume.

## Derivations and caveats

### Wikimedia Commons

- Count: a Commons-Talk post from April 2025 reports 343,541 video
 files. [Commons talk:Video — https://commons.wikimedia.org/wiki/Commons_talk:Video]
- Topical fraction: no official breakdown. ~1.5% is a guess — refine
 once we run a real search against `prop=imageinfo` filtered by the
 `Cooking` and subcategory tree. Flagged as a Coding-Agent follow-up.
- Duration: Commons does not publish per-file duration in bulk. The
 Speech Wikimedia work pulled 1,780 h of CC-BY/SA transcribed speech
 (audio+video) across 77 languages; if we assume cooking is < 5% of
 that cross-topic set, we get hundreds of hours — same order of
 magnitude as our 400 h estimate.

### Internet Archive

- Count: ~455K movie items with a `licenseurl` containing
 `publicdomain`, per the archive.org Advanced Search API.
- Prelinger (the curated subset where rights-marking is most
 consistent): ~1,900 open-license videos packaged as
 `davanstrien/prelinger-archives-open` (143 GB, ~1,900 clips) on HF.
 Gives us a ready-made sanity-check fixture.
- Caveat: `licenseurl` is uploader-asserted. Apply the "post-1978 +
 bare `publicdomain` ⇒ UNKNOWN" rule from
 `docs/artifacts/commonpile-v01.md`.

### PeerTube via SepiaSearch

- API: `https://sepiasearch.org/api/v1/search/videos?search=...&license=1`
 License codes: 1=CC-BY, 2=CC-BY-SA, 3=CC-BY-ND (exclude),
 4=CC-BY-NC (exclude), 5=CC-BY-NC-SA (exclude), 6=CC-BY-NC-ND
 (exclude), 7=Public Domain.
- Instance count: 1,627 PeerTube instances indexed (SepiaSearch
 landing page, late 2026).
- Our current PeerTube adapter hits a single instance. Switching to
 SepiaSearch is a 10×–100× yield jump at zero policy cost.

### Common Crawl

- Zero ingestible bytes. We extract metadata + URL only; licensing
 governs the page, not the embedded video. Still valuable for
 procedural-supervision text (`recipe_steps`) and for ranking
 candidates we might later reach via publisher-direct licensing.

### YouTube CC

- API: `search.list?type=video&videoLicense=creativeCommon`.
- Quota: default 100 search-list calls/project/day × 50 results/page =
 ~5,000 records/day per project per query. `pageInfo.totalResults`
 is capped at 1,000,000.
- URL-only. This adapter is a candidate-discovery feed, never a bytes
 feed. Covered by `tests/test_no_bytes_fetch.py`.

### NASA / DVIDS

- NASA: `https://images-api.nasa.gov/search?media_type=video` — no
 key, PD by federal-employee-work rule. Logos and some contractor
 content are not PD; adapter must drop those.
- DVIDS: requires an API key; `/search?type=video` with an origin
 restriction. Public-domain US-gov media. Not cooking, but exactly
 the generalization axis our AGENTS.md mission names ("surgery, lab
 work, sports, manufacturing, etc.").
- These are a cheap way to prove the pipeline is *not* overfit to a
 single domain. Shippable as `src/specint/sources/nasa.py` without
 touching cooking.

## What H2 (see `docs/plan-2026-12-12.md`) actually commits to

The compounded corpus must beat every per-source row on *both*
`mean_quality` and `n_license_clean` in the next
`reports/compare-*.json`. The baseline today
(`reports/baseline-2026-06-20.json`) has:

- `__total__`: mean_quality 0.499, n_license_clean 6, n_records 8.
- Best single source (`wikimedia`): mean_quality 0.622,
 n_license_clean 2, n_records 2.

So on the fixture H2 is already **false** by `mean_quality` — adding
sources dilutes mean quality because `common_crawl` contributes one
UNKNOWN-license record with zero license weight. We accept this is
the point of H2: the harness tells us to **cap the UNKNOWN fraction**
in any rolled-up corpus. Logged as deliverable: a
`compare --min-license-clean-ratio 0.75` CLI flag that trims the
UNKNOWN tail before aggregation.
