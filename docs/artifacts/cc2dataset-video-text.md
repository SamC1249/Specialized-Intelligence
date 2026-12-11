# cc2dataset — Common Crawl → video/text pairs at scale

**Primary source:** `rom1504/cc2dataset`
(https://github.com/rom1504/cc2dataset), the companion pipeline to
LAION-5B.

## What it does

- Iterates Common Crawl **WAT** files (one WAT ≈ 1 CC segment of HTML
  metadata, ~1 GB).
- Extracts `(link, alt_text)` pairs where the link points to a media
  URL. Document types supported:
  - **image/text:** 88 B after dedup (229 B if empty text allowed).
  - **audio/text:** 500 M after dedup.
  - **text doc:** 5 B after dedup.
  - **video/text:** **300 M after dedup**.
- Dedup is `(url, text)`-based, run during extraction, so output size
  stays sane.
- Throughput: one WAT in ~**50 s** on a single CPU. Full CC (5 M WATs)
  therefore costs **~70 k CPU-core-hours** for the first stage.

## Why this matters

- **300 M** video/text pairs is the right order-of-magnitude for a
  training corpus. For reference, Panda-70M is 70 M; HD-VILA-100M is
  100 M. cc2dataset is the *public-domain* alternative pipeline that
  does not require Snap's or Microsoft's dataset licenses — and it's
  pure infrastructure code (MIT).
- The output is "stage 1" — link + caption only, minimal quality
  filtering. Real training corpora apply CLIP (or in our case,
  license + provenance + procedural-density filters) as stage 2.
- 70 k CPU-core-hours is **~5 k USD on spot AWS**, which is too
  expensive for us this quarter but *not* out of reach via volunteer
  compute, research grants, or a distilled subset (one CC month =
  ~6 k core-hours ≈ $400).

## Practical notes from reading the code

1. `single_warc_example.py` processes **one** WAT end-to-end locally
   in <2 min. That is our offline-testable kernel. Our
   `tests/fixtures/common_crawl/` should include a tiny WAT slice so
   we can run the same code path offline.
2. The filtering in stage 1 is intentionally minimal: "does it look
   like a URL / is the caption non-empty". Every other signal (license,
   dedup, quality) is downstream. This separation is what we already
   have architecturally (adapters emit `VideoRecord` with
   `license=UNKNOWN`; quality + harness filter later).
3. The tool supports Spark for parallelism out-of-the-box, which means
   a `WDCSchemaOrgSource` built on this pattern can reuse the exact
   same partitioning as cc2dataset without reinventing the
   coordination layer.

## Implementation leverage

- **Phase 1 (this quarter, offline):** add `WATSliceSource` with a
  committed 100-KB WAT fixture at `tests/fixtures/common_crawl/mini.wat`
  (or a parquet of ~20 pre-extracted VideoObject rows). This gives us
  a fast, offline test for the scale path *without* 70 k core-hours.
- **Phase 2 (next quarter, live):** drop in cc2dataset itself as a
  Python dep, add `src/specint/sources/cc2_video.py` as a thin wrapper
  that hands cc2dataset's output through our license classifier and
  dedup. Expected runtime: ~**50 s per WAT**, embarrassingly parallel.
- **Phase 3 (stretch):** reuse cc2dataset's `--document_type audio`
  mode to pull the ASR-ready audio tracks of the same corpus. Audio
  is cheap storage, cheap decode, and already roughly aligned to the
  video track we care about.
- **CI hook:** gate the live WAT iteration behind
  `SPECINT_RUN_INTEGRATION=1` exactly the same way the current harness
  does. Never add a WAT download to the default `pytest` path.
