# Extracting `schema.org/VideoObject` from Common Crawl

> Common Crawl formats: https://commoncrawl.org/blog/web-archiving-file-formats-explained
> Walkthrough: https://github.com/commoncrawl/whirlwind-python
> Schema: https://schema.org/VideoObject

## Why we read WARC, not WAT

- **WARC** = full request + response + payload. Contains the HTML we
 need for JSON-LD / Microdata / RDFa.
- **WAT** = parsed headers, links, HTML-head metadata, JSON blobs.
 Lightweight but **does not contain the body** we need for
 JSON-LD `VideoObject` blocks that live inside `<script
 type="application/ld+json">` in `<body>`.
- **WET** = body text only, no HTML, no JSON-LD.

For our pipeline, **WAT is tempting (it is ~1/3 the size and may
contain enough of the `<head>` to see a top-of-page JSON-LD) but
unreliable**. The canonical path is:

1. Query the CDXJ index (SURT-sorted key) for URLs matching recipe /
 cooking hosts.
2. Random-access the WARC record at the CDXJ byte offset via
 `warcio.ArchiveIterator`.
3. Parse the `response` record's HTML payload with `beautifulsoup4 +
 lxml` (we already depend on both).
4. Walk every `<script type="application/ld+json">` block, JSON-parse
 it, follow `@graph` / arrays, select nodes whose `@type` is
 `VideoObject` (or `Recipe` whose `video` field is a `VideoObject`).

Our current `src/specint/sources/common_crawl.py` already does step
3+4 on a *provided* HTML blob; we have not yet wired the WARC-reading
step. Deliverable in `docs/plan-2026-12-12.md` §3.

## Fields we care about, per Schema.org

| Field | Our record field | Trust |
| --- | --- | --- |
| `name` | `title` | high |
| `description` | `description` | high |
| `uploadDate` | `published_at` | high |
| `duration` (ISO 8601) | `duration_s` | high |
| `width`, `height` | `width`, `height` | high |
| `thumbnailUrl` | (future) | medium |
| `contentUrl` | **never trusted for `media_url`** | low |
| `embedUrl` | **never trusted for `media_url`** | low |
| `uploader.name` | `author` | medium |
| `publisher.name` | provenance only | medium |

The `contentUrl` and `embedUrl` are untrusted because: (a) they point
to a third-party CDN the hosting page does not own, and (b) the
hosting page's license governs only the page's own text/markup, not
the embedded video. This is adversarial question Q3 in today's plan,
and it is encoded as `tests/test_policy.py::test_common_crawl_never_emits_media`.

## H4: yield estimate

Hypothesis in `docs/plan-2026-12-12.md` predicts >= 80% of extracted
`VideoObject.contentUrl` hosts live on a different eTLD+1 than their
hosting page. Our fixture (`tests/fixtures/common_crawl/recipe_page.html`)
is one data point confirming the heuristic — `contentUrl` points to a
different domain. We need a 1K-page sample from a real WARC segment
to confirm, flagged as a Coding-Agent follow-up.

## Why this still matters even if we never redistribute the video

Even URL-and-metadata-only records are valuable:

- `recipe_steps` gives us *procedural supervision* — captions aligned
 to actions — which is exactly what cooking-world-models need at
 training time and what distinguishes HowTo100M from unlabeled
 scrape data.
- `duration` and `height` let us pre-rank the candidate pool without
 fetching bytes, feeding the stage-1 scorer.
- Keeping provenance tight means that *if* we later get a direct
 permission from a specific publisher, we already know which records
 correspond to their content.
