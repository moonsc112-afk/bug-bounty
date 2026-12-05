---
name: opportunity-vetting
description: "Use when vetting shared posts, bounty terms, or liveness."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [research, crypto, airdrop, ambassador, creator-program, hackathon, grants, tier-list, x-twitter]
    related_skills: [blocked-page-recovery, airdrop-agent, promo-deal-verification]
---

# Opportunity Vetting & Tier Lists

The user drops one or more social posts (usually X) aggregating programs —
ambassador openings, creator programs, contests, hackathons, grants, bounties —
and asks which are worth it as a tier list on **newbie-friendliness + payment +
difficulty**, or simply what a shared post says and what its full requirements
are.
Those three are the fixed axes. The deliverable is a *verified* list: every
entry checked against its primary source, deduped, tiered, delivered both in
chat and as a durable file. Reposting the aggregator's reward figures without
verification is the failure mode this task exists to prevent.

## When to Use

Load when the user shares one or more links/posts (X, Telegram, newsletters)
that announce or aggregate earning opportunities — ambassador/creator
programs, contests, hackathons, grants/RFPs, bounties, quests — and asks which
are worth it, for a "tier list", for a checked/deduped version, or just to
open the details and read the full requirements ("cek isinya", "buka syarat
lengkapnya"). When the user drops bounty announcement links with no question
at all, that is still this task: verify each announcement against its primary
policy and give a per-program verdict plus numbered next steps, not a request
for clarification. Program announcements belong here even without an explicit
ask; writeup and technique links with no ask belong in `writeup-intel-digest`.
Also load for the follow-up "is this project still alive"
("masih hidup tidak") on a bounty already vetted: a liveness audit decides
whether the hunt is worth starting. A single bounty announcement pointing at a repo doc is in scope. Do NOT load for driving the `aa` CLI
itself (use `airdrop-agent`) or for recovering a single blocked page (use
`blocked-page-recovery`). A free NFT mint or claim page where the ask is wallet
eligibility or whether it is safe to connect is not a program listing: use
`mint-claim-vetting`. A job-board or career-advice thread (where to apply,
salary and equity tips) announces no program: route it to
`promo-deal-verification` and its job-board section, because a board's apply
link is not a bounty scope. A forwarded "N free courses / certificates for your
CV" post does not announce paid opportunities; route it to
`promo-deal-verification` and its
`promo-deal-verification: references/free-course-and-certificate-lists.md`, where the audit axis is
credential-free versus course-only versus paid certificate.

## Procedure

1. **Fetch the source posts** via the X mirror
   (`https://api.fxtwitter.com/<user>/status/<id>` — full text, expanded URLs,
   follower/engagement counts; screen name optional). Never fight x.com
   directly. Batch all posts in one execute_code/urllib loop and save the raw
   JSON to scratch so later rounds re-read instead of re-fetching. When the
   post attaches a link card, `tweet.card.url` already carries the full form
   or program URL, which is the t.co expansion needed. Fallbacks:
   blocked-page-recovery section 4. If the deep-dive post never names its
   target, read `tweet.quote` first: a quoted list post by the SAME author
   carries candidate names and links. Match by the figures in the post, then
   verify the target's own page; never treat the quote as the target's terms.
1b. **When a shared post promotes a tool/repo instead of an opportunity, give
   a tool verdict, not a tier list.** If the post also claims personal earnings,
   run the author-template check FIRST, before verifying any repo: Jina-read the
   bare profile (`r.jina.ai/https://x.com/<handle>`) and scan the last handful of
   posts for the same headline shell with a different money figure and item
   count. A rotating "$XK in N repos" across consecutive days is the verdict by
   itself; confirm the sibling posts via the mirror for exact dates and views,
   then lead with that evidence. Verify any named model or product against its
   primary docs before calling the claim fabricated, a future-dated name can be
   genuine.   Clone into scratch and verify the
   headline claim against the code: count real registry/tool entries rather
   than README badges, run the repo's own test suite in an environment where
   its paths resolve, and scan network-facing code for hardcoded secrets or
   phone-home calls.
   When a live demo needs an API key the user has not supplied, do not stop at
   "cannot verify" and do not claim a live test: prove endpoint reachability
   with a deliberately invalid key (a structured auth error means the endpoint
   is alive), then exercise the real parsing and writing code by
   monkeypatching its HTTP call with canned provider responses. Report the
   authenticated call as untested. Install into a scratch venv and invoke the
   script directly rather than running a setup.sh that hardcodes
   `~/.claude/skills` and a POSIX `.venv/bin/python` path; on Windows the
   interpreter is `.venv/Scripts/python.exe`. Expect a proxy-cloning tool to
   write only the resolved implementation source, never the proxy's own file,
   and derive expected rewritten import paths from the destination file's
   directory instead of guessing how many `../` levels to use. When mocking an
   Etherscan V2 `getsourcecode` response, wrap the serialized standard-json
   object in exactly ONE extra brace pair: two extra pairs send the parser
   down the monolithic-splitting path and silently yield one file instead of
   the full source map.
   For account-wide numeric claims ("N repos, +X stars"),
   enumerate with `gh api "users/<org>/repos?per_page=100&type=owner" --paginate`
   and sum stars in Python; never repeat the post's totals unverified. Sample
   the READMEs: a short file that is mostly external links is an INDEX, not
   self-contained documentation, so say the value is the links and extract
   them into a durable file. State plainly when the collection has zero items
   in the user's actual stack (e.g. no EVM/Solana content for a contract hunter).
   Skip oversized asset-heavy repos from a bulk clone, name the size, and offer
   cloud offload instead of filling local disk. For a heavy build or test
   suite, start with a cheap manifest parse and one named test; if a foreground
   compile is killed by the timeout, relaunch it as a background process with a
   log and report it as pending rather than claiming a pass or fail. Answer the user's real question
   first (do I need this for my stack?), then the evidence, then numbered
   next-step options. State directly when the answer is no; do not pad the
   verdict with generic praise.
1c. **Signed agent-app stores and local MCP apps: verify the release, then
   read the manifest before install.** When a post tells the operator to
   install an "app store" or a local MCP app (AgentHub and similar), check the
   publisher (org age, site to X to GitHub cross-links), hash the exact tag
   twice (tag archive vs API tarball, each against the document that pins it),
   and read `agenthub.json` `permissions` before running anything. A local page
   must bind 127.0.0.1; enumerate outbound hosts and expect only GitHub, npm, a
   vulnerability feed and the app's own relay. A Keys page aggregates wallets,
   so use a fresh testnet wallet and enter the passphrase only on the local
   page. When the app is tied to a contest, separate the README mechanics from
   the post's prizes: if the post says "full info soon", scoring, deadline and
   leaderboard are unpublished, and a manual allowlist queue's real approvals
   (not automated test closures) decide whether entry is even possible.
   Recipe: `references/agent-app-store-vetting.md`.
2. **Dedupe across posts first.** Aggregator lists recycle the same programs
   across accounts; build the unique set and state "N program unik" up front.
3. **Primary-source verification** moved to `references/procedure-step3-verification.md`; load it before ranking anything.

4. **Rank on the three axes:**
   - **Newbie**: OK open (form / one piece of content) · GATE (KYC, follower
     count, country priority, platform score e.g. Sorsa, cost to produce the
     required entry sample) · NO KOL-only / 2K+ followers.
   - **Payment**: USD/stablecoin from a credible payer (the platform itself,
     Superteam) beats project token / hashrate / points (mark *spekulatif*)
     beats no figure stated. A random-draw slot inside a paid pool is a
     lottery, not a ranking: expected value is slots divided by eligible
     entries times the prize, and the entry count is usually login-gated, so
     quote the assumption range instead of presenting the top prize as the
     expected outcome. For reviewed research grants, "up to $X in API
     credits" is a ceiling in model usage, not cash and not an award: quote the
     token estimate, the review-determined amount, and the login and academic
     profile gates, and value it against the user's actual workload.
   - **Difficulty**: mudah = one action · sedang = routine content or product
     use · sulit = audience / referral / trading-volume performance.
   A registration form that never asks for experience is not an open gate.
   When the terms say applications are accepted at the organizer's discretion
   on experience, the required GitHub or profile handle is that evidence
   channel, so audit the operator's own public profile (`gh api
   users/<handle>/repos`, languages, stars, account age) and compare it with
   the event's domain before quoting odds. A fresh account with no repos in
   that domain is a GATE: say plainly that the lane mismatch, not effort, is
   the constraint.
5. **Group into S / A / B / C** from the axes — S = a real shot for a small
   account *and* credible pay. KOL-only entries go to C, never silently
   dropped. Sanity-check the unique count before presenting.
5b. **When the ask is whether the project is still alive, run the liveness
    audit** (recipe: `references/bounty-program-verification.md`): date the
    last human maintainer commit, merge and comment; separate those from bot
    pushes, scheduled CI and external hunter PRs; check the org's other repos
    and the project's site/social last-post dates; and verify deployment
    claims read-only on chain. Lead with the liveness verdict, then the
    evidence. Concrete protocol probes: current block timestamp versus today;
    keeper or last-processed index versus the current epoch index (lag 0 means
    the engine is alive); a live quote or read on the main entrypoint; token
    supply delta over several days; pool reserves and price versus the earlier
    snapshot; program page status and last-updated line. Prefer these to wide
    log-range scans, which public RPCs rate-limit; if logs return 429, report
    activity from supply and reserve deltas and say the log count was not
    measured.    An open bounty with no maintainer answering is not a payable
    opportunity. When the live product is a single-page app, the state that
    proves it is running sits behind its own JSON API: grep the served bundle
    for the API host and the `/api` path literals, then read the endpoints
    (recipe: `references/bounty-program-verification.md` -> Live product state
    behind a single-page app). Confirm any reported chain height against a
    second, independent explorer before treating the project's own dashboard as
    fact.
    When asked to be notified when a bounty starts, read `status` and
    `timeframe.start` from the platform page or its list API FIRST and answer
    immediately if it is already live; install a monitor only for a genuinely
    pending program. Why: a standing reminder on an already-open program delays
    information the operator wanted now. Cantina's status payload field map is
    in `bugbounty-target-selection` → `bugbounty-target-selection: references/program-recon-and-fork-tests.md`.
    When the operator asks to watch for a scope or reporting-channel change
    instead of a program start, a stale policy is a valid watch target: install
    a deterministic monitor rather than hand-checking. Keep the watch script
    under `~/AppData/Local/hermes/scripts/` and pass only its filename to
    `cronjob_manage` `monitor`, because an absolute path is rejected. Emit stable,
    timestamp-free lines so unchanged output suppresses the agent run, treat the
    first tick as baseline, and put the baseline facts in the job prompt so the
    diff has meaning. Why: the scheduler resolves script paths relative to its
    scripts directory and wakes the agent only when the monitored bytes change.
    When a monitor-driven cron run fails because its model is no longer
    available, do not keep retrying the model: convert the job to `no_agent=true`
    with `script=<filename>` and clear `monitor`. Make the script fetch the
    source itself, keep a small state file beside it, and print a line ONLY on a
    transition (for example `merged=false` to `merged=true`), never on an
    unchanged poll; for several watched ids keep one state line per id and emit
    one alert per transition. Write the baseline state file before creating the
    job so the first tick stays silent, and prove the transition logic by
    calling the script's `evaluate()` with fake data and a temporary state path,
    leaving the real state untouched. Make the script swallow transient fetch
    failures: retry a few times, then exit 0 with no stdout when all attempts
    fail. Why: no_agent needs no model and delivers nothing on empty stdout, so
    the watchdog survives model changes without spamming the operator, while a
    traceback or non-zero exit turns every network blip into an error notice.
    For a fast pre-hunt screen before committing to the full audit, use the
    TVL and page-freshness recipe in
    `references/bounty-program-verification.md` → Target screening.
5c. **When asked to check or recheck your own earlier report, run a claim-diff,
    not a fresh audit.** Locate the artifact first: search conversation history
    for the topic, then search artifact filenames in Downloads, Telegram
    Desktop, Documents and `E:/audit` using near-spellings of the name the user
    gave, because a report label can live only in a filename or PDF body and
    message search then returns zero hits. Read the report, list each factual
    claim with its snapshot date, re-fetch every primary page it cites, and
    answer with the deltas plus a short "still valid" line.    Repeat the report's
    own disclaimer when it says it held ideas or verification rather than a
    proven bug. If two different near-miss labels both produce artifacts, do
    not commit to the first one: list both candidate targets and ask the
    operator which report they mean before writing the check. Close with
    numbered options for updating the document or starting the audit.
6. **Risk notes in every output**: for ambassador, creator and airdrop-style
   opportunities, anything requiring a deposit = walk away (legit programs say
   "no deposit"), but established bug-bounty platforms such as Cantina, Sherlock
   and Immunefi routinely charge a submission deposit, so read the platform's
   own rules before calling a deposit a red flag; token-denominated rewards
   flagged;
   card/KYC products often exclude Indonesia and don't publish country
   lists → "cek eligibility dulu"; for self-hosted programs the real country
   list often lives only in the main-site Terms of Use, never in the bounty
   policy page, so treat a post's list as partial until the ToS confirms it
   (recipe: `references/bounty-program-verification.md` → Self-hosted bounties:
   eligibility lives on the main site); a sub-campaign inside an aggregator entry
   may already be closed — grep the source page for deadline/status markers.
6b. **When a follow-up asks whether the operator already has qualifying work, audit local media before recommending creation from scratch.** Enumerate candidate files in likely directories with a date cut matching the rules' eligibility date, for example `find <dirs> -type f -newermt <YYYY-MM-DD> -printf ...`, filtering to the relevant media/project extensions. Run `ffprobe` on each for duration, codec and resolution. For visual qualification, extract ONE mid-point frame per file with ffmpeg and tile them into a single contact sheet (`xstack=inputs=N`), then run ONE `vision_analyze` on that sheet. This turns N image calls into one and makes "variations of one scene" versus "distinct story scenes" visible at a glance. Label mtime as generation/download date, not proof of completion date. A pile of short single-scene clips is material, not a complete work: state the editing still required for the track's complete-work rule instead of calling it eligible. Read provenance from filenames and metadata, not extensions: `twitter_<id>`, `x-video-<id>` and `ssstwitter*` are downloads, and a uniform batch of 20-second vertical clips with no narration is generated material. Cross-check the operator's public identity before asserting a portfolio exists: GitHub profile `twitter_username` and `blog` fields, and the fxtwitter user endpoint for candidate handles, where zero posts and zero followers is an empty account. A handle that matches a repo name proves nothing; read its bio and language, because a same-name account in another language is a different person.

7. **Deliverable shape (user preferences):**
   - Chat: compact per-tier tables with columns
     `Program | Bayaran | Newbie | Sulit | Deadline (WIB)`; convert deadlines
     to WIB (PT is +15h in winter / +14h in summer); casual Indonesian
     register, program names/links stay as-is; minimal prose around them.
   - A one- or two-post "cek isinya" ask: a chat summary sectioned per program
     (what it pays, who can enter, deadline in WIB, hard gates) plus numbered
     next-step options; save the Documents markdown file for multi-program
     tier lists and for single-program deep dives that will span several
     follow-up turns, since the file is the durable evidence chain.
   - Urgent/soonest deadlines called out; close with numbered next-step
     options — the user answers with picks like "1", "1-3 berurutan".
   - When the operator replies with several option numbers, execute them in the
     stated order and report each phase as its own result before starting the
     next. WHY: a multi-pick reply is an ordered work queue, and collapsing the
     phases into one answer loses the per-phase evidence the operator expects.
   - When the user asks what to pick or for a plan: name the single program
     worth entering (a hard gate usually excludes the rest) and give a phased
     plan with the agent/user split per phase (read form → scope → build the
     required artifact → draft answers → user submits).
   - When the operator acts on a pick, turn the vetting into a self-contained
     work package: re-read the sponsor's own docs or blog for product facts
     the listing only summarizes (fees, minimums, payout rails, allowed
     tools), then save drafts, an evidence or screenshot checklist, exact hard
     gates, and the agent/user phase split as separate Documents markdown files
     with one MEDIA line each. For an X thread deliverable, count each tweet's
     characters in Python and keep every tweet under 280 before delivery. Why:
     listing copy is marketing shorthand, and a draft written from it can state
     fees or rights the primary docs do not support, while an over-length tweet
     cannot be posted as drafted.
   - Save the full detail (all links, requirements, payout terms) as one
     markdown file in `C:\Users\TUF-GAMING\Documents` (durable; the scratch
     dir is pruned) and deliver it with a `MEDIA:` line. When a task produces
     several durable files, give each one its own `MEDIA:` line.
   - For a repo-wide bounty recon that will span several follow-up passes,
     keep ONE durable file per target and append each pass's negative result to
     it instead of creating a new file per pass. The file carries: the exact
     scope row from the program policy, clone commit and liveness dates, the
     baseline test result, an attack-surface map, a known-issue skip list built
     from open issues and the repo's own invariant/security docs, concrete
     hypotheses with their validation bar, and an explicit "no finding yet"
     verdict. Rank surfaces by recency and money before reading core files:
     list commits touching the money modules since the last network upgrade
     (`gh api 'repos/<o>/<r>/commits?path=<money-module>&since=<date>'`), read
     the newest large PR's `additions`/`deletions`/`changed_files`, and read
     the repo's own AGENTS.md or CONTRIBUTING review priorities, which name the
     failure classes maintainers consider risky. Treat invariant checks and a
     randomized state-machine test over the money code as hardening evidence:
     a first pass that ends with no confirmed finding is a valid deliverable,
     and sinking days into a hardened surface without a specific seed is the
     failure mode. When a hypothesis needs runtime proof and the service needs
     Postgres or Redis, drive the shipped functions from an in-package test with
     fake drivers instead of standing up infrastructure, and keep the tests as
     the durable artifact: `references/accounting-invariant-testing.md`.
     At the start of each new pass, re-fetch the scope page and diff
     its asset rows against the file; record "unchanged" as a verified fact.
     Why: the value of a long recon is the accumulating evidence
     chain, and a fresh file each turn loses the earlier negatives that keep a
     later session from re-hunting the same closed ground.
     The engagement context starter lives at
     `E:/audit/_templates/AGENTS-engagement.md`. It carries the scope row,
     commit pin, known issues, build/test commands, evidence paths and the
     closed-ground table for a target's context file, so the next pass does not
     re-hunt recorded negatives. Prefer the repo's existing context file when
     it already has one rather than replacing it.
   - For a technical surface deep dive on a single asset (API or MCP endpoint),
     the durable file carries: the exact scope-export row with eligibility
     flags, `created_at` and `updated_at` (label which is the asset-add date),
     the read-only probe result, the auth boundary map,
     a tool table with impact hypotheses, a tripwire list, the program's
     do-not-report list, a validation bar, and a phased step split (agent does
     recon and drafts, operator does login and submission).
   - Tulis chat dan laporan tanpa em-dash; pakai koma atau titik dua. Berlaku
     juga untuk template resmi yang dikutip: tulis ulang dengan tanda hubung
     biasa dan arahkan pembaca ke sumber untuk tanda baca persisnya. Cek dengan
     `grep -n "—" <file>` sebelum mengirim laporan. Cek juga ideograf CJK yang
     terselip dari model (`grep -nP '[\x{4e00}-\x{9fff}]' <file>` atau regex
     Python `re.findall(r'[\u4e00-\u9fff]+', teks)`): frasa Mandarin bisa masuk
     ke tengah kalimat Indonesia saat menulis cepat, dan keduanya harus
     dibersihkan sebelum deliver.

8. **Account-side handoff** moved to `references/account-side-handoff.md`; load it when the next step is registration, KYC, or an operator checklist.

## Reference index

| Topic | File |
|---|---|
| Primary-source verification (step 3) | [references/procedure-step3-verification.md](references/procedure-step3-verification.md) |
| Immunefi program page: field map, scope parse, payout revisions | [references/immunefi-program-page.md](references/immunefi-program-page.md) |
| Account-side handoff brief (step 8) | [references/account-side-handoff.md](references/account-side-handoff.md) |
| Pitfalls | [references/pitfalls.md](references/pitfalls.md) |
