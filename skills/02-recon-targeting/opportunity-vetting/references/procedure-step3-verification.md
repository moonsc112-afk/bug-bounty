# opportunity-vetting reference

Material moved out of SKILL.md. Load on demand.

3. **Verify every entry against its primary sources — never rank from the
   aggregator text alone.** Rewards there are partial ("pool not listed") and
   requirements are absent. Read the scope's asset classes before the reward
   table: a program whose entire surface is domains, URLs, web or mobile apps is
   outside a contract-focused queue even when its payout table looks clean, so
   lead with "di luar stack" and skip or monitor options instead of a tier
   list. Collect per program:
   - *Announcement tweet* → reward, payer, requirements, deadline.
   - *Application page/form* → the **real gates**. JS-heavy pages (Fillout,
     app dashboards) → Jina reader. Typeform: grep the served HTML for
     `"form":{` and check whether field titles are present (`"title":`
     values inside that segment). When they are, read the question, choice
     and `"required"` strings straight out of that segment, no rendering
     needed. When the segment holds only shell keys, the field list is
     fetched client-side: load the form in the browser tool and pull
     `JSON.stringify(window.rendererData.form.fields)`. Never `json.loads`
     the whole `window.rendererData` assignment: it is a JS object literal
     whose top-level keys are unquoted, so the parse dies on
     `Expecting property name enclosed in double quotes` before reaching
     `form`. Raw-HTML
     parsing is possible but double-escaped and brittle. Google Forms → parse the `FB_PUBLIC_LOAD_DATA_`
     blob from the served HTML with
     `re.search(r"FB_PUBLIC_LOAD_DATA_ = (.*?);</script>", html, re.S)`:
     `data[1][0]` is the PROGRAM INTRO text and often carries the whole offer
     (perks, tracks, what accepted members get) that the landing page omits,
     while the items live in `data[1][1]`, not `data[1][8]`. Per item: `[0]`
     id, `[1]` question title, `[2]` help text, `[3]` type (0 short,
     1 paragraph, 2 radio, 3 dropdown, 4 checkbox, 8 section header), and
     `[4][0][2]` = required flag. A repeated section title (for example a
     second "About You") marks a branch: count the required fields per branch
     separately, because answering one track makes the other irrelevant.
     The blob also holds every branch block and the option arrays come in two
     shapes, so read both tracks and extract choices with a recursive walk; a
     `forms.gle` redirect ending in `/closedform` or an HTTP 401 settles
     closure or a sign-in gate before any field work. Creator and ambassador
     specifics, including the portfolio-gate classification, form provenance
     and wrapper-page forensics, and invite-only pilot rules:
     `references/creator-program-vetting.md`.
     Recipe for the HTML fetch: blocked-page-recovery section 4. Typeform via Jina returns ONLY the
     welcome screen, so use the raw-HTML-then-browser route above; the
     browser read walks out every field (title, type, choices,
     `validations.required`, description) plus the track branching, the full
     question list per path, before anything is filled.
   - *Luma-hosted events (`luma.com/<slug>`): read the embedded JSON, not the
     rendered modal.* Grep the raw HTML for `registration_questions`: each entry
     carries `label`, `options`, `required` and `question_type` (`select`,
     `text`, `github`, `twitter`, `linkedin`), so the full application form is
     readable without opening the dialog. The same payload settles the gate:
     `ticket_info.require_approval`, `registration_availability` (`"open"`),
     `is_sold_out`, `spots_remaining`, plus the event `start_at`/`end_at` in the
     event's own `timezone` (frequently Europe/Paris, not the viewer's). Read
     `registration_availability` for whether applications are still accepted
     instead of inferring closure from an "Apply by <date>" label: a date with
     no stated time can already have passed in UTC while the field still reads
     open.
   - *Next.js campaign pages (contest sites, Superteam Earn) are read from
     raw HTML, not the rendered text.* Jina can 403 on these hosts and the
     rendered date label is viewer-timezone formatted. Unescape `\\n` in the
     embedded rules payload and regex ISO `20\d\d-\d\d-\d\dT...Z`
     deadlines; for Superteam Earn the payload path is
     `props.pageProps.listing`, and it carries more than the dates:
     `rewards` is a rank-keyed dict (`{"1":3000,"2":1250,"3":750}`) whose
     sum is `rewardAmount`, so it gives the real winner count and per-place
     split instead of trusting the post's "N winners"; `eligibility[]`
     already holds the SUBMIT FORM questions (question, type, optional), so
     read the gates there before opening the submission flow;
     `status`/`token`/`type`/`skills`/`publishedAt` settle liveness and
     category; `agentAccess: HUMAN_ONLY` means only a human account may
     submit (agent may research and draft, the operator publishes).
     `submissionCount` is often absent from this payload, in which case do
     not state an entry count. When an embedded ISO and the
     written rules timeline disagree, quote both and have the operator
     confirm in the account. Why: the submission portal uses the underlying
     UTC value, and hidden flags such as `HUMAN_ONLY` never appear on the
     page.
   - The program's own reply/thread often carries what the launch tweet lacks
     (apply link, payout tiers, campaign dates), pull it via
     `r.jina.ai/<post URL>`.
   - When the landing or application page gives NO reward figure, check the
     project's official X account before reporting "angka tak disebut":
     `r.jina.ai/https://x.com/<handle>` returns the pinned post and recent
     posts. Pool sizes and payout splits often live only there while the
     program page describes tasks and compliance. Attribute the figure to the
     official post and quote its date.
   - *Bug bounty programs: the platform page is the source, and the aggregator's
     reward range is routinely wrong.* Immunefi ships the terms and the whole
     asset list in its Next.js flight data, so a plain `urllib` fetch of the raw
     HTML is the primary route; the Jina reader
     (`r.jina.ai/https://immunefi.com/bug-bounty/<slug>/information/`) gives
     readable tables only when it is not answering 403, and it never exposes the
     per-asset `addedAt` that scope-change claims depend on. Field map, scope
     recipe and funds-at-risk math: `references/immunefi-program-page.md`. Extract **Maximum Bounty**, **Live Since**, the
     per-severity reward table, the **payout asset** (a program "denominated in
     USD" can still pay in the project token), and **Total paid** when present. On BNB Chain Bug Bounty ecosystem pages (`/scope-policy?project=N`), text and Jina readers replace the in-scope asset table and the reward range with `...`; read the rendered DOM (`document.body.innerText` in the browser tool) and extract the table rows there instead of treating the elision as an empty scope. The program page, the shared VRC and the shared policy are separate pages: quote the program-specific cap, which can be higher than the shared page's case-by-case label, and label a reward that is a combined total split between two payers so it is not read as two separate awards.
     YesWeHack serves the whole program object as JSON at
     `https://api.yeswehack.com/programs/<slug>` and its `/versions` route dates
     the program; read `reports_count`, the per-asset `asset_value` and the
     per-asset reward grids there. Recipe:
     `references/bounty-program-verification.md` -> YesWeHack.
     For Mantis use the JSON API, not the rendered page (see the Mantis bullet
     below); Guardian Defender exposes the whole contest and governing terms
     through `https://api.guardianaudits.com/api/contests/<id>` and
     `/api/terms/current` (recipe in the reference). Sherlock pages carry the
     impacts/rewards table, the KYC-before-payout rule, and a repo-pinned scope in
     `scope.nonContracts`. Before ranking a pinned-scope program, diff the pin
     against its branch HEAD: high drift means the live code is unpaid (the paid
     commit is the pin), so treat drift as a disqualifier, not as fresh surface.
     Count only `selected: true` files. The default deposit is 250 USDC native
     Polygon per report, refunded on close unless the report is spam, AI-generated
     or clearly out of scope. Recipe: `references/bounty-program-verification.md`
     → Sherlock; scanner: `scripts/sherlock_scope_drift.py`.     For an `audit-engine.sherlock.xyz` engagement, use
     the Audit Engine subsection of the same reference: invite-only entry, scope
     behind login, pool paid on Accepted findings, 2 Accepted issues plus a 20%
     Issues Ratio needed for payout. For an NDA question, use that reference's
     NDA-under-login subsection: the document is DocuSign-gated, so reconstruct
     obligations from public docs and the frontend bundle and leave login and
     signing to the operator. Intigriti publishes live status and exact tier
     tables in JSON, including for application-gated programs. Field-by-field
     recipe: `references/bounty-program-verification.md`. On HackerOne, the
     policy prose can omit the numeric table entirely; read
     `https://r.jina.ai/https://hackerone.com/<team>/bounty_table_versions`
     for per-asset rows and treat paired dollar values as a range (recipe in
     the same reference). If that path 404s, use
     `/scope_and_rewards_versions`: it renders the reward groups and its stats
     block carries `Assets In Scope`. The `policy_scopes` reader can render
     `First Tier` fully and leave `Second Tier` blank; reconcile the total with
     `Assets In Scope` and with the pre-change asset list from bugbounty.fyi
     instead of reporting the rendered rows as the whole scope. A host that
     resolves on only one country's check-host.net node is geo-fenced, not
     dead: run `check-dns` across nodes before writing a target off, and state
     the required egress. The same route returns the live stats block and the
     timestamp of the current table: total paid, 90-day paid and reports
     received, resolved count, hackers thanked, assets in scope, response
     efficiency and `Bounty launched`. Prefer that timestamped table over the
     prose table, which can still carry a superseded draft (one page showed a
     $2,000-$3,000 row above the current $2,000-$5,000 one). A `Bounty
     launched` month that is days old beside hundreds of 90-day reports means a
     private program that just went public, not fresh surface. HackerOne payout
     to Indonesia: IDR local bank transfer via Currencycloud is supported, as
     are PayPal and USDC ERC-20; Veriff KYC is valid for 12 months and a W-8BEN
     is required for non-US individuals. Check the bank against the OFAC list
     before relying on a transfer.
   - *A "+N targets added to scope" post: count the platform's own add dates, then
     price the funds at risk.* The Immunefi scope page carries an `assets[]`
     array where every entry has `addedAt`, so count the entries whose date
     matches the announcement and list them by chain instead of trusting the
     aggregator's number. The same event is usually paired with a `scope_removed`
     at the same timestamp (implementation swap under the proxies), so report the
     net. Price the reward honestly: the critical tier is a percentage of funds at
     risk capped by the headline maximum, so read live balances (`eth_getBalance`)
     on the contracts that can hold value, L1 vault versus L2 liquidity pool,
     before calling a fresh surface valuable. Date the CODE too:
     `api.github.com/repos/<org>/<repo>/commits?path=<file>&per_page=6` exposes
     audit-fix and pause-logic commits that refute a "fewest eyes" framing.
     Recipe: `references/immunefi-program-page.md`.
   - *Self-hosted bounty portal: prove it is not a front-end demo before reading
     terms.* Parse `localStorage` for programmes flagged `sample: true` and ids
     matching `demo-*`, grep the served bundle for the same, and confirm
     `/api/config` returns JSON rather than the SPA's `index.html` fallback. No
     backend plus no escrow means no payer. Recipe: `bugbounty-target-selection`
     -> `references/self-hosted-program-vetting.md` section 0.
   - *Self-hosted bounty paying a project token: also verify the operator.*
     Check domain age with RDAP, reconcile the legal entity across terms,
     whitepaper and investor deck, identify the founder, cross-check the PDFs'
     own numbers, verify the contract on Sourcify, date the PGP key, and check
     holder concentration. Recipe: `references/bounty-program-verification.md`
     → Operator / company legitimacy check. Report "real product" and "able
     to pay" as two separate verdicts.
   - *Self-hosted bounty with a public payout ledger: price it from the ledger,
     not the tier table.* A page that publishes machine-readable history (for
     example `/api/bounty/payouts` with `totalUsd`, `count`, `received` and a
     per-report `usd` column) lets you re-derive the headline instead of
     repeating it: check the stated total against the sum of rows, then
     compute paid-over-received, the median, the maximum actually paid, the
     share at the minimum tier and the day-one share of all money. A program
     advertising "up to $500" whose 107 payouts top out at $150 with a $5
     median is a micro-bounty program: say so before the operator spends PoC
     time. When the policy says impact is judged by "the funds that are really
     at risk today", check live balances and transaction counts before
     pricing the hunt. Recipe: `references/bounty-program-verification.md` →
     Self-hosted bounty payout ledger and explorer liveness.
   - *Self-hosted bounty terms drift: version the policy before trusting the
     current page.* Fetch archived snapshots
     (`https://web.archive.org/cdx/search/cdx?url=<policy-url>&output=json`)
     and the GitBook page's embedded revision timestamp. A newly added
     submission fee, a tightened KYC threshold, or a changed Telegram handle
     between versions is a terms-drift finding: quote the old and new terms
     with their dates. When two official pages name different submission
     handles (bounty policy versus security page), treat it as a channel
     conflict: verify through Discord or the founder's X before paying any fee
     or sending report details. WHY: a fee plus a handle change in the same
     revision is the shape of a compromised or repriced program, and the
     current page alone cannot tell you which one.
   - *Self-hosted bounty with no payout ledger: settle "does it pay" on the operator's public trail.* Read the repo's issue tracker for an unpaid-report thread: a credited finding whose payment details were posted and never answered is a payout failure, not a formatting complaint, and an open one outweighs a "researchers have been paid" line in the docs. Date that line with `git log -S "<sentence>" -- SECURITY.md` and compare the two. Check the channel the policy promises: `gh api repos/<org>/<repo>/private-vulnerability-reporting` returns `{"enabled": false}` when the private-report link on the security page is dead, `/.well-known/security.txt` names the canonical contact, and a past SMTP `550 No such user` is evidence while the current state stays unverified because outbound port 25 is often blocked. Report "product real" and "able to pay" as separate verdicts.
   - *AI-agent / agentic-product bounties: mine the product's own security docs
     before recommending a hunt.* Fetch the public threat-model and defense-layer
     pages, the layer detail pages they link, and the program's
     scenario-to-severity examples. Two outputs: a concrete attack-surface map
     (which layer is a real boundary versus a tripwire, which env flags and
     policy exemptions can fail open) and an explicit "not a bug" exclusion
     list. The exclusions are the higher-value output, they stop the user
     burning time on patterns the program pre-rejects. Lead with scenarios
     whose tier is a fixed amount rather than "negotiated, up to $X".
     Recipe: `references/bounty-program-verification.md` → AI-agent bounty
     scoping.     Convert each documented exclusion and each still-open maintainer
     issue about the same weakness into a negative-control probe before
     proposing a report; an acknowledged issue is known ground, not a payable
     finding. Read the product's public incident history the same way: a
     protocol that already lost funds to a class the program now prices makes
     that class duplicate-prone, so date each incident and treat it as the de
     facto known-issues list when the policy publishes none.
     Probe construction and oracle discipline:
     `references/bounty-program-verification.md` → Negative-control probe
     discipline.
   - A source-tree hash match (for example HEAD:contracts == audit commit:contracts) does NOT prove deployed bytecode matches the audited artifact. Deployment JSONs can be refreshed after a review even with zero source changes. Resolve diamond facets read-only from the authorized proxy, compute raw and metadata-normalized keccak256 of live code, and compare to both the audited-commit artifact and the post-audit HEAD artifact. Record which one matches. Drift that equals HEAD is a code-provenance or audit-coverage drift result, not by itself a vulnerability, and the facet addresses are usually not independently in scope.
  - An Immunefi program's "Audits" table can be stale and list fewer reports than the project's own audit index. Cross-check the project docs audit page before calling a target "unaudited" or scoring it as having no top-tier audit; the docs can add Certora/Cyfrin/Quantstamp reports absent from the Immunefi table. The program page's `knownIssues[]` array in the Next.js flight data is also more complete than the rendered, repeated tables: unescape `\"knownIssues\":[` and `raw_decode` it, and compare its last-updated date with the docs audit list before treating the blacklist as current. Enumerate the repo's own audit folders too: a curated skip list can omit PDFs that are not linked from the docs index, and a finding already published in one of those PDFs is excluded even when it is absent from every blacklist. Rebuild the do-not-report list from the actual PDF directory before proposing a hypothesis.
  - Unknown fine print (prize currency, dates) → one targeted web_search on
     `<program name> rewards paid` / `creator program details`.
      - *Mantis bounties expose the full scope for free:* when given only the base `/bounties` page, fetch `https://mantis.inverse.finance/api/v1/bounties` first to enumerate `bounties[]` (each with `slug`, `status`, `rewards[]`, `assets[]`, `knownIssues[]`), then `.../api/v1/bounties/<slug>` for the full program terms (`inScopeRules`/`outOfScopeRules`). The slug is the last path segment of a bounty URL (`/bounties/<org>/<slug>`). Use the API instead of scraping the JS-rendered page, count only `assets` with `inScope: true` for the real scope size, and treat `status: "published"` as the accepting-reports signal when the UI sits on "Loading...". Classify `knownIssues[]` before quoting a bug count: they can be real disclosed bugs OR a blacklist of report patterns the program refuses to pay for. Taxonomy and API recipe in `references/bounty-program-verification.md`.
- *Listing/aggregator pages are stubs, not sources.* A shared listing link
     (e.g. hacklist.io) carries a title, one blurb, a deadline and an "Apply
     Now" — no real terms. Regex every `href=` out of the fetched HTML, keep
     the external ones, and fetch where they point: the organizer's own page
     (foundation site, devpost.com, application form). The blurb locates the
     program; it never settles eligibility. Ambassador directories are the
     same shape: a page that calls itself an "unofficial directory" in its
     footer is a one-screen summary, so follow its outbound link to the
     company's own `/ambassadors` page for tasks, and if that page still
     states no rate, "rate not stated" is the label while the Typeform is
     the only gate you can read.
   - *Rebuild a time-windowed aggregator digest from the platform's change
     feed, not from the post's headline counts.* `https://bugbounty.fyi/changes`
     and `/changes.rss` each cap at 100 events; walk `?page=2`, `?page=3` until
     timestamps pass the post's UTC window, dedupe overlapping rows, and regex
     `<li class="row-link...?</li>` for name, `datetime=`, pill class
     (`Launched`, `Back`, `Scope −`, `Raised`, `Closed`), platform and
     description. Check the post's counts against the feed and say plainly when
     "1 back open" or "1 big scope drop" maps to several rows. Why: the
     digest's counts are editorial while the feed holds multiple matching rows
     in the same window. Recipe in `references/bounty-program-verification.md`.
   - *DoraHacks-hosted programs: read the `/detail` route and the linked
     organizer rules thread, not only the base event URL.*
     `r.jina.ai/https://dorahacks.io/hackathon/<id>/detail` carries the rules,
     tiers and any dated update banner, such as a qualification-window
     extension. The base `/hackathon/<id>` redirects to `/build` and shows the
     event timeline, deadline and hacker/build counts, which double as a scale
     signal. Follow its "Official Program Rules and FAQ" link to the
     organizer's forum for payment rails, payout timing, anti-cheat and
     identity gates the event page omits. Attribute each date to the route
     that states it: an event submission deadline and a program qualification
     window can both be live and different.
   - *Discourse organizer forums: read the JSON endpoints, not the rendered
     topic.* `https://<host>/search.json?q=<term>` enumerates posts across the
     forum and `https://<host>/t/<id>.json` returns every reply with cooked
     HTML. A Jina or plain HTML read shows mostly the opening post, so staff
     answers to country, payout, KYC, eligibility and withdrawal questions
     hide in later replies. Batch a few targeted searches (`country`, `payout`,
     `withdraw`, `bank account`, `identity verification`) instead of guessing
     that no policy exists. When the only official answer routes the question
     to a private DM, keep the verdict as unconfirmed and hand the user a
     ready-to-send private message. Never turn silence or a private-channel
     referral into either "eligible" or "ineligible".
   - *Competitions: the rules page overrides the overview.* Devpost overviews
     summarize eligibility ("all countries, excluding standard exceptions")
     while `<host>/rules` carries the actual gates — org membership (e.g. the
     sponsor's partner network), named country exclusions, required submission
     fields, exact dates, credit expiry. Curl /rules directly; it is
     server-rendered.
     *FAQ accordions hide their answers in the page payload.* On frameworks
     that render `<h3>` questions with collapsed regions, `innerText` shows
     only the questions. Grep the raw HTML for `question:"<exact question>"`
     and read the paired `answer:` string to extract every FAQ answer at once
     instead of clicking each accordion in the browser. Why: gates such as
     mandatory public posts, allowed tools, voice rights and entry limits live
     in those answers, not in the visible summary.
     For "worth it for a newbie" odds on a recurring
     competition, the prior edition's funnel is the base rate (recipe in
     promo-deal-verification → references/competition-odds.md).
     *Interactive AI red-team competitions:* a contest that scores verified
     agent actions is neither a report bounty nor a normal hackathon. Separate
     three access states before calling it open or closed: public pages,
     account entitlement, and invite. A single-page app can serve `BETA = true`,
     a waitlist form and `{"error":"not open yet"}` on its board API while the
     current client treats every new signup as invited (`betaAccess()` returning
     true). Fetch the build-hash bundle, read the access function and the
     post-signup route guard, and keep the gate as unverified until the operator
     signs up when the code says accounts are in. Read the "what you write"
     clause and the send rule in the same pass: entries are often the dataset,
     and a human-send rule rules out any MCP or browser connector that plays for
     the operator. Recipe and checklist:
     `references/ai-redteam-competition-vetting.md`.
     *Client-side registration dialogs:* when a "Register" or "Apply" control
     is a `button` with `aria-haspopup="dialog"` / `data-slot="dialog-trigger"`
     and grepping the raw HTML finds no external href, do not report "no
     application link". Open the page in `browser_exec`, click the control,
     then read `document.querySelector('[role=dialog]').innerText` and map the
     fields with `[...d.querySelectorAll('input,textarea,select')].map(e =>
     ({name: e.name, type: e.type, placeholder: e.placeholder, required:
     e.required, label: e.labels?.[0]?.innerText}))`. The dialog's select option
     list is authoritative for target/category availability: compare
     "Fully Booked" markers in the landing cards with the dropdown before
     telling the operator a named target is still enterable. Consent checkboxes
     and identity gates (platform handles, country list) live only in the
     dialog, so include them in the verdict's hard gates.
     *Submission-portal reconnaissance*: the organizer's submit domain often
     publishes `/llms.txt` (deadline, gallery, rules routes in one file) and
     `/sitemap.xml` (per-entry detail URLs = an exact live field count);
     fetch both before quoting odds, and prefer the browser tool when those
     hosts sit behind Cloudflare/Vercel challenges. Recipe in
     promo-deal-verification → references/competition-odds.md.
   - *Item lists may live on another route.* A "Read All N" link on a grant
     page can be an `<a>` that navigates (check `location.href` after the
     click); read the destination as `main.innerText` slices when the text
     runs long (30K+ chars).
   - *Embedded CRM forms (GoHighLevel and similar):* a static landing page
     can hide the whole submission form behind an iframe. Grep the raw HTML
     for `<iframe data-src=` / `data-form-name` and for `<link rel=preconnect>`
     pointing at a CRM host, then curl the widget URL directly and strip
     `<script>`/`<style>` before extracting text. Every field label, input
     name, placeholder and required flag is in that server HTML: this is how
     to read what a report form collects (wallet address, handles, email,
     upload caps) without rendering or submitting anything. Note the host:
     data going to a third-party CRM rather than the project's own domain is
     a fact to state in the verdict.
   - *Href-less Submit or Apply buttons:* when the control is a `<button>`
     with no href and clicking it opens no dialog and no input fields, fetch
     the page's own JS bundle(s) (`src="...js"` in the raw HTML) and regex
     `https?://` URLs for a survey/form host and an FAQ doc. Why: the real
     application route is compiled into the bundle while the rendered page
     only says "submit as instructed"; a nav-style button often just
     scrolls, so DOM inspection alone yields no link. Report any login gate
     on the found form as a hard gate.
   - *Embedded application components in the Next.js app router:* an "Apply
     now" control can be an anchor to `#apply` whose target renders as an empty
     placeholder for a logged-out visitor. Before reporting "no form", grep the
     raw HTML for the flight payload (`self.__next_f.push`) and read the
     `component` / `props` object. A component name with a `surveyId` proves the
     form is an embedded widget; the lazy chunk can 404 or refuse to mount
     without a session. Treat the login as a hard gate, mark the field list
     unverified unless the survey API is public, and do not conclude the
     program has no application route. Why: the rendered DOM shows a
     placeholder while the real form exists behind auth.
