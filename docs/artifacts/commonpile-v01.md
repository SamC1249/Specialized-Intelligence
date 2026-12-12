# Common Pile v0.1 — what openness governance looks like at scale

> Announcement: https://blog.eleuther.ai/common-pile/ (June 5, 2025).
> HuggingFace: https://huggingface.co/common-pile .
> Paper: https://huggingface.co/common-pile/common-pile-v01-announcement

## TL;DR

EleutherAI, with partners, shipped an 8 TB corpus of public-domain and
openly-licensed text from 30+ sources, trained Comma v0.1-1T and -2T
(7B params, competitive with Llama 1/2 7B), and documented the
process. The process is what we should imitate.

## Operating principles we should steal verbatim

1. **"Open" means the Open Knowledge Foundation Open Definition** —
 CC-BY, CC-BY-SA, CC0, PD, and other licenses on the Blue Oak
 council permissive list. Our `License` enum already matches this
 standard — keep it in lockstep as new values arrive.
2. **Licenses are hard; rely on metadata from trusted sources and
 manual spot-checks.** Automatic license detection is not reliable
 enough for the standard. Our current fallback — `License.UNKNOWN`
 defaults, never promoted to training — matches this bar.
3. **Explicit rejection of "laundering."** If a corpus's own license
 is open but the underlying works are not (WebVid, HD-VILA-100M, Panda-70M),
 we do not include it. The video-side WebVid takedown and Panda-70M
 class action (see `docs/artifacts/webvid-and-the-lawsuits.md`)
 prove why this matters.
4. **Public-domain claims require evidence, not just a checkbox.**
 The Common Pile notes the CC Public Domain Mark is rare in the
 wild; many PD claims are uploader-asserted. We mirror this by
 routing Internet Archive `licenseurl: *publicdomain*` records
 through a `License.UNKNOWN` fallback when the item's year is after
 1978 (the US "PD by age" boundary) and no other provenance exists.
 Logged as a Coding-Agent follow-up: implement the
 "`publicdomain` + post-1978 => UNKNOWN" rule in
 `src/specint/sources/archive_org.py`.

## Lessons for our comparison harness

- The Common Pile paper reports per-source token counts and quality
 gates separately for raw vs filtered subsets. Our `BenchmarkResult`
 should carry the equivalent for video: not only `n_license_clean`
 but `n_pd_evidence_verified`, with the rule above. Flagged for the
 next plan once `common_crawl` and `archive_org` have been audited
 against the rule on real WARC/API data.
- They released both the *raw Parquet* and the *filtered /
 deduplicated* corpus side-by-side. We should do the same
 operationally: a "stage 0" dump that preserves every raw record
 (including `UNKNOWN`-license ones, with `media_url=None`) and a
 "stage 1" filtered subset that CI publishes, so rejections are
 auditable instead of invisible.

## Not-for-us (explicit)

- Common Pile is text-only; we are video. We borrow their governance
 bar, not their corpus.
