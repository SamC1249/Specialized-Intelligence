# Internet2EgoExo — License-filtered YouTube pipeline

- Source: https://github.com/Memories-ai-labs/Internet2EgoExo
- Authors / org: Memories.ai Labs.
- Year: 2026
- Why we care:
  - Public, working template of a YouTube harvester that is
    license-gated to "reusable (Creative Commons via the YouTube API)".
  - Has a `target_hours` budget parameter — a shape we should borrow
    for our `SourceQuery` so comparisons can be cost-bounded.
  - Pairs language packs with per-query seed terms; validates H5
    (domain abstraction as config).
- How we could implement:
  - Model our `sources/youtube_cc.py` on their flow: `search.list`
    with `videoLicense=creativeCommon`, then verify
    `status.license == "creativeCommon"` via `videos.list`.
  - Lift the `license_filter = reusable` concept into our
    `SourceQuery`: an explicit `redistributable_only: bool` that
    adapters honor so license is a query precondition, not just a
    post-hoc tag.
  - Port the language-pack shape into `domains/<name>.yaml`.
- What it does *not* give us:
  - It still *downloads* media; we are metadata-only, so our YouTube
    adapter must stop at URL + status.
  - No formal license classifier; relies on YouTube's declared
    status, which is a single-source-of-truth risk.
- Follow-ups:
  - Mirror our YouTube adapter against their query packs on a
    non-English seed (Japanese cooking) to measure delta vs our
    current English-only harness.
