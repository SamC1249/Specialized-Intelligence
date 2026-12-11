# HT-Step + HowTo100M — procedural supervision for cooking

**Primary sources:**
- Afouras, Mavroudi, Afifi, et al., "HT-Step: Aligning Instructional
  Articles with How-To Videos", NeurIPS 2023 Datasets & Benchmarks.
- Miech et al., "HowTo100M: Learning a Text-Video Embedding by
  Watching Hundred Million Narrated Video Clips", ICCV 2019.
- Repos: `facebookresearch/htstep`,
  `di.ens.fr/willow/research/howto100m/`.
- Related: Boccanfuso et al. (arXiv:2311.15964) using 338 K cooking
  videos from HowTo100M + RecipesNLG.

**Legal status:**
- HowTo100M is a *list of YouTube video IDs* — the video rights sit
  with the original uploaders. Many of these have since been deleted.
  HT-Step provides *annotations only* (JSON files), not video.
- We **cannot redistribute** HowTo100M clips. We **can** use HT-Step
  annotations under its research license as a *supervision signal*
  for our own legally-sourced cooking videos, as long as we don't
  republish the HowTo100M pixels.

## What HT-Step provides

- **20,000 cooking videos** aligned to **495 cooking activities**.
- **116,000 temporal step-segment annotations** (≈ 2,100 hours).
- **4,958-step wikiHow-derived taxonomy** of cooking actions
  (e.g. "chop the onion", "sauté until translucent").
- Each annotation: `(video_id, [start_s, end_s], step_id, task_id)`.

The **4,958-step taxonomy** is the headline artifact. It encodes a
canonical vocabulary of cooking actions scraped from wikiHow headings
and paragraph bodies. Each step has a descriptive headline and a
long-form paragraph, so it is directly usable as a text-side target
for video-caption alignment.

## Why it matters for us

1. **Taxonomy-first quality signal.** Our current
   `_score_has_steps` and `_score_text_density` treat `recipe_steps`
   as opaque strings. If we instead match each parsed step against the
   HT-Step taxonomy (even approximately, via sentence-embedding
   nearest-neighbor), we get:
   - a scalar "fraction-of-steps-mapped-to-known-cooking-action"
     that predicts whether a page is actually a recipe or a
     SEO-stuffed fake recipe.
   - a discrete action vocabulary for downstream world-modeling —
     the same vocabulary HT-Step validators use.
2. **Evaluation set without redistribution.** HT-Step's video_splits
   are a well-defined 20 K-video train/val split. We can run *our
   quality scorer* on the HT-Step metadata (title + wikiHow task
   label) and compare per-source mean quality against theirs —
   a transferable eval without ever downloading a frame.
3. **Weak ASR supervision pattern.** The 2311.15964 paper's
   "Sieve & Swap" method is suggestive: pair a legally-permissible
   cooking video's ASR with the closest wikiHow recipe, swap the ASR
   with the recipe's step text where IoU ≥ 0.1. This is a route to
   step-level supervision over our own (CC) cooking corpus without
   manual labeling.

## Implementation leverage

- **Plan item 4 (Procedural-density component):** add a `step_taxonomy`
  sub-score. Load the HT-Step taxonomy once at import time, compute
  fuzzy / embedding match of each `VideoRecord.recipe_steps` entry
  against it, and expose the mapped-fraction as an additional feature
  of the quality scorer.
- **Plan item 6 (Domain-swap smoke test):** HT-Step taxonomy is
  cooking-only, so swapping to surgery / lab work requires a different
  taxonomy. Design the loader interface in step 4 to accept any
  taxonomy JSON of shape `{step_id: {headline, paragraph, activity_id}}`
  so we can swap in a surgical-step taxonomy (e.g. CATARACTS,
  MISAW) later without code changes.
- **New source adapter (future):** `sources/wikihow.py` — wikiHow is
  CC-BY-NC-SA 3.0 for text (non-commercial, which blocks us from
  distribution but *not* from using as a reference-only taxonomy for
  our own crawl). Document the NC gate carefully in the adapter
  docstring.
