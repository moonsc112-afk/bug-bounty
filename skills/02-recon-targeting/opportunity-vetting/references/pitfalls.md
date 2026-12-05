# opportunity-vetting reference

Material moved out of SKILL.md. Load on demand.

## Pitfalls

- Expand `lnkd.in/...` short links by fetching the response BODY and regexing
  `https?://...` out of it. A HEAD request returns 200 to the short URL with no
  redirect, so a status-only check wrongly concludes there is no destination.
  For `t.co`, read the `Location` header directly
  (`curl -sIL -A 'Mozilla/5.0' -D - <url> | grep -i '^location'`):
  `curl -L -w '%{url_effective}'` can still echo the short URL and make a
  resolvable link look dead.
  When an announcement's signup links all land on a login-gated dashboard,
  enumerate the plausible public `/apply`-style routes to make the negative
  auditable, then report the gate and tell the operator to check the account
  instead of guessing an application window.
- Don't state a reward the source doesn't state: "pool not listed" / "angka
  tak disebut" is the honest label. Inflated numbers poison the ranking. When
  the headline pool is smaller than the sum of the page's own per-track prize
  table, quote the headline as the pool and show the table rows separately;
  never present the arithmetic sum as the guaranteed figure.
- **Read the listing's full description body, not just its structured reward
  fields.** A live listing can still contain an uncleaned draft paragraph that
  outranks the numbers above it, e.g. "the initial $5,000 award is conditional
  on reaching $2 million aggregate qualifying volume... Any fixed prize fields
  in this draft are placeholders". When the body unlocks the pool against
  volume thresholds (per-product minimum volume, aggregate volume to unlock,
  then a proportional split), call it what it is: an acquisition or
  revenue-share program wearing a prize pool, not a bounty with a guaranteed
  payout. Quote the threshold and the conditional sentence in the verdict, and
  state plainly that a solo entrant's expected value is near zero without
  distribution.
- **An aggregator thread's numbering can skip a number.** Verify against the
  full mirror text before reporting a missing item: the author may have
  dropped "2" entirely. Say the gap is the author's, never that a fetch came
  back short.
- Announcing-account follower count + engagement (from the mirror JSON) is
  the fastest legitimacy signal for unknown projects, record it when
  judging, it catches obvious drive-by listings. For a bug-bounty post, also
  Jina-read the author's HackerOne/HackenProof profile: rank, reputation and
  **paid report count** show whether programs have actually paid them, a
  stronger signal than followers. It vouches for the announcement, never for
  the target's ability to pay.
- When the organizer is a startup rather than a bounty platform, settle
  credibility on company and code evidence before trusting a large headline
  pool: a dated funding round with named investors, a legal entity in the
  terms, and a repo with a creation date, recent pushes and many named
  contributors. A polished landing page by itself does not price the prize.
- Check whether the target runs a paid KOL, referral or buy-to-earn program
  before treating a third-party bounty announcement as independent. A
  commission-per-referral page explains why accounts promote the project,
  including its bounty; state the incentive as context without claiming a
  specific announcer enrolled.
- Cross-check the operator's own social marketing claims (liquidity, holder
  counts, treasury sales) against live chain and DEX data and report them
  separately from the bounty terms. Decode X post dates from the snowflake ID
  when the mirror cannot load a status. For a time-windowed digest post, take
  `created_at` from the fxtwitter JSON as UTC; the timestamp rendered in an
  attached context or in the X UI is viewer-local and shifts the window. A figure that no longer matches the
  pools, or the operator discounting its own token for runway, is evidence
  about its cash position, not about scope or severity. A broad 30-day TVL decline across several blue-chip protocols is market-wide, not project-specific; compare peer protocols before treating it as a wind-down signal for one target.
- Check social channels directly instead of trusting a page load. `x.com/<handle>`
  returns a generic 200 shell even for a suspended account; the fxtwitter
  *user* endpoint returns the explicit `reason: "suspended"` and the account
  ID, but a `404 User not found` is also what a days-old account returns while
  the mirror has not indexed it: confirm on
  `r.jina.ai/https://x.com/<handle>`, which renders the join month, follower
  count and recent posts, before reporting the account absent. Discord invite
  APIs need `?with_counts=true` to return member and online
  counts, and the Telegram `/s/<channel>` preview exposes subscriber count and
  message dates. Near-zero community activity is liveness evidence, not
  promotional noise. Recipes: `references/bounty-program-verification.md`.
- Verify a named founder is unique, not merely present. A common name with
  several unlinked profiles cannot anchor KYC, so keep "identified person"
  and "verified counterparty" as separate claims.
- Read the BODY of a linked long-form article before echoing the post's hook: a
  post hyping a huge repo stack linked an article whose own text said a small
  stack is enough and described a different business model. Report the
  contradiction side by side, each side labeled by source, instead of
  summarizing the hook.
- A project site can host sibling programs with different reward mechanics
  and entry limits: an ambassador content pool, an affiliate sales commission,
  a token-denominated contributor program, one weekly contest capped at a
  single film while its sibling allows many films but one prize per person.
  Attribute every rate and every entry cap to its own page and never carry a
  rule from one sibling to another. A footer or nav link to a sibling program
  is not the terms of the program being vetted. Why: a limit read on the wrong
  contest either blocks a legitimate entry or promises an entry the rules
  forbid.
- A form's gates are invisible from the tweet (follower minimums, KYC,
  country priority), so read the form before labeling anything newbie-friendly.
- A creator-program 'apply' link on a builder subdomain (`*.grok.me` and
  similar no-code or AI app builders) is user-published content, not the
  vendor's page. Fingerprint the wrapper from its builder runtime script and
  project id, capture the real submission endpoint by hooking `fetch`/XHR and
  submitting dummy values, and read the destination form's own intro before
  calling it an application route. Invite-only pilots enroll in-product, so a
  public form is at best an event list. WHY: the wrapper's branding and
  success message are local UI, and the data goes to whoever owns the form.
- An invite-only creator pilot can be forwarded long after its enrollment
  cutoff. Read the period start, end and cutoff from the help page or terms
  and compare with today before advising entry; a post that reads 'apply now'
  can describe a window that closed weeks earlier, with only discretionary
  future periods left. WHY: the launch post is written once, and the amount
  and enrollment date live in the invitation, not in the post.
- For a product-led creator or ambassador program, price the cost of ENTERING,
  not only the reward. The form usually demands an existing portfolio piece
  made with the product, so read the vendor's pricing and credits pages for
  what producing that piece costs (a paid tier, a bring-your-own model
  subscription, an owned API key) and check that the desktop app runs on the
  operator's OS. A post promising "free credits" is not evidence of free
  entry: the $0 tier can be $0 only because it borrows the creator's own
  ChatGPT or Claude subscription while media credits start on the first paid
  tier. Label such credits as granted after acceptance unless the pricing page
  says otherwise, and put "video contoh pakai produk X" as a hard gate and a
  cash cost in the verdict.
- When a Google Form redirects to `accounts.google.com` through the Jina
  reader, a direct fetch, and a browser tab, its field list is not public.
  Label the sign-in as a hard gate, mark the fields unverified, and hand form
  filling to the operator. WHY: an unreadable form cannot support a claim that
  the program is open to anyone or free of identity gates.
- For usage-threshold grants where pay depends on N monthly active users,
  price the threshold against the platform's own audience instead of the tier
  table. A large top tier is not an earning opportunity if the platform's
  following and participant counts are in the hundreds; say plainly that the
  hard part is acquiring qualified users on a small platform and that the
  entry tiers are micro-grants.
- Do not read a contest's total entries off the sample cards on a public landing
  page. Some platforms keep total, public and private counters in a login-gated
  POST endpoint and show only a few featured films to visitors; report the gate
  and have the operator check their own account. Keep submission count distinct
  from participant count when the rules allow multiple entries per person. Why:
  a gallery preview is a marketing sample, and multi-entry contests make the two
  numbers diverge.
- Distinguish "not stated in the primary docs" from "does not exist". When a
  program page omits KYC, a country list, or an SLA, label it exactly that way
  and never upgrade it to "no KYC" or "no restrictions". Write the label once, in the form "not stated on either policy page (label: not stated, not 'no KYC')"; do not pair "the policy states no KYC" with the "not stated" label in the same line, because the two claims contradict each other inside the evidence file. Do not later suggest
  asking the operator about that same term as if a requirement had surfaced:
  it contradicts your own verdict and reads as a reversal to the user. If a
  follow-up question is worth asking, name the uncertainty plainly, for example
  whether payout processing adds an identity check that the policy never mentions.
- When a program's Terms omit the legal entity, check the Authenticode signature of the installer published on the vendor's own download page. The signer's subject is a primary-source entity claim and the signature date is freshness evidence; keep it separate from the product brand unless another source links them. A documented GitHub repo returning 404 does not end liveness: the official download page may still serve a freshly signed build.
- The overview summary is not the gate. An "open to all countries" contest can
  still require an org membership the user does not have (AWS Partner Network,
  MSP status) — read the rules before advising entry; when the gate excludes
  them, lead with "tidak eligible" instead of listing steps anyway.
- Two sources listing the same program may disagree (different reward
  figures, one cites a closed round) — prefer the primary announcement and
  note the discrepancy rather than averaging. Aggregator counts and totals
  are approximations too — report the primary page's own numbers. When the
  dispute is a deadline, check the primary page's own update or extension
  banner before telling the user the shared post is wrong: an aggregator
  detail page is a cached snapshot and can keep showing the old date after
  the organizer extends the window. An official platform announcement can also
  conflict with its own program page on the deadline. Record both dates with
  their sources, plan against the program page, and have the operator confirm
  the operative date in the account before spending time. Why: a launch post is
  written once and never corrected while the program page is what the
  submission portal uses.
- An aggregator can disagree with itself: its change feed may mark a program
  open again while its detail page still shows paused and zero assets until a
  second check lands. Settle status on the platform's live API and on the
  LATEST suspend/unsuspend event, not on the first matching row: a submission
  timestamp after the reopen proves that window was real at that moment, and a
  later suspend can close it again within hours. On Intigriti, read the header
  badge and the newest `lastActivity` entry before telling the operator a
  reopened program is testable.
- A scope-add or reopening post is not permission to test. Open the platform's
  own engagement page and read its status banner, pause reason and resume date
  before recommending a hunt; a Bugcrowd engagement can list freshly added
  targets while displaying "This engagement has been paused". WHY: the
  aggregator's freshness field tracks the listing, not the triage state, and
  testing during a pause is a policy violation even when the targets are real.
- Aggregator bounty lists get the money wrong in both directions: ranges are
  understated against the platform's own maximum, and pool figures are
  invented or stale. Re-derive every figure from the platform page; never
  carry an aggregator's "up to" into the output table. A "raised bounties"
  post can keep quoting an unchanged headline ceiling while only one middle
  tier moved; name the exact changed tier and say which tiers did not change.
  A "tier added" post is the same failure in the opposite direction: compare
  the live severity table with an archived copy of the SAME primary page before
  accepting "new" (recipe: `references/immunefi-program-page.md` -> Verify a
  tier-change claim); the real delta can be a tier that was removed. Pair that
  with the newest per-asset `addedAt` and state "no new assets" explicitly when
  the announcement is economics only. WHY: a rewritten table makes an old
  ceiling look fresh, and a hunter who believes it spends PoC time on code that
  was already reviewed.
- A two-number reward quoted in a post can be the floor of a platform range,
  not a fixed tier. Read the platform's per-asset reward table and quote the
  whole range, plus any per-asset severity cap that makes the top row
  unreachable. WHY: repeating only the floor understates the payout and
  repeating the uncapped ceiling overstates it.
- A specific "up to $X for <severity>" figure in an aggregator post can come
  from a years-old announcement while the program's current policy pays case
  by case with no published table. Check whether the CURRENT program page
  states a numeric reward table; if it does not, label the figure as a
  historical ceiling and do not present it as guaranteed terms. WHY: repeating
  a press-release number as live policy overstates what a researcher can plan
  around.
- "Tier 1 / Tier 2" in a post is not automatically a severity or payout band.
  Read the program's scope export: on HackerOne, Tier 1/2/3 can be asset names
  with `asset_type: OTHER` while the post reads them as reward tiers. WHY: the
  wrong reading attaches a headline maximum to an asset the post never named.
- When a post quotes an endpoint exclusion ("X is excluded, Y stays in scope"),
  find which policy section it came from. If the named pattern sits under
  "known issues" or "ineligible issues", it is a pre-rejected report pattern,
  not a fresh opportunity: the technically accurate sentence still kills the
  obvious test. WHY: an aggregator can quote a blacklist accurately and still
  leave the reader thinking the surface is open.
- Treat the payout rail as a hard gate, not a footnote. Read the rules' verification and payment sections for tax-status, residency, identity and banking requirements before recommending entry: a bounty can pay only local self-employed or registered taxpayers through a domestic tax service, and a contest can require a W-8BEN plus a payment account that must be able to receive funds in the operator's country. "Open worldwide" on the landing page does not establish that a non-resident can actually be paid; when the rules defer non-resident instructions to a logged-in account, keep the verdict as unconfirmed and have the operator check it in their own account. WHY: recommending a program before checking how money leaves the platform sends the operator into KYC and account work for an unreachable payout.
  For a creator bounty paid in USDC through platform escrow, check the
  promoted product's own supported-country and payout pages separately from
  the bounty's payment rail: the bounty can be open worldwide while the
  product's signup list excludes the operator's country. Report the two rails
  as separate verdicts and make testing account creation the first step,
  before any content work.
- When a reward is split between a tradeable token and a lockable derivative
  of the same token, price the two parts separately from the project's own
  redemption terms and live pool data. A headline USD equivalent paid partly
  in a token redeemable only after a lock at 50 to 100 percent is a nominal
  valuation, not cash. WHY: the haircut and the thin pool change the realisable
  amount, so repeating the headline overstates the payout.
- **Creator contests quote approximate retail value, not spendable cash.**
  Transcribe the official rules' prize table: separate the cash column from
  memberships, travel stipends, trophies and partner prizes, and label the
  headline "up to $X" as ARV when the cash maximum is lower. WHY: a post can
  advertise a $10,000 track award whose rules list $5,000 cash plus $2,200 of
  non-cash value, and repeating the headline overstates what a winner gets.
- For share-and-earn contest tracks, transcribe the full views-to-reward
  ladder, whether only the highest tier pays, the per-creator cap, the total
  pool and the exact views-count date. WHY: this ladder, not the grand prize,
  is the only path with a realistic expected value for an ordinary account;
  a finite pool or paid-boosted views can zero it out.
- An **audit competition** is not a per-bug bounty. One pool, whose size is
  set by the highest-severity valid finding, is split among all participating
  researchers by the platform's formula — so "bounty range" misstates both the
  amount and the odds. Check launch/end dates too: competitions are
  short-window, and a list can advertise one whose window is about to close.
  On bugbounty.fyi, the `Report on Cantina` line under At a glance is the
  detector for a contest pool rather than a per-bug bounty.
- Read the application form before scoping the work it demands: mandatory
  artifact fields set the build order (a required demo/repo link means the
  product must exist before submitting — build first, draft answers second),
  and the real funding options often live only in the form (a discrete $ tier
  ladder beats the aggregator's headline total as the honest "how much").
- When a submission requires naming a new project/product, verify the name
  first: `gh search repos <name>` for collisions and
  `curl -s -o /dev/null -w '%{http_code}' https://pypi.org/pypi/<name>/json`
  (404 = free on PyPI). A name an existing product or a popular repo already
  uses makes the entry read as a knockoff to reviewers.
- A tool/repo's marketing numbers (tool counts, benchmark percentages,
  "AI-powered") describe the product, not the interface you would actually
  integrate. Check the exposed surface separately before calling it usable.
- Before saying a program has no written scope, search the operator's scope
  store across roots, not just the notes folder. On this machine the per-program
  scopes are `E:/audit/<target>/scope*` and `Documents/*bounty*.md` are vetting
  notes. WHY: a note recording that the public scope is gated is evidence about
  the public page, not evidence that no local scope artifact exists, and a false
  negative sends the user back to account work for nothing.
- A repo-hosted bounty doc is a CLAIM, not the terms. Check when the doc was
  last committed and read the repo's security log before repeating phrases
  like "devnet, no funds at risk" — a doc that predates a logged mainnet launch
  is stale, and stale scope is ambiguous rather than settled.
- Read the target repository's own README disclaimer before investing in a
  repo that appears in the program scope. A maintainer statement that the code
  is "not ready for any bug bounty" or that the audit is incomplete is a
  priority signal even when the platform still lists the repo. Report it as an
  eligibility question for the operator, not as proof the program will not pay.
  Check SECURITY.md as a second independent gate: when it routes reports to a
  different program or channel than the one offering the bounty, record the
  conflict and keep the repo on hold until the operator confirms the channel.
  Why: scope tells you where reports are accepted; the maintainer's own status
  and reporting channel tell you whether the code is a sensible place to spend
  PoC time.
- A scope table that lists a wildcard asset while a later clause excludes the
  same class is unresolved, not authorization. Check archived or older versions
  of the same policy to see whether the contradiction predates this report, then
  keep the target on hold and have the operator ask the platform for the exact
  host or path. Why: a long-standing drafting inconsistency does not become
  payable permission just because the wildcard is still printed.
- When a policy defers scope to an in-scope list that is only visible after
  login, and the public page merely links an address registry, do not read the
  registry as the authorized list. Mark the target HOLD, state the two exact
  clauses side by side, and make the operator-side login and asset-picker read
  the first numbered next step while agent work stays on static review. Why: a
  login-gated picker is an account-side gate, and a plausible address from the
  public registry cannot support a report or a fork. Hand on-chain targets to
  `chain-scope-guard` with an empty In Scope until the operator confirms them.
- An X announcement can promote a self-hosted program whose own docs still say
  the programme has not opened and that the reporting address or PGP key will
  be published later. Read the doc's own status line and check for a live
  reporting channel before telling the user to hunt; lead with "belum open"
  and do not route vulnerability details through general support.
- Payout terms inside an OPEN pull request or an unanswered clarification
  issue are not program terms. Only merged docs count. State the ambiguity,
  advise asking the maintainer directly, and keep the written reply as the
  evidence a future session needs. Apply the same merge-state check to code:
  inspect the PR's base branch and `merged_at` before calling a fix present,
  and read comments on a closed unmerged fix before treating the old behavior
  as a live bug. A maintainer who closes a fix with a rationale has made a
  design decision, not left an unpatched vulnerability. Also identify which
  branch the release uses; a fix merged only into a development branch is not
  in the shipped default branch.
  For a git-pinned dependency, do not infer fix presence from the pin's commit
  date or ancestry: a pin on a long-lived branch can be later-dated yet content-behind
  a diverged main. Fetch the raw file at the exact pinned SHA and search for the
  fix's distinctive expression, then check whether the affected feature exists
  there at all before building a differential PoC. When the fix is already in
  the pin, run the upstream regression test as verification instead of hunting
  a bug that is not there. WHY: dates and ancestry describe topology, while the
  pinned source is what the compiled PoC actually executes.
  WHY: branch drift and unmerged PRs make a
  repository look patched or broken in opposite directions, and either mistake
  sends the operator into a wrong PoC or a rejected report.
- When fetching a PR head shallowly to run its tests, re-point each git submodule at the superproject's gitlink SHA before compiling: `git ls-tree HEAD <submodule path>` gives the expected SHA, then fetch that exact SHA in the submodule. WHY: a shallow fetch can leave submodules on a default-branch commit whose layout differs from the pinned one, producing missing-import errors that look like absent dependencies.
- When a PR's own tests fail only on a fixed gas or overhead allowance, verify calibration before calling it a contract bug: copy the test, relax the allowance locally, rerun the same suite, then restore the original file. Report the failure as test calibration, not a finding. WHY: harness overhead shifts with tool versions, and a stale constant makes correct code look like it overcharges.
- When a whole-repo suite fails but each named failing package passes when run alone, record the suite failures as flaky or concurrency/resource artifacts, not as bugs and not as a clean pass. Run the isolated packages first, then report both results. WHY: parallel package execution changes watcher timing and memory pressure, so a suite failure alone proves no bug and an isolated green alone does not validate the suite run.
- When a program's own doc and its own security log disagree about deployment
  state, or one URL returns different terms via direct HTML vs Jina reader
  (payout asset, PGP fingerprint, SLA), treat the terms as unresolved. Resolve
  them with primary artifacts before stating them: verify the published PGP
  key's fingerprint with `gpg --show-keys --with-colons <file>`, check the
  search-engine snippet, and probe live endpoints or the contract. Report which
  version the artifacts corroborate, note the discrepancy, and never average
  the two or silently pick the flattering one.
- Read a same-name GitHub repo's README before treating it as the project's
  source. API Evangelist company profiles are automated third-party ratings
  whose README says "This is not our API"; calling one the company's repo
  invents a source-code claim. Conversely, its absence is not proof the
  project has no code.
- Verify a reported fund-loss incident read-only on-chain before repeating its
  amount or severity; report what RPC actually shows and label everything else
  as the reporter's claim. Recipe: `references/bounty-program-verification.md`.
- When a search surfaces a lawsuit or fraud headline about the project, read
  which side filed it and label allegations as allegations. A company suing a
  former executive over a node-sales scheme is the plaintiff, not the accused;
  reporting it as "project sued for fraud" invents a red flag.
- Before calling a site's price ticker or counter stale/fake, check the same
  figure against a primary price API in the same session. A BTC/ETH quote that
  looks years out of date can simply be the live feed value; call it wrong only
  when the API disagrees.
- A shared bounty post can be a retrospective payment announcement, not an open
  opportunity. Verify each claimed payout on its chain (explorer JSON API
  blocked? Jina-read the human transaction page, recipe in
  blocked-page-recovery section 4) and lead with the closed status before
  describing residual referral or integrator earnings, so the user does not
  start work on a program that no longer pays claims.
- AI red-team challenges and bounty policies can ban automated, scripted, or
  AI-generated reports outright while this user's normal workflow is
  agent-driven. Read the policy and, for chain bounties, its VRC and PoC
  guidelines before suggesting an approach: they can forbid testing on
  mainnet or public testnets and reject unit tests in favor of fork-based PoCs.
  State the gate and split the work explicitly, agent does recon, forks and
  drafts, the operator authors and submits the final report. WHY: a generated
  report can be rejected without review or permanently disqualify the reporter,
  so the workflow has to fit the rule before any PoC time is spent. The opposite
  stance exists too: a policy can explicitly permit an LLM as an aid to the
  researcher's own analysis while rejecting templated reports without verifiable
  steps as Spam and treating repeated submission of them as abuse. Read the
  exact threshold and keep the human-verified PoC as the deliverable.
- Do not turn anonymous-state evidence into an access verdict for a contest
  SPA. A board that redirects to the landing page, a waitlist form and a
  `{"error":"not open yet"}` API mean "not open to anonymous visitors", not
  "closed to every account". Inspect the client's access function and the
  post-signup route: when it returns true for all signed-up accounts, say the
  gate is unverified and make signup the next step. WHY: the public shell and
  the account entitlement are separate switches, and a premature "invite-only"
  verdict sends the operator to chase an invite the product already grants.
- Interactive agent competitions usually require the human to send every
  message. Before offering an MCP server, custom connector or browser
  automation, read the rules for "scripts or bots that send messages" and
  "you have to be the one who sends them". A connector that drives the game is
  the prohibited bot: it voids games, can close the account and forfeits the
  prize. Keep the agent on drafting, analysis and the run log; the operator
  sends, presses Start and checks the break.
- When the terms guarantee a prize pool but defer the rank split to a schedule
  published later (often "at least N days before close"), treat the split as
  unknown at entry. Quote the guaranteed pool and the publication commitment
  separately, plan against the publication date, and do not rank the
  opportunity on expected value until the split exists. WHY: the pool is a
  ceiling, and the split decides whether any rank below the top is worth the
  attempt.
- Bot pushes, scheduled CI runs and external hunter PRs are not maintainer
  activity. Date the last human maintainer commit, merge and comment and
  report that age against today: a repo full of fresh hunter PRs with a
  maintainer silent for weeks is a zombie, not a live program.
- A public explorer that labels itself "mainnet" can still read another
  cluster. Take one signature from its displayed activity and run
  `getTransaction` on both mainnet and devnet RPCs; a hit only on devnet means
  the label is wrong and every figure on that explorer is suspect.
- A burst of on-chain transactions whose timestamps fall inside a few minutes
  is not sustained usage. Read `blockTime` across the newest N signatures
  from `getSignaturesForAddress` before calling a program "active".
- A stored report is a snapshot, not the current terms. Re-fetch the primary
  pages before repeating its numbers: deposits, KYC gates, tier tables and
  submitted-findings counts are editable on live program pages, and a findings
  count can fall when reports are closed. WHY: a "check my report" answer that
  only paraphrases the old file presents stale terms as current fact.
- A name with zero conversation-history hits may be a near-miss of an agent or
  report label. Search artifact filenames with a near-spelling across Downloads,
  Telegram Desktop, Documents and `E:/audit` before concluding the report is
  absent. WHY: message search indexes dialogue text, while the label can exist
  only in a filename or PDF body.
- A self-hosted program with **no asset allowlist is discretionary scope**, even
  when the page is new, polished and quotes a real treasury. The tell is a
  clause like "eligibility of the affected component and version will be
  determined during review": nothing on the page says in advance whether the
  target counts, and no commit is pinned, so code drift cannot be proven either.
  Apply the same rule to an old page with only generic scope labels. Say plainly
  that the headline cannot be budgeted until scope and a reporting channel are
  published. WHY: a percentage-of-loss formula needs an asset base and a
  submission route, and a report can be declined as "not eligible" after the
  work is done.
- For a reward denominated in the project's own token, price it live and divide
  the headline maximum by the token's 24h volume before ranking it. A top tier
  worth a large share of one day's volume is a nominal figure: cashing it moves
  the price. Compare the live price with the payer's own recent buyback or
  treasury cost basis as well, since the gap is a haircut the operator already
  carries. Recipe: `references/bounty-program-verification.md` -> Payout asset
  reality check.
- When the prize is the sponsor's own licence, seat, or subscription, price it
  at the issuer's latest published sale price in live token terms and subtract
  the cost to exercise it: hardware minimums, 24/7 uptime, stake and fees. A
  giveaway of the sponsor's own product is demand generation, so scarcity
  framing ("only N licences") is not value. If there is no resale market, the
  presale price is the only anchor. Compare the hardware minimum to the
  operator's RAM and free disk on the target volume, and offer a cloud offload
  when the prize needs 24/7 uptime. WHY: a reward that costs more to run than
  it is worth is not a prize, and a licence's token price can be a micro-cap
  quote.
- A post dated today can resurface a program whose rules repository has not
  moved in weeks. Date the last rules commit and compare it with the post
  before calling the program new. WHY: recency of the announcement is not
  recency of the terms or the code. The same trap applies when a vendor runs a
  base program beside a newer focused track: "new program, no duplicates" can
  describe a track that reuses the base program's assets and submission history.
  Date BOTH slugs, quote the base program's report and submission counts, and
  say what is actually new (the acceptance criteria) rather than the surface.
- A deployed Solana program's embedded `security.txt` is a primary-source claim:
  fetch its `policy` and `source_code` URLs. Two 404s plus `auditors: "Internal"`
  settle the disclosure state (no bounty, no external review) without asking the
  team, and the same strings can be confirmed inside the on-chain programdata for
  dating. Price what a finding could actually pay before pitching: read escrow
  accounts with `getProgramAccounts` filtered on the account discriminator, not
  the registry's deprecated escrow counter, and decode counters by matching the
  account's byte length against the local struct in the repo, because a
  misaligned u64 read inflates adoption figures. Send a plain client User-Agent
  Send a plain client User-Agent to Solana RPC: a browser UA without the full browser header set gets HTTP 403.
    For a self-hosted Solana bounty whose landing page renders "Loading terms", read `/api/config` and `/api/terms` instead of the DOM: the config carries the exact burn amount, mint, memo window and target repos, while the terms carry scope and eligibility. Do not assume the reward table is on the portal; self-hosted programs often keep amounts in each repo's SECURITY.md while the portal terms only say final decisions belong to the operator. Diff the last SECURITY.md commit patch: a reporting-channel swap can silently drop an earlier PoC requirement, so label the current state as "not stated" instead of carrying the old rule forward. An open PR or issue describing concrete vulnerabilities is a do-not-report list, not a fresh hypothesis, until a maintainer closes it. Verify the live program's embedded `security.txt` and recent `getSignaturesForAddress` timestamps before calling the target live.
  Test a borrowed recon one-liner locally before recommending it: a base58 regex
  alone lets non-32-byte strings into `getMultipleAccounts`, which then rejects
  the whole batch with `Invalid param: WrongSize`.
- Read the closure reason and the provider's own docs before treating a closed
  report as an unfixed bug. A report closed because the public endpoint documents
  the method as disabled is a service limitation, not a node vulnerability; an
  open issue that requests new behavior is a feature gap, not a live bug. When a
  repo's `SECURITY.md` names an older reporting channel than the platform page
  that invited the hunt, the platform page governs this engagement: record the
  discrepancy and do not route details to the stale address. WHY: both mistakes
  convert documented policy or planned work into a false finding.
- A bounty's advertised ceiling is not its payout. When the program publishes a
  payout history, read it: the top tier may never have been paid, and the
  severity label in the ledger can be the reporter's own while the dollar
  column is the program's. Quote the maximum actually paid and the median, not
  the "up to" figure. WHY: a $500 headline over a $5 median misprices the
  hunt by two orders of magnitude.
- The product homepage's chain list is not scope. A settlement or DeFi product
  can show live deployments on four chains while the bounty page lists
  in-scope contract addresses on only one; auditing an unlisted deployment is
  unpaid work until the program says otherwise. Read the scope list, not the
  marketing page, and report which deployment each address belongs to.
