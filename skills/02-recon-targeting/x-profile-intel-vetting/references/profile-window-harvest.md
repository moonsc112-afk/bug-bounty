# Profile-window harvest: corpus, then doctrine

Recipe for the request shape "collect this researcher's posts from the last N
months and have an AI turn them into a roadmap". The tip circulates as if the
feed is a spec. Usually it is fragments: doctrine mixed with payout brags,
platform complaints and model-access grumbling. The job is to separate those and
label which layer is which.

## 1. Pin the window

- Write the window in UTC before fetching anything, for example `2026-08-27` to
  `2026-11-28`, and use it as the only filter at the end.
- Decode any bare id you meet: `datetime.fromtimestamp(((int(i) >> 22) + 1288834974657) / 1000, datetime.UTC)`.
- Search engines report a locale-shifted date in the snippet. Never use it as
  the date; it only tells you the post is worth fetching.

## 2. Enumerate the feed

1. `https://x.latent.space/<handle>` renders the profile timeline with ISO
   timestamps and a link at the bottom labelled `Older results`, whose href is
   `?cursor=<opaque>`. That cursor is the pagination handle.
2. Walk it: load the page, collect ids, follow the cursor, repeat until the
   oldest date on a page is older than the window start or no cursor remains.
3. Pace the walk. The origin answers `Reader temporarily unavailable
   (rate_limit)` or HTTP 429 when pushed; several seconds between pages is
   enough, and a retry after a short wait usually succeeds.
4. When a page comes back empty through one egress, send the same URL through
   the other (server-side extractor versus local browser). The extractor and the
   browser hit the mirror from different addresses, so one cooling down does not
   block the other.
5. Fall back to `site:x.com/<handle> <keyword>` searches with several keyword
   sets. They surface ids the cursor walk missed and cost almost nothing.

## 3. Filter to the owner

- The timeline page renders other accounts' posts too: quotes, the posts being
  replied to, reposts. Profile-scoped anchors
  (`[](https://x.latent.space/<handle>/status/<id>)`) mark the owner's own items;
  bare `/status/<id>` links belong to someone else.
- Then confirm over the API, because the anchor is a rendering hint:
  `curl -sL https://api.fxtwitter.com/status/<id>` and keep only records where
  `tweet.author.screen_name == handle` and the timestamp is inside the window.
  The handle segment in `api.fxtwitter.com/<handle>/status/<id>` is ignored, so a
  wrong-handle URL returns 200 with a different author's text.
- Keep the raw JSON per id in a `tweets/` directory so the filter can be re-run
  without refetching.

## 4. Build the corpus file

One markdown file in `Documents/`: window statement, retrieval method, total
count, then `- **YYYY-MM-DD** ([id](status url), N views)` plus the text per post,
grouped by month. The count printed by the generator must equal the count
reported in chat.

## 5. Write the roadmap

Structure that works for this operator:

1. **What it actually says**: the handful of load-bearing claims, each quoted
   with its status link and date. Order them as a doctrine, not chronologically.
2. **Published numbers**: table of the subject's own figures (cost, findings,
   duplicates, known-risk, paid, top bounty) plus ratios you compute in code.
   Ratios are the useful part: a 25% pay rate and 60% duplicate rate reframes the
   whole build plan.
3. **Attribution corrections**: name the famous quotes that are not his and who
   actually wrote them. High value, cheap to produce, impossible to get from a
   summary.
4. **Phased build plan** with an explicit gate per phase, each gate measurable
   (recall, false positives, duplicate rate, resume after kill, requests outside
   allowlist). Quote the subject where a phase exists because he named it.
5. **Metrics table** with target next to the subject's own numbers.
6. **Anti-patterns** drawn from his complaints and from the arithmetic.
7. **Port to the operator's stack** (EVM/Solana) as a short mapping table:
   discovery, exploit depth, monitor, verifier, dedupe, artifact. Hooks the
   doctrine onto tools they already run instead of leaving it web-only.
8. **Sources**: the load-bearing statuses with links.

## 6. Pitfalls

- Verify repo claims before naming a basis library: `gh api repos/<org>/<repo>
  --jq '{full_name,stargazers_count,pushed_at,license:.license.spdx_id}'`. A
  "study these projects" line often names four projects with one renamed repo.
- When a quote you planned to attribute turns out to belong to a different
  account, do not drop the pointer to the underlying project. Keep the reference
  but move it into the attribution section, since the resource is still useful.
- Model names and versions in a window age fast. Say which version the subject
  used, note that it has moved on, and keep the durable part (role assignment,
  methodology) separate from the version.
- Scan the finished files for em-dashes and CJK characters before delivery; this
  operator reads Indonesian and rejects em-dashes.
