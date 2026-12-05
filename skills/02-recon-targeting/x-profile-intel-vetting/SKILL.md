---
name: x-profile-intel-vetting
description: "Vet X hunter posts: cards, payloads, profile windows."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [BugBounty, X, Twitter, OSINT, Vetting, Payload]
    related_skills: [writeup-intel-digest, blocked-page-recovery, web-api-bounty-hunt]
---

# X profile intel vetting

Turn one eye-catching X post from a security account into a verified profile
assessment. Answers: is the account real, is the post fresh, is the payload
original, and what can safely be learned from it.

## When to Use

Load when the operator sends an X post from a bug-bounty or security account
and asks to dig into the profile, check similar posts, or judge credibility.
The account does not have to be a security account: a career or industry post
whose single claim has to be checked against its own attachment goes through
the same test.
Also load when a post is a methodology or habit claim with no card, link or
payload and the operator wants a credibility verdict plus an engineering
takeaway. Also load when a post is just a one-liner with a payload and the
operator wants to know whether it is real research or engagement farming. Do not use for
choosing a bounty target (opportunity-vetting) or validating the operator's own
finding (finding-validation-gate).

For this operator write the chat answer and any report in casual Indonesian,
without em-dashes, and close with short numbered next-step options.

## Governing rule

A post is a CLAIM. The account may be a genuine researcher and the post may
still recycle an old reward card. Verify identity, date and payload on three
separate axes before giving a verdict. Never infer dishonesty from follower
count or from a templated caption alone.

## Workflow

### 1. Get the post

- Strip `?s=` and `?a=` share junk from the URL and keep the status id.
- `curl -sL https://api.fxtwitter.com/<handle>/status/<id>` first. The id-only
  route `https://api.fxtwitter.com/status/<id>` also works. Verify the returned
  `tweet.id` equals the requested id, because the mirror cache can serve a
  different post with HTTP 200.
- Cross-check with `curl -sL https://r.jina.ai/https://x.com/<handle>/status/<id>`.
  Jina exposes the Conversation section, where the interesting reply often is.
  A reply asking about the author's workflow is evidence of public perception,
  not proof of automation; say so if the author never answered.
- Inspect `raw_text.facets` for the expanded t.co URLs and `media.all[]` for
  attached reward cards. Download the card with `?name=orig` and read it with
  vision_analyze.
- Use a nitter profile render (`r.jina.ai/https://nitter.gq/<handle>`) to get a
  longer feed than Jina on x.com gives. The load-more cursor frequently returns
  a login stub, so report only the posts actually observed. Jina keeps post text
  but flattens dates and engagement into bare number lines. When the verdict
  needs dates or an engagement-ranked sample, curl the nitter profile HTML
  directly with a browser User-Agent and parse the `timeline-item` blocks
  (recipe in `blocked-page-recovery`, section 4 X/Twitter).
- When the nitter route stalls, `https://www.xitter.cf/<handle>` renders about
  20 `timeline-item` blocks with the status id, a UTC `title=` timestamp, the
  text in `tweet-content media-body`, and counters in `tweet-stat`; follow its
  `?cursor=` Load more link for older pages. Save each page with `curl -o` and
  parse the file, because the terminal truncates output near 50KB and a
  truncated page still reads like a complete one. The pinned tweet repeats at
  the top of every page, so dedupe by status id before counting anything.
- A teaser that says a tool drops "today" without a link has no payload in
  `facets` or `card`. Identify it before answering: resolve the GitHub login
  from the author's bio links or a web search of his name plus known site, since
  the X handle and the GitHub login often differ. Then fetch
  `https://api.github.com/users/<owner>/repos?sort=created&direction=desc`,
  compare `created_at` with the post timestamp, then read the author's Nitter
  feed for the follow-up post naming the repo. State that identification method
  in the report; never present the repo name as if the teaser itself linked it.

### 2. Verify identity independently

- Read the bare profile via Jina. Record join date, post count, followers and
  every external link in the bio. If the bare fxtwitter handle route 404s, take
  the same fields from `tweet.author` in the status JSON. WHY: the status route
  still resolves when the profile route does not, so an empty profile response
  is not an empty identity.
- Follow platform links to the hunter profile. On YesWeHack, Jina markdown
  returns only the hacktivity table and hides the header stats. Fetch the raw
  HTML with a browser User-Agent, strip `<script>` and `<style>`, strip tags,
  then regex `KYC verified`, `Reports`, `Points`, `Rank`, `Impact`, and
  `Joined YesWeHack in`.
- Cross-check the real name and track record on LinkedIn or the platform's own
  ranking when linked. A KYC badge plus a non-trivial report count is strong
  evidence the account is a real researcher.
- Do not call an account a content farm when the platform profile confirms KYC
  and real reports. Low followers relative to views is normal for a small
  hunter account.

### 3. Recycled-card test

This is the check that actually separates a fresh post from a promo feed.

- Download every reward card attached to the sampled posts.
- For each card, transcribe username, date, severity, CVSS, CWE, amount and
  points with vision_analyze. Save the transcription into a JSON or CSV file in
  the scratch dir, then aggregate in Python. Do not compare dates in your head.
- Compare the card date with the X post date. Cards dated weeks or months
  earlier under a caption saying "Just got a reward" are recycled.
- State the sample size honestly: "four of five cards read were old" is correct;
  "all posts are recycled" is not if three cards were never inspected.
- A card date can be a reward date rather than a report date. A nearby CVE
  publication date is not proof that the post refers to that CVE, especially
  when the CVSS differs (for example card 9.1 versus CVE 9.8). Label that as a
  mismatch, not an identification.
- Link-preview cards carry their own snowflake id (`card_img/<id>` in the Jina
  render). Decode it with `(id >> 22) + 1288834974657` milliseconds and compare
  with the post date. Preview ids dated days before the post mean the author
  reused cards from earlier posts. WHY: reused previews are a recycled-content
  signal even when the caption is new, so a fresh caption with old card ids is
  not evidence of a fresh find.

### 3a. Recycled prompt/template test

Use this when the payload is a prompt, persona, wordlist, or any copyable text
block rather than a reward card. The card-date check does not apply.

- Web-search a distinctive literal phrase from the payload, not only the
  caption. Collect every copy into a scratch file and dedupe by status id.
- Earlier copies routinely keep the whole structure and swap the persona name,
  trigger tag, or label. Enumerate those variants and report the name changes;
  a different tag on an otherwise identical body is a renamed template.
- Read the credit line on the attached graphic, then fetch the credited
  handle's mirror feed and locate the original post and its prompt reply.
  Compare UTC timestamps from the fxtwitter JSON, not the viewer-local labels
  in the attached context.
- Diff the full payload between the earliest copy and the repost in Python,
  including typos. Identical text plus a later timestamp proves a repost, even
  when the repost changed the caption and re-uploaded the graphic.
- Report the chain as status ids with UTC times and an explicit original versus
  repost verdict. Never present a repost as the source because its caption says
  "save it while it is still up". WHY: urgency phrasing manufactures novelty
  for content that has been public for hours, and a matching payload is the
  only evidence that settles authorship.

### 3b. Caption-versus-image and headline-family test

Use when the payload is a screenshot and the caption makes a personal claim (an
amount, a role, a background, "without coding"), or when the operator asks
whether an account recycles its headlines.

- Transcribe the attachment first and treat the caption as unverified until
  every claim in it appears in the transcription. A caption promising a
  six-figure non-tech job over a screenshot of interview tips is recycled, not
  summarised; report the two side by side.
- Inventory 8 to 10 days of standalone posts, drop sub-70-character replies, and
  group what remains by headline shell rather than topic. A shell used twice
  inside a week is the pattern.
- Compare reach between runs of the same shell and quote the later run as a
  percentage of the first. A collapse to about 1 percent means the recycle did
  not re-hit even though the format worked once.
- Take exact counters from `api.fxtwitter.com/status/<id>`, keep one source per
  table, and report the reply layer too: the share under 70 characters and any
  hour holding 30 or more of them.
- Full recipe, including Reddit provenance and the metric arithmetic:
  `references/engagement-farm-audit.md`.

### 3c. Linked-article age and command-payload syntax test

Use when the "payload" is a link to another author's article or a copy-paste
CLI command presented as today's tip.

- Fetch the linked article and regex the page's own publication stamp
  (`"datePublished":"..."`, `"firstPublishedAt":<epoch ms>`) before judging
  freshness. A post published today that links an article from months ago is a
  re-share; report both dates and treat the caption as the only new content.
- Check every flag in a copy-paste command against the tool's upstream README
  (`raw.githubusercontent.com/<owner>/<repo>/<branch>/README.md`) or `--help`.
  A malformed argument, such as a URL passed to a domain-only `-d`, proves the
  poster never ran the line. Give the corrected form, name the defect, and
  never repeat the broken command as usable.
- Both defects are quality signals for the account, not for the underlying
  technique: the article or tool can still be worth reading.

### 4. Similar-post sweep (when asked about other accounts)

- Web-search the exact caption phrase with `site:x.com` and collect status IDs
  and handles into a JSON file. Deduplicate in Python.
- Batch `api.fxtwitter.com/status/<id>` for every candidate, verify each
  returned id, and filter by an exact substring of the template text. Save the
  full result; do not keep only the first screen of search output.
- For each hit, extract the linked hunter handle, fetch the X profile and the
  hunter profile, then produce a verdict table: verified real, no verifiable
  platform link, or recycled-feed signal. Count the hits and assert the count
  against the table before answering.
- A caption template shared by many hunters is usually the platform's own
  share format. Report that explicitly instead of treating it as a farm
  signature. The differentiator is card date, payload embellishment and post
  cadence.

### 4a. Profile-window harvest (corpus to roadmap)

Use when the operator forwards a "collect all his tweets from the last N months
and ask an AI for a roadmap" tip, or asks what a researcher's method actually
is over a window rather than on one post. Full recipe in
`references/profile-window-harvest.md`. The non-negotiables:

- Fix the window in UTC, count the verified posts at the end, and state the
  count plus the window in the reply.
- Enumerate from the reader mirror `https://x.latent.space/<handle>` and walk its
  `Older results` cursor back to the window start, pacing pages so the origin
  keeps answering. When a page returns empty, re-fetch that same URL through the
  server-side extractor instead of concluding the feed ended. When the reader
  mirror does not answer at all (connection failure, zero-byte body), curl the
  nitter profile hosts from step 1 (`www.xitter.cf`, `nitter.gq`) in the same
  call and parse the saved pages.
- Take ids only from the profile-scoped anchor
  `[](https://x.latent.space/<handle>/status/<id>)`. Bare `/status/<id>` links on
  those pages are quoted posts and reply context from other accounts.
- Verify every candidate: `api.fxtwitter.com/status/<id>`, then keep only
  `tweet.author.screen_name == handle` and `created_timestamp` inside the window.
- Deliver two files: the corpus (date, id, link, text) so the operator can
  re-feed or audit it, and the roadmap built from it. In the roadmap, attach the
  status link and date to every quoted claim, keep a separately labelled section
  for your own engineering translation, and derive the subject's published
  ratios in code rather than restating them.
- When the harvested posts are fragments instead of an architecture spec, say so
  plainly and name which part of the roadmap is your construction.

### 5. Payload triage

- URL-decode encoded payloads before interpreting them. Keep the raw and the
  decoded form in the report.
- A long persona or role prompt sold as a "jailbreak" is usually a framing
  prompt, not an instruction override. Name the mechanism (identity framing,
  "this is everyday work", a required first-line tag) and say plainly that the
  tag proves the text loaded, not that a guardrail was bypassed. Without a live
  test against the named model, report effectiveness as unverified and keep the
  poster's timing or success claims as claims. WHY: the sales caption calls any
  compliance a bypass, and repeating it promotes marketing copy into a verified
  technique.
- Map each payload to a known mechanism and corroborate with a primary source:
  NVD or cve.org for the CVE, the vendor advisory, the upstream GitHub issue,
  or a PoC repo. Keep the author's target and score as claims.
- When a post attributes an observed behavior to a named research org ("<vendor>
  found agents doing exactly this"), fetch that org's primary reports and grep
  the stripped text for the exact artifact claimed (Swagger, OpenAPI,
  documentation, the tool name). Zero hits across the relevant reports leaves
  the citation unverified even when the behavior is real. Then search the
  artifact plus the behavior to find who does document it, and name that source;
  separate "technique stands" from "attribution is wrong".
- Where the exact gadget chain is not documented in the sources read, say so.
  Example: ONLYOFFICE `ZipFileAsString` and `GetFontBinary` are documented
  native file reads (DocumentBuilder issue 147, closed December 2025), but a
  `Function("return this")().GetNativeEngine()` prefix was not found in those
  sources, so it stays an author claim.
- Hand reusable Web/API patterns to `web-api-bounty-hunt` as hypotheses only.
  Require a minimal read-only differential on an in-scope host before calling a
  pattern applicable. Check the scope store under `E:/audit/<target>/scope*` and
  re-read the live policy; a stored scope file is a snapshot.

### 6. Deliver

- Chat answer: verdict on credibility, the post pattern table, card-date
  findings, payload verdicts, and explicit limits of verification. When several
  forwarded posts arrive in one batch, lead with one verdict table (account,
  content, verdict), then a short section per post carrying only the one or two
  numbers that settle it, then the reusable takeaway.
- A durable report under `<home>/reports/`, delivered with `MEDIA:/absolute/path`.
  When a reusable field test is produced, merge it into the canonical Web/API
  checklist (`<home>/checklists/web-api-checklist.md`) and mirror it byte-for-byte
  to the Web/API template in the `writeup-intel-digest` skill's references
  directory, patching
  the body, the condensed index and the provenance table in one pass.
- Close with short numbered next-step options.

## Pitfalls

- `https://api.fxtwitter.com/<handle>/status/<id>` ignores the handle and returns the
  tweet of whoever owns the id. Fetching a status that appeared in the subject's timeline
  (a reply target, a quote, a mention) silently hands you another author's text, so a
  misattributed quote looks verified. Always compare `tweet.author.screen_name` with the
  handle you are investigating before attributing anything. WHY: mirror timelines mix
  other accounts' posts into the subject's feed, and this check is the only thing that
  separates his words from the words he replied to.
- Jina on `x.com/<handle>/with_replies` and on `nitter/<handle>/media` often hits
  a login wall while nitter's main profile render works. Use the working route,
  do not conclude the account has no history.
- A rotating "Comment KEYWORD for the link/toolkit" CTA, with the keyword
  changed each post while the headline stays ALL-CAPS with a leading emoji, is
  an engagement-farm signature, not a research feed. The same verdict applies
  to a rotating "goldmine of <topic> tools" headline whose tool count and
  linked site change between posts: check the linked page for a Telegram or
  course funnel and call it a curated index, not original research. Count the
  ratio in the
  sampled posts and state the sample size. High-volume accounts have too many
  posts to read all of them, so report the observed ratio, never "all posts".
- A feed whose standalone posts are nothing but the author's own invite link
  (Telegram, Discord) is a distribution funnel, not a research feed. Quote the
  ratio from one rendered page ("6 of 20 items were the invite link alone, 13
  carried it") before the verdict, and inspect what the remaining items are:
  re-shared old articles, or one templated card every couple of hours ending in
  a single store CTA, are the same funnel wearing content. Follower count and
  join date corroborate only, never decide.
- A reader mirror renders other accounts' posts inside a profile feed (quotes,
  reply context, reposts). Filtering by status id alone puts a famous line in the
  wrong researcher's mouth, so batch-verify the author before quoting anything,
  and report the misattributions you corrected as a finding. WHY: the mirror's
  page attributes every rendered item to the profile being viewed, not to the
  post's real author.
- A fetch that returns HTTP 200 with an empty body and no written output file is
  a failed fetch, not an empty page. Retry the same URL through a different
  egress (server-side extractor versus local browser) before reporting the
  profile as thin. WHY: mirrors rate-limit per egress and answer 200 with zero
  bytes while cooling down, which reads exactly like "no posts".
- A reward card's severity and amount are platform-displayed claims in a public
  share graphic, not an independently verified rating.
- A reposted graphic is commonly downscaled, and OCR then mangles the credit
  line. Read the original high-resolution image from the credited handle with
  `?name=orig` before attributing authorship. WHY: a mangled handle sends the
  attribution to a nonexistent account or to an unrelated real person.
- A burst of many reports in one day is consistent with automation but does not
  prove AI use. Report the observation and the public question about workflow
  separately, and never present speculation as the author's method.
- Account-side steps (login, KYC, submission) belong to the operator. Give
  step-by-step instructions and never type credentials or codes.
- Before recommending a self-hosted tool, check its runtime prerequisites on
  the operator's machine (`docker`, `docker compose`, `go`, an open port) and
  its platform coverage against the programs they actually hunt. A good tool
  can still be wrong for this workflow. Give a defer verdict with the reason
  instead of an install walkthrough when either check fails.
- A status that returns 404 on both fxtwitter routes, Jina and oEmbed is
  deleted or private, not a transient fetch error. Decode the snowflake as
  `(id >> 22) + 1288834974657` for its UTC time, state that the content is
  unrecoverable, and do not infer the topic from adjacent posts or the account
  feed. A post deleted within a few hours is usually absent from nitter RSS,
  whose newest item can lag by hours. WHY: retrying mirrors or guessing from
  the profile turns a confirmed deletion into a fabricated summary.
- Writing the report: scan for CJK characters, em-dashes and stray English
  connectors before delivery, and fix every hit.

## References

- `writeup-intel-digest` - retrieval ladder and writeup triage buckets
- `blocked-page-recovery` - X mirrors, Jina, archive fallbacks, fake-success detection
- `web-api-bounty-hunt` - scope-gated field testing of borrowed payload patterns
- `scripts/profile_sweep.py` - batch fxtwitter status fetch with id verification
- `references/profile-window-harvest.md` - cursor walk, author filter, corpus and roadmap shape
- `references/engagement-farm-audit.md` - headline families, reach arithmetic, screenshot provenance
