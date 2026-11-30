---
name: x-timeline-to-roadmap
description: "Use when turning an X profile feed into a cited roadmap."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [x-twitter, corpus, roadmap, verification, fxtwitter, mirror]
    related_skills: [x-profile-intel-vetting, shared-security-post-vetting, writeup-intel-digest]
---

# X timeline to roadmap

Operator sends a post that says "collect this account's last N months of tweets and
ask an AI for a roadmap". Deliver two files: the harvested corpus (verifiable) and a
roadmap where every doctrine claim is quoted with a status link, and engineering
advice is clearly separated from what the author actually said.

## When to Use

- A post tells you to mine a profile's timeline and synthesize a plan.
- You need a corpus of one account's posts over a date window with author and date proof.
- You are about to quote someone's thread as their position and need attribution certainty.

Not for a single-post credibility check (`x-profile-intel-vetting`) or a repo verdict
(`shared-security-post-vetting`).

## Retrieval ladder (2026 reality)

1. Single status: `curl -sL https://api.fxtwitter.com/status/<id>`. Strip `?s=` and `?a=`.
2. Profile metadata: `curl -sL https://api.fxtwitter.com/<handle>`.
3. Timeline enumeration: `https://x.latent.space/<handle>` renders 20-40 items with ISO
dates and an `[Older results](...?cursor=...)` link. Walk the cursor chain.
4. Rate limits are per IP and aggressive ("Reader temporarily unavailable (rate_limit)",
HTTP 429 from origin). `web_extract` uses a different egress and often works when the
local browser is blocked. Pace 5-15s between pages, retry once with a cache-buster
query, and accept partial coverage over a rate-limit ban.
5. Dead ends: nitter.net returns the project shutdown notice (X C&D, Oct 2026),
xcancel 451, most nitter hosts 403 or Anubis challenge. Do not burn calls there.
6. The local browser tool cannot reach x.com on this host (403 proxy page) while
curl and the APIs work. Do not conclude the account is private.

## Author verification is not optional

Two traps make a naive corpus wrong:

1. `https://api.fxtwitter.com/<handle>/status/<id>` **ignores the handle** and returns
the tweet of whoever owns the id. So `/_jensec/status/X` happily returns a tweet by
`@0xAsm0d3us`. ALWAYS read `tweet.author.screen_name` from the response and filter.
2. A profile mirror timeline mixes the account's own posts with posts it replied to,
quoted, or was mentioned in. Anchor only on `[](https://<mirror>/<handle>/status/<id>)`
(his own status path), then still confirm via fxtwitter.

Concrete failure this caught: three widely shared "harness engineering" quotes were
attributed to the subject but belong to `@0xAsm0d3us`, `@dabit3` and `@0xw2w`. He had
only replied to them. Publishing those as his doctrine would have been a fabricated
quote.

## Procedure

1. Write candidate ids to a file while walking pages; append each page's structured
extraction to disk so a timeout does not lose progress.
2. Batch-fetch every id once with curl into `tweets/<id>.json`, then filter in Python by
`author == handle` and `created_timestamp` inside the window. Snowflake dates:
`(id >> 22) + 1288834974657` ms.
3. Emit the corpus as markdown grouped by month, each line: date, id, link, views, text.
State the count and the window at the top. This file is the audit trail.
4. In the roadmap, put every doctrine claim as a blockquote followed by its status link
in the form `> ("[date](url)")` so a script can re-verify it later.
5. Separate three layers explicitly: (a) what he said, quoted; (b) what the numbers
derive to, recomputed; (c) engineering plan, which is yours, not his.
6. Flag model-version drift. Names in the quotes move (GLM 5.3 to 5.4 in weeks), so the
durable part is the role pattern, not the version string.
7. Deliver corpus plus roadmap with `MEDIA:` lines, then numbered next-step options.

## Self-audit the roadmap after writing it

Write a script that, for every blockquote+link pair:

- refetches the status, asserts author == handle, asserts date == the date printed in
the label,
- checks the quote is a real substring (normalize curly quotes, lowercase, collapse spaces)
  and otherwise report token overlap,
- recomputes every derived number (pay rate, duplicate rate, cost per finding) from the
  primary figures,
- re-checks every repo it cites with `gh api repos/<org>/<repo> --jq '{stars,license,pushed_at}'`,
- re-verifies the misattribution corrections against the real authors.

Run it, fix what it finds, then ship the audit table as a second file. In the last run it
caught one the human eye did not: a typo'd handle in the corrections section.

## Pitfalls

- `created_at` from fxtwitter omits the year (`"Fri Nov 27 19:38:52 +0000 2026"` is fine,
  but some paths return no year). Prefer `created_timestamp` and `time.gmtime`.
- `web_extract` sometimes returns a "lite" render: same profile header, items collapsed
  to `...`, ~2-4KB. Treat pages under ~8KB without the date-link pattern as failed; retry
  with a cache-buster instead of parsing them.
- A mirror's `Older results` link is the only way back in time. Save the chain; when a
  page 429s mid-walk you can resume from the last good cursor.
- Do not present the harvested fragment set as a full architecture spec. Security accounts
  post claims, not designs. Say which parts are his words and which are your build plan.
- Recompute claimed economics from the author's own numbers and label them as author claims,
  not platform-verified payouts. No public report ID means no independent confirmation.
- Keep the corpus and the roadmap as separate files so a reader can re-run the analysis
  without trusting your summary.
- No em-dashes and no CJK leakage in Indonesian deliverables: scan before delivering.
