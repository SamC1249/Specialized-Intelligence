# TMK+PDQF and vPDQ — video perceptual hashing for dedup

**Primary sources:**
- Facebook / ThreatExchange, "The TMK+PDQF Video-Hashing Algorithm"
  (`facebook/ThreatExchange/hashing/hashing.pdf`).
- Krawetz / FAIR: TMK (Temporal Match Kernel).
- `facebook/ThreatExchange/python-threatexchange/threatexchange/extensions/vpdq/`
  — vPDQ (video-PDQ, frame-level).
- Benchmark: Tech Coalition, "PHVSpec: A Benchmark-based Analysis of
  Perceptual Hash Systems for Videos" (2024).
- Independent review: arXiv 1912.07745 (Farrand et al., 2019).

## TMK+PDQF in one paragraph

Compute a 16×16 **floating-point** DCT hash (PDQF) per frame. Collapse
the time-series of frame hashes into a **Temporal Match Kernel** —
Fourier weights over the whole video. Output is a **256 KB fixed-size
hash**, of which the first 1 KB (Level-1) is FAISS-indexable via
cosine similarity, and the rest (Level-2) is used only when Level-1
clears a threshold.

**Thresholds (Facebook-recommended):** Level-1 ≥ 0.7, Level-2 ≥ 0.7.

### Match performance

- **Strong on:** bit-rate changes, format changes (MP4↔WebM), resolution
  rescales, minor watermark/overlay additions, ±5 s of
  header/trailer edits.
- **Weak on:** hard cropping (>20 % removed), heavy logo overlays,
  picture-in-picture, scene-insertion into longer videos.
- **Unsuitable for:** adversarial attacks, embedded-clip detection in
  long-form videos (use vPDQ for that).

### Compute cost

- Hashing is roughly **30× real-time** on CPU per the official docs
  — i.e. ~30 s to hash a 1 s clip at 1 fps. Realistic for stage-2
  "we already like this clip" refinement; **not** for raw CC-scale
  intake.

## vPDQ in one paragraph

Hash each frame with plain **PDQ** (256-bit binary). Store a list of
PDQ hashes per video. For matching, index each frame's PDQ in FAISS
and require a **bidirectional matched-frame percentage** above a
threshold (usually both query-coverage and candidate-coverage ≥ 40 %).

Useful for sub-sequence detection (find a 10 s clip inside a 60 min
video), which is exactly the case WDC + Common Crawl will produce
when a cooking channel re-uploads a 10 s recipe snippet inside a 20
min compilation.

## Why we care today

Our current `compare/harness.py` reports `n_records` as if each was a
unique video. In practice:

- A famous dish like carbonara will appear verbatim on Wikimedia
  Commons, several PeerTube instances, and dozens of recipe sites.
  Without dedup, `total_duration_s` **overstates the usable corpus**
  by potentially 2–5× on the most popular queries.
- Our `_score_license` component is essentially a vote: dedup should
  use `max(license_confidence)` across duplicates, so that a CC-BY
  mirror upgrades an UNKNOWN primary and vice versa.

## Implementation leverage

- **Plan item 3 (Cross-source dedup):** implement a two-tier design:
  - **Tier 1 (fingerprint):** `(normalized_title_slug, duration_bucket_5s)`.
    Pure Python, metadata-only, works at CC scale. This is the
    default — it is what will actually run in CI.
  - **Tier 2 (vPDQ-like):** only for the top-k records our scorer
    already likes. Requires decoding frames, so *not* in the metadata
    scorer. Document the integration point in `src/specint/dedup.py`
    even if we don't wire it up this PR.
- **Confidence combination rule:** on a dedup collision, keep the
  record with the highest license confidence (prefer `meta_tag`
  location over `a_tag`), promote the merged record's `license` to
  the strongest *verified* label among the group, and union
  `keywords` / `author` fields for attribution purposes.
- **Dedup in reports:** `BenchmarkResult` needs a new field
  `n_unique_after_dedup` so our baselines don't lie about hours.
  Update `db_structured.md` accordingly.
- **CI hook:** add a `tests/test_dedup.py` with a hand-crafted fixture
  where two records differ by `.mp4` vs `.webm` extension, resolution,
  and 2 s of trailer; the tier-1 fingerprint must collapse them.
