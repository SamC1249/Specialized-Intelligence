# YouTube Data API — `videoLicense=creativeCommon`

**Primary sources:**
- Google, "YouTube Data API v3 — `search.list`"
  (https://developers.google.com/youtube/v3/docs/search/list),
  accessed 2026-12-11.
- Corpora Blog, "Creative Commons YouTube Videos for AI Training",
  2026-11-04 (CC version history, label-trust caveats).

## The bare facts

- `search.list?type=video&videoLicense=creativeCommon` returns only
  videos where the uploader has selected the **CC BY** option.
- YouTube offers *exactly one* CC variant: CC BY. There is no
  CC-BY-SA, CC-BY-ND, CC-BY-NC on YouTube — if the API tells you
  `creativeCommon`, it's always BY.
- The version is **ambiguous**. YouTube Help's page currently links
  CC BY 4.0, but archived copies from 2023 / mid-2024 linked CC BY
  3.0. The `status.license` field on the videos endpoint does **not**
  surface the version. For safety, we assume **CC BY 3.0 terms** and
  record the lookup date in `Provenance.query`.

## Quota math

- `search.list` costs **100 units per call**.
- Default daily quota: **10,000 units** total across the project,
  minus 100 for `videos.insert` buckets.
- Default limit for *search* calls specifically: **100 per project
  per day**.
- `maxResults` tops out at **50 per page**.

Therefore the **maximum daily yield of fresh CC-labeled videos** per
unauthenticated project is:

```
100 search-calls/day × 50 results/call = 5,000 videos/day
```

Each result is `(video_id, snippet)`. Promoting to a full record
requires a separate `videos.list?part=status,snippet` call
(1 unit each), which fits comfortably in the 10 k unit bucket:
5,000 videos × 1 unit = 5,000 units, leaving headroom for metadata
enrichment calls.

## Why the label is not ground truth

YouTube Help: "You can add CC BY if the content is licenseable under
the CC BY license." YouTube checks CC against Content ID but cannot
check:

- Third-party clips embedded in the video.
- Commercial music not caught by Content ID.
- People who appear without consent (privacy, not copyright).
- Re-uploads of someone else's CC work mis-attributed as the
  uploader's own.

**Policy implication:** we must treat the CC flag as a **necessary
but not sufficient** condition. A `License.CC_BY` promotion for a
YouTube record should additionally require at least one of:

1. Channel is on a hand-curated allowlist of known-good CC channels
   (e.g. university cooking departments, government agriculture
   channels, open-courseware).
2. Multiple videos on the same channel all declare CC — a channel
   that *consistently* uses CC is less likely to have accidentally
   mis-labeled a single video.
3. Downstream human review for the top-k ranked records before
   training ingest.

## Why we still never download YouTube pixels

AGENTS.md Hard Constraint #1: "No paid datasets, no paywall scraping,
no ToS violations." YouTube's ToS explicitly forbids downloading
videos via means other than the officially-provided download tools.
The `videoLicense=creativeCommon` API returns *metadata only* and we
stop there — the record carries the URL plus the uploader's CC claim,
and the actual frames are fetched (if at all) via Google's officially
sanctioned embed / YouTube Studio / YouTube Partner flows, never via
`yt-dlp` or similar scrapers. This is why our `VideoRecord.media_url`
remains `None` for the YouTube adapter even when `license=CC_BY`.

## Implementation leverage

- **Future `sources/youtube_cc.py`:** metadata-only adapter. Returns
  records with `media_url=None` unconditionally. Routes license
  classification through `src/specint/licenses.py` with input
  `(short_name="CC BY", url=None, source="youtube")` so the unified
  classifier can require the allowlist check.
- **Channel allowlist** `src/specint/sources/youtube_channel_allowlist.json`
  — seeded with a few obviously-good channels (NASA, EU Commission,
  various universities). Attention: this file must explicitly *not*
  be sourced from an adversarial crowdsource to avoid poisoning.
- **CI gate:** `tests/test_sources_youtube.py` must **never** make a
  live network call. Fixture under `tests/fixtures/youtube/` for both
  the `search.list` and `videos.list` JSON shapes.
- **Quota budget:** the `cli.py` integration path should expose a
  `--max-search-calls` hard cap, defaulting to 50 (half of daily
  quota), so we never accidentally burn the full quota on a single
  experiment.
