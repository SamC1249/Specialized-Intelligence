# WebVid, Panda-70M, and the legal case against "URL-list" datasets

> Primary sources:
> - WebVid repo (retracted): https://github.com/m-bain/webvid
> - Edgepedia WebVid-10M writeup: https://www.edgepedia.org/webvid-10m
> - NeurIPS 2026 poster "Video Generation Research Needs a Legally
>   Sustainable Data Infrastructure": https://neurips.cc/virtual/2026/loc/sydney/poster/139996
> - Guadamuz, "Scanner Darkly", *GRUR International* 73(2): 111–127 (2024).
> - Case 3:25-cv-10287 (N.D. Cal., filed April 2026): class-action
>   complaint naming HD-VILA-100M, HD-VG-130M, and HowTo100M.

## What happened to WebVid-10M

- WebVid-10M was a 10M text-video pair dataset scraped from
 Shutterstock, used to train Make-A-Video (Meta) among others.
- February 2024: Shutterstock issued a cease-and-desist. The
 maintainers removed the URL-and-caption files.
- The maintainers' public statement explicitly says: "YOU CAN STILL
 REPORT RESULTS ON WEBVID FOR BENCHMARKING PURPOSES AND
 NON-COMMERCIAL."
- Status for us: unusable. Any derivative pipeline that depended on
 WebVid URLs now has a dead dependency and a litigation surface.

## The Panda-70M complaint (April 2026)

- Filed as a class action against Apple, Amazon, and OpenAI.
- The complaint's central legal argument: the dataset license covers
 only the index files (CSVs of YouTube IDs + timestamps), not the
 videos themselves. To use any such dataset you must *re-download*
 each clip from YouTube, which (a) copies a copyrighted work, and
 (b) circumvents YouTube's technological access restrictions.
- Each clip retrieval is argued to be a separate copying event and a
 separate DMCA §1201 circumvention event.
- Named datasets: HD-VG-130M, HD-VILA-100M, HowTo100M. Panda-70M is
 the Panda-named derivative referenced in the broader complaint.
- About 73% of major video datasets come from YouTube. If one upstream
 index (HD-VILA-100M) were enjoined, 5+ downstream datasets would
 cascade. [NeurIPS poster]

## Operational rules we adopt as hard invariants

1. **No YouTube media bytes, ever.** We may use the YouTube Data API
 v3 `search.list?videoLicense=creativeCommon` to produce
 URL-and-metadata-only records. We may not call `yt_dlp` or any
 equivalent. Enforced by `tests/test_no_bytes_fetch.py`.
2. **No ingestion of HD-VILA / HD-VG / HowTo100M / Panda-70M / Koala-36M
 / VidGen / LVD / OpenVid URL lists.** Their index files may be
 Apache-2.0 or R-UDA; the underlying videos are not ours to copy.
 Logged as a static-reject keyword set in the no-bytes-fetch test
 (follow-up: block the CSV filenames by name).
3. **A "research-only" or NC license is never promoted to a training
 record.** Our `License` enum already has no `CC_BY_NC`; map
 upstream NC/ND/no-mention to `License.UNKNOWN` or
 `License.RESTRICTED`.
4. **"Research exception" is a UK-flavoured non-answer.**
 Guadamuz's *Scanner Darkly* notes the TDM exception applies to
 non-commercial research only and subsequent commercial reuse of
 the resulting dataset is the loophole the WebVid-to-Make-A-Video
 chain exploited. Our posture: assume no exception applies; rely on
 affirmative permissive licenses only.
5. **Treat "publicly available" as not equivalent to "rights-free".**
 Quoting the European Commission AI-training-content template
 (July 2025, verbatim): listing a dataset as publicly available
 "does not mean that the content at issue is necessarily free of
 rights."

## What this means for the repo today

- `common_crawl` adapter: already correctly marks all extracted
 `VideoObject` records as `License.UNKNOWN` with `media_url=None`.
 Make that a test invariant — done in
 `tests/test_policy.py`.
- Future `youtube_cc` adapter: must be reviewer-audited that it
 never imports `yt_dlp` and that it emits only URL + metadata.
 Static guard: `tests/test_no_bytes_fetch.py` greps `src/` for
 the module name and fails the build if found.
- No future "Panda-like" adapter that resolves a stored video ID to
 a media URL will pass review. We will list the forbidden datasets
 explicitly in `AGENTS.md` once we have the Reviewer-Agent slot
 wired.
