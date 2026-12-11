# EPIC-KITCHENS and Ego4D — benchmarks we cannot ingest

**Primary sources:**
- Damen et al., "Scaling Egocentric Vision: The EPIC-KITCHENS
  Dataset", ECCV 2018; EPIC-KITCHENS-100 (2021). Site:
  https://epic-kitchens.github.io
- EPIC-KITCHENS-100 annotations license:
  https://github.com/epic-kitchens/epic-kitchens-100-annotations/blob/master/license.txt
- Grauman et al., "Ego4D: Around the World in 3,000 Hours of
  Egocentric Video", CVPR 2022 Oral. Site: https://ego4d-data.org

## Why they matter

Both datasets are **gold-standard egocentric cooking / daily-activity
video**. EPIC-KITCHENS-100 provides:

- 45 kitchens, 4 cities, 100 hours Full HD, 20 M frames.
- 90 K action segments, 20 K unique narrations, 97 verb / 300 noun
  classes.
- Per-recording accelerometer + gyroscope streams.

Ego4D provides ~3,670 hours of first-person video across home
cooking, cleaning, sports, outdoor, and workplace settings, with
multiple benchmark tracks (hands & objects, episodic memory, forecasting,
social, audio-visual diarization).

## Why we cannot ingest them

| Dataset | License | What that means for us |
| --- | --- | --- |
| EPIC-KITCHENS-100 | **CC-BY-NC-4.0** | Research use OK with attribution. **Non-commercial only.** Commercial license available for £7 k–£49 k from the University of Bristol. |
| Ego4D | **Institutional license agreement** | Per-user or per-institution agreement, non-transferable, non-redistributable. Permits training commercial models from annotations, but not *redistributing* the videos or derived frames. Access credentials expire after 14 days. |

Under AGENTS.md Hard Constraint #1 we treat both as **gated** and
**do not include them in our training corpus**. We do, however, use
them as:

1. **Evaluation surfaces.** Any quality scorer we build must be
   evaluated on EPIC-KITCHENS metadata (titles, verb/noun labels)
   as a correctness check. We can run `score_record` over the
   official annotation JSON without touching pixels.
2. **Taxonomy sources.** EPIC-KITCHENS's 97 verb / 300 noun taxonomy
   is a complementary vocabulary to HT-Step's 4,958 wikiHow steps.
   We can expose a crosswalk `EPIC_verb → HT_step` for downstream
   analysis without redistributing EPIC pixels.
3. **Design targets.** When we ask "would our pipeline produce
   something that looks like EPIC on legal data?" we have a concrete
   yardstick.

## The ego-centric gap in our current pipeline

None of our current four sources (Wikimedia, Internet Archive,
PeerTube, Common Crawl) carries egocentric footage at any scale.
This is a *domain gap* that matters for world modeling. Known legal
sources to investigate (future plans):

- **ADL (Activities of Daily Living), Stanford.** CC-BY.
- **TREK-150, FPV-Kitchen.** Small, mostly CC.
- **Wearable-camera YouTubers under CC BY.** Hand-curated channels
  — treat as untrusted labels per
  `docs/artifacts/youtube-cc-license-filter.md`.
- **Our own recording.** Out of scope for internet-scale, but worth
  noting that first-party capture on public domain scenes is the
  only guaranteed-legal path at scale for egocentric cooking.

## Implementation leverage

- **Reporting only, no ingest.** Document EPIC / Ego4D in
  `AGENTS.md`'s "Legal Source Allowlist" section as **explicitly
  excluded**, with a pointer to this note. Prevents a well-meaning
  future agent from adding them to the pipeline.
- **Eval harness (future):** `tests/test_eval_epic_kitchens.py`
  reads a committed slice of the public EPIC-KITCHENS-100 annotation
  JSON (which is annotations only, CC-BY-NC usable for research
  purposes with attribution) and runs `score_record` against the
  titles. We assert the top-decile correlates with the dataset's
  official "verbosity" / "diversity" metric. No pixel ever touches
  our tree.
- **Taxonomy crosswalk:** `src/specint/quality/taxonomies.py`
  exposes `EPIC_VERBS: set[str]` and `HT_STEPS: set[str]` as frozen
  constants. Any new quality component that uses these must
  attribute the source.
