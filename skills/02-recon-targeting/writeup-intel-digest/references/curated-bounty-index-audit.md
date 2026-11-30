# Curated bounty-index audit

Use when a shared repo is a markdown table of bounty writeups and the task is
to repair links, replace dead handles, or verify payout claims. Run two layers
in order: link health with content match, then payout evidence. A payout check
on a wrong-article link is meaningless.

## 0. Baseline

- Fetch the README raw and repo metadata with `gh api repos/<org>/<repo>`:
  stars, forks, created, pushed, license, open issues and pull requests, last
  commit. Fetch open issue and PR titles; a link-fix PR may be the best source
  of replacement URLs.
- Parse table rows into a CSV: row number, amount, severity, protocol, article
  URL, whitehat, social links. Count unique article URLs, unique social URLs
  and their overlap; a 147-row table can hold 146 article URLs and 89 social
  URLs.
- Fetch a link-fix PR diff from
  `https://patch-diff.githubusercontent.com/raw/<org>/<repo>/pull/<n>.diff`.
  An unmerged PR is a proposal, not a verified fix. Use it for candidate URLs,
  then verify every candidate's title and body.
- Check the license. No LICENSE and a null API field means default copyright,
  not public domain.

## 1. Link health with content match

- Parallel GET with a browser User-Agent; classify 2xx, 403/405/429 as
  bot-blocked, 404/410 dead, 000 or TLS as manual, and redirects separately.
- Medium 403 and Trust Security 405 are usually bot walls, not dead links.
  Confirm with `web_extract` or Jina before excluding them.
- For every live article, extract the title and first few hundred characters
  and check that the row's protocol name appears. A 200 that serves another
  protocol's writeup is a candidate `content_mismatch`, not proof of a wrong
  link. Confirm on a second surface before changing the URL: search the exact
  title or slug, inspect the canonical redirect, or load the page in a browser
  and search its DOM text. Medium/Jina can return another article from the same
  publication, and a tabbed page can omit the target section. Mark
  `content_mismatch` only when the live URL or a canonical source resolves to
  the other protocol; otherwise fix the extractor and keep the URL. This is how
  wrong slugs and redirected posts are distinguished from reader false
  positives.
- If `web_extract` returns under about 500 characters, treat the body as a
  stub and refetch with `https://r.jina.ai/<url>` or Medium `?format=json`.
  A 95-character fragment can hide the payout amount.
- Verify clean candidates by type: original, new site, Wayback, GitHub. A
  new-site 200 with an empty body is not a replacement; keep the live original.
  A Wayback snapshot must return 200 with the expected title.
- Social handles: `https://api.fxtwitter.com/<handle>` for a profile and
  `.../<handle>/status/<id>` for a post. A 404 can be transient: recheck the
  same URL three times sequentially with a one-to-two second gap. A 200 with a
  matching name or bio wins. If a profile is dead but a status is live, use the
  status author's `screen_name`; also check the GitHub profile's
  `twitter_username` and search the old handle plus the protocol. Apply only a
  verified replacement; a 200 candidate with no bio and no identity link is not
  enough.

## 2. Payout evidence

- Fetch full article text for every row. Use fxtwitter `text` for X posts, raw
  content for GitHub, and `web_extract` or Jina for articles and Wayback.
- Extract currency amounts with context and classify the context:
  - `paid`: paid, payout, awarded, received, sent payment, compensated.
  - `max`: maximum, up to, cap, pool.
  - `claim`: bounty or reward with no paid verb.
  - `negative`: not paid, no bounty, out of scope, known issue, won't fix,
    duplicate, no fix and no pay.
  - `risk`: TVL, at risk, stolen, loss, exploit. Exclude from payout.
- `verified_paid` only when the row amount matches a `paid` candidate within
  rounding (2M versus $2,000,042) and the sentence names payment.
  `amount_matches_claim` is not verified; `max` is a ceiling. Token amounts
  such as BEAN, NOTE, PORT and RAY are token quantities, not USD.
- Not Paid: an explicit negative statement is verified; no statement is
  unverified. A source that says paid while the row says Not Paid is a
  contradiction.
- Repo says paid but the source says unpaid or disputed: use
  `repo_paid_source_unpaid`, not `verified_paid`. A settlement offer or a
  `decision: $50K` is not payment. Follow up on the researcher's wall-of-shame
  repo (commit count and dates), the platform program page and dated news; no
  later update keeps the dispute open rather than silently becoming paid.
- A plausible number between a published minimum and maximum is not evidence.
  If the article states only `min $100K, max $1M`, a row amount of 200K stays
  `amount_unverified`; a current program page may also show a different maximum
  than the historical article.
- Unknown amount: fill the row only when a `paid` or `claim` amount belongs to
  the row's protocol. A large number next to TVL or funds at risk is not a
  bounty.
- A confirmed content mismatch invalidates the payout. The amount belongs to
  the other protocol, so mark the row `content_mismatch`, not verified.

## 3. Deliverables

- Patched README copy with only verified URLs, plus a one-line provenance
  comment when useful.
- Row CSV: one row per table row, with amount_usd, amount_eth, paid_status,
  article_url, article_status and verdict, social_count, social_live,
  social_dead, social_note, row_verdict and note.
- URL CSV: one row per unique URL with role (article, social, intro), row_nos,
  protocols, status, verdict, final_url, original_url and original_status, and
  note. Keep it separate from the row CSV so shared URLs and duplicates stay
  visible.
- Compute the URL-change count from the original and patched rows: compare
  article and social URLs row by row, and report both occurrences and unique
  URLs. Use that computed total in the patched README header and every report.
  WHY: repeated profile URLs make occurrences and unique URLs differ, and a
  manual tally drifts.
- Social handle CSV and payout evidence CSV with `final_verdict` and
  `final_evidence` columns.
- Reports: link audit, payout counts, content mismatches, not-paid verified
  and unverified, and unknown review.
- Sanitize CSV fields: unescape HTML entities, replace em and en dashes with
  `-`, and collapse embedded newlines to spaces. Scan authored reports for
  em-dash and CJK before delivery.

## Pitfalls

- fxtwitter 404 is flaky. A single pass creates false dead profiles.
- A 200 with the wrong article content is worse than a 404. It silently
  validates another protocol's payout, but confirm the live URL before calling
  it a wrong link: Medium/Jina and tabbed pages can serve or omit a different
  article from a correct URL.
- An offer, an award decision or a maximum is not payment. Track disputed rows
  as `repo_paid_source_unpaid` until the source or researcher reports payment.
- A plausible amount between the published min and max is not evidence. Keep
  the row `amount_unverified` when only the range is sourced.
- A short `web_extract` body is not evidence that the amount is absent.
- Protocol-level matching collides for two bugs at one protocol. Match by URL
  slug and verify title and body.
- An unmerged PR is a proposal. Apply only verified URLs.
- Medium and Cloudflare 403 is not dead. Jina or `?format=json` is the
  fallback.
- A repo can have no license. Default copyright applies.
- Article text saying paid is a source claim, not on-chain proof.
