---
name: bugbounty-target-selection
description: "Use when choosing a bounty target or platform: gates, scope."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [BugBounty, TargetSelection, Recon]
---

# Bug-Bounty Target Selection

Choosing WHERE to hunt matters more than hunting harder. A third-party list or
PDF draws you to a target; verify it on the platform BEFORE investing days.

## When to Use

Load this before starting work on any bug-bounty target, and whenever you are
tempted to invest in a program drawn from a list, PDF, or aggregator. Use it to
check the reputation gate, scope accessibility, and audit depth FIRST, so you
don't sink days into a target you cannot submit to or that is already audited.
Also load it when the operator drops a product site, app, or company URL with no
program attached: the task there is a passive surface profile plus a watch or
not-watch verdict, not a hunt (see "No program yet" below). Load it as well when
the ask is a platform landscape or alternatives beyond the usual five, or when a
new bounty platform needs a live/dead check before any programme is read.

## Start from the workspace's own work ledger

Also scan the newest `<audit-root>/*/engagement-status.md` and
`<audit-root>/target-scan-*/P0-GATE-SHEET.md` by modification time and read
their `Next` / `target baru` sections before ranking. The verdict register is
append-only, not chronological; it can name an older active candidate while a
newer target already sits in P2 or P3 under another engagement's status file.
Do not start a "new" target until that scan is clean. WHY: a stale register
entry sends the session to the wrong codebase and wastes the target-selection
pass.

That check is mandatory before NAMING a target in chat, not only before cloning
it. A monitoring feed surfaces programs by listing recency, not by work status,
so a three-week-old listing from the feed can already be parked with a full
verified negative. Grep the register and list `<audit-root>/<target>/` before a
name enters a recommendation; a scan result without that check is a guess, not
a shortlist. When the register file is too large to patch, its newest verdicts
can live in `bounty-target-verdicts/references/`, so list that directory too
before concluding a target is absent. WHY: a program that looks fresh on the
feed is exactly the case most likely to have been worked and parked, and
re-proposing it burns the operator's trust in the whole scan.

A gate sheet's cross-check is not authoritative. When the scan marks a target
GO, open that target's own `engagement-status.md` and newest `PASS*`,
`VERDICT*` or `result.json` before ranking. A target directory whose status is
newer than the scan overrides the scan. Treat the scan as a lead feed: it can
pass the repo gate and still miss that a later P2/P3 pass already exhausted the
target. WHY: the scan's cross-check table can be stale while the target's own
status file is current, and starting from the scan re-clones dead code.

Check `references/campaign-ledger.md` first for targets already driven to a
verified negative, then confirm the on-disk artifacts still exist. The verdict
register (`bounty-target-verdicts/SKILL.md`) is the second ledger: entries sit
inside aggregated sections such as `other parked targets`, and the file runs to
hundreds of KB, so grep the project slug and read the whole matching section
together with its heading, not the first snippet, before calling a target fresh. Before
cloning or scouting any target, list `<audit-root>/<target>/` for a
`VERDICT*` or `*TRACE*.md` note, prior repo checkouts and PoC/harness files. A
parked verdict backed by invariant traces is a completed engagement: report it
instead of re-cloning or repeating the same campaign, and clean up any duplicate
checkout you created. If resuming that work, re-read the current program page
before relying on the old verdict — gates such as KYC can change after it was
written.

On a recheck, diff the full program-rules prose, not just the structured gate chips and `updatedAt`. A program can add a named list of common findings that are out of scope, or redefine severity and trusted-role exclusions, while every chip and the metadata date stay identical. Read the long rule strings in the page payload and compare them with the prior recon note before re-endorsing a parked target. WHY: the chip diff reports "nothing changed", but the exact hypotheses behind the old traces can have become unwinnable, and re-running the same campaign would spend days on reports the program now refuses to pay.

When asked which targets from a list have NOT been worked on, never answer from
recollection. Scan the Hermes session DB read-only, then corroborate with the
audit tree:

```python
import sqlite3
c = sqlite3.connect('file:C:/Users/<user>/AppData/Local/hermes/state.db?mode=ro', uri=True)
rows = c.execute('select m.session_id, m.role, m.content from messages m').fetchall()
# per target: case-insensitive aliases -> hit count, distinct sessions, sample user turns
```

Exclude the current session id from the DB scan before counting hits. The user's own list or question injects every target name into this session, so including it inflates every target to a recent hit and hides the real history. Identify the current session from the conversation's own messages, then group the remaining hits by session and role before corroborating with artifacts.

Follow with an inventory of the audit workspace (`E:/audit` on this host): a
cloned repo plus a PoC, harness or verdict note means the target was really
worked; one or two mentions inside a research PDF or an aggregator post mean
it was only scouted. Report the two buckets separately and name the artifact
that justifies each classification.

Use program-specific phrases when scanning, not bare brand words. Short or
common names generate substring false positives (`raac` inside an unrelated
Android class name, `exactly` as ordinary English), so corroborate every hit
with an artifact path before calling a target worked on.

## Triage a high-TVL new-listing feed before vetting

A DefiLlama "new protocol, TVL > $1M" feed is a lead feed, not a target list.
TVL is not a filter: most entries are one of three non-targets. Bucket every
entry before spending time:

- **Codebase or team overlap**: a deployment of a protocol already worked in the
  register. Detect it from the protocol's twitter handle or `parentProtocol`
  matching a known team, or an explicit "fork of / powered by / built by" in the
  description. A new name backed by an old team is a new deployment, not a new
  codebase: check the register entry for that team first, then treat it as
  worked unless the deployed code differs.
- **No active program**: no platform lists the protocol and no self-hosted bounty
  is published. Not a candidate until a program appears.
- **Toolchain mismatch**: the chain or language is outside the installed EVM /
  Solana stack (Canton, Pharos, Stellar, Sui Move). Park the HUNT with the named
  missing toolchain, but for Sui do the read-only package profile first: module
  inventory, package version and scope-vs-docs ID drift need no local toolchain
  and decide whether the target is a full protocol or a wrapper. Recipe:
  `references/sui-package-recon.md`.

Only the remainder is a candidate, and it still needs a scope check. A program
whose name matches the protocol does not mean the new product is in scope: a
bridge or vault absent from the listed assets is a name match, not coverage.
Name match -> open the scope table -> look for the product's own contracts or
addresses -> only then rank it. `references/program-recon-and-fork-tests.md`
has the targeted HackenProof lookup for a single protocol.

## Query public report corpora before choosing a target

A disclosed-report corpus such as POJIA (https://cve.pojia.ai) is a fast
pre-filter for which bug classes and weaknesses have actually paid in a
program. Query it for discovery paths before scouting code, then apply the
gates below. The REST/MCP recipe, verification caveats and the live-stats
check live in `references/public-report-corpora.md`.

Treat the corpus as a lead source, not evidence. Annotations can be
model-generated and most corpora serve excerpts plus links, so open the
original report and carry the pattern forward only as a hypothesis. Verify the
corpus's own live stats endpoint instead of repeating counts from the post that
advertised it.

## Sweep public PoC repos before choosing a hypothesis

A newly promoted program draws agent-driven hunters within days, and they
publish. Before picking a hypothesis, search GitHub for the protocol name and
each named component combined with `bug-bounty-pocs`, `poc`, `frontrun-poc`,
`exploit`: read every hit's README, its commit dates and the exact upstream
commit it targets. Findings already posted are burned: either they were
submitted first (duplicates pay nothing automatic under a first-wins rule) or
they are public before submission (a known-issue argument). Use the repos to
learn which surfaces the herd is farming and cross those exact root causes off
the list, not to re-derive them. Why: three public PoC repos appeared within ten
days of one program's docs update, two of them describing the same
permissionless-resolver shape, and reading them removed the surface they had
already burned.

Date the program's rules from its docs repository, not the page's
`dateModified`. When the docs are public,
`gh api 'repos/<org>/<docs-repo>/commits?path=security/bounties.mdx'` returns
the framework's change history: when the duplicate rule, KYC clause, reporting
channel or severity matrix moved. A rule change resets which reports are still
winnable, and the span from first to latest commit tells you how long the herd
has had the target.

Treat a public security-fix commit as a known-issue marker with a date. A commit
message that names a ticket and describes the fixed class (`fix: sweep ERC20
residue ... (DEC-2400)`) is a dated internal record: that exact root cause is no
longer payable, whatever the deployed code still does. Read it for the sibling
entry points the fix did not touch, and check whether the fix is deployed (the
body often says the artifact is unreleased and will ride the next redeploy),
because the live version still carries the path while a report of it is a
duplicate.

## Compare a long list on toolchain fit

When the ask is a comparison rather than a single pick, rank on four columns:
fit with the tools actually installed, gate and fee to submit, freshness versus
competition, and whether the payout mechanic pays the impact the operator cares
about. Put the per-row caveat beside the score: audit depth, KYC at payout,
submission fee, known-issues exclusions, mainnet-testing bans. Deliver the
matrix in chat plus one durable markdown file and a CSV, then numbered next-step
options. For a platform-wide list of 100+ rows, put the full table in a
sortable/filterable HTML pane (open it with the desktop preview tool) and keep
the chat to the summary, the top rows and the caveats; a 100-row chat table is
unreadable.

When the operator answers that menu with several numbers or letters, execute every
selected item to completion in the same turn before replying, in the order given. When one selected item is a long independent read-only source review, dispatch it as a background subagent immediately, complete the deterministic local work such as guard setup and liveness checks while it runs, and combine both results in the final report. Do not poll the child transcript or block the whole answer on the slow pass.
Write the deliverable in casual Indonesian without em-dash. Before delivering ANY
Indonesian artifact (comparison matrix, verdict, ledger note or result file),
grep the file for non-Latin characters, doubled words, stray caret or bracket
markers such as `^{+}`, and leaked template or placeholder syntax: generated
generated Indonesian reports can leak stray CJK/Japanese glyphs, duplicated or concatenated
  tokens, stray English words, missing spaces where two Indonesian words were
  concatenated, leftover `${...}` fragments and failed-patch markers, and a broken
  character in a reward figure or path makes the report look unreliable.
before the file is handed over.

When the platform exposes its own list API, rank from that data instead of the
rendered cards. Derive `findings / days live` as a competition-saturation proxy,
then combine with freshness, pot size and the severity tiers that actually pay;
aggregate reward tiers over all in-scope asset groups. Present the score with the
caveat that a low finding rate can mean a hard or non-paying scope, not an open
field. Cantina's endpoint and the streamed-payload field map are in
`references/program-recon-and-fork-tests.md`.

## Read the in-scope surface type and AI clauses before ranking

Open the in-scope asset groups, not just the pot: a top-paying program can list
only website / web-app / API assets, which disqualifies a Solidity-only operator
regardless of reward size. Read each asset group's `outOfScope` flag and its
asset names/descriptions, then match the surface to the operator's toolchain
before scoring. Why: a large pot on a web-only scope wastes the whole deep-dive
budget.

For HackerOne, read the daily `arkadiyt/bounty-targets-data` feed and select the
team by `handle`. Its `targets.in_scope` and `targets.out_of_scope` arrays carry
`asset_identifier`, `asset_type`, `eligible_for_bounty`,
`eligible_for_submission`, `max_severity` and `instruction`, which keeps the
full asset list checkable against the page's own asset count. Read bounty
eligibility separately from submission eligibility: an in-scope asset with
`eligible_for_bounty: false` accepts reports but pays nothing, so rank it as
watch-only. Check the feed's own commit date before relying on it, and read
named known-finding tables from the program's policy prose, not from the asset
flags. Recipe: `references/program-recon-and-fork-tests.md`, section "HackerOne
scope from the daily feed".

When a scope lists npm packages and GitHub repositories as separate assets, treat each as its own grant. If a package's metadata points to a private or 404 repository, fetch the registry tarball (`https://registry.npmjs.org/<pkg>/-/<name>-<version>.tgz`) as a source proxy, but do NOT assume its version matches the named GitHub repository: clone that repository and read its `package.json` before claiming coverage. A clean review of the npm release says nothing about an older in-scope GitHub revision of the same package name. WHY: the two assets can be the same library at different revisions, so reviewing the wrong one produces a confident but unpayable verdict.

A repo-level scope URL is not a file-level grant. Read the program's OUT OF SCOPE
tab and match the candidate file path before deep work: an in-scope monorepo can
exclude `src/periphery/*`, rewarders or `src/testnet` while the root URL stays
listed. An excluded file is unpayable regardless of how good the bug is. WHY:
the scope table lists the root, the exclusion tab lists the carve-outs, and only
the page shows both.

A repo URL can also be narrower than the tree in the other direction: when the
asset description names only three sub-protocols, a fourth in-scope-looking
directory in the same repo is ambiguous, not granted. Do not spend deep-dive time
on the unnamed module until the program confirms it in writing. Why: a monorepo
whose description names Liquidity, Lending and Vault still contains a DEX tree;
the prose is the grant, and a correct bug in the unnamed module can be ruled out
of scope after the PoC is built.

When the scope URL pins a repository revision (tag, branch or commit), that
revision is the payable code. A defect that exists only in the deployed build
while the pinned revision already carries the fix is a portfolio sample, not a
submission: do not spend deep-dive time on bytecode-vs-repo divergence unless
the program also names deployed addresses. Read the ref in the scope URL, not
just the repository root. WHY: a program can scope the fixed revision while the
live deployment still runs the older bytecode, so a technically correct bug has
no payable path.

Check the program rules for AI/automation eligibility clauses. Some programs
state that unverified AI-forwarded reports are spam, that the fee is forfeited
for them, that AI assistance must be disclosed, and that a finding without human
review is ineligible. Treat that as a fee-risk gate: keep PoCs local, verify every
function, address, code path and exploit step against deployed code, and require
human review before any submission. Why: the fee is non-refundable on those
programs, so an agent-drafted report can cost money and pay nothing.

Read the communication and identity clauses at the same time. Some programs
require every question to go through the platform's report thread, forbid
contacting the project team through support, social media, or email, and require
the email registered with the platform. A direct outreach or a second email can
disqualify an otherwise valid report, so route all contact through the platform
and never ask the project team for scope confirmation outside it. Why: the
program treats off-platform contact as a disclosure or policy breach, not as
diligence.

Use an aggregator's one-line program metadata (rep requirement, PoC flag,
submission fee, submission count, total rewards) as a FAST PRE-FILTER across a
long list, then open the official program pages for the finalists. Aggregator
metadata is a bucket, never the last word: some slugs 404 or omit the gate, so
an absent field means unknown, not zero. On Immunefi the program JSON `features`
can expose `Pay to Submit` and `Pay to Mediate - No Free Mediations` even when the
public page shows no fee: quote exact aggregator amounts as caveats, not facts,
and treat no-free-mediation as an extra dispute cost. The same JSON carries an
`audits` array and `pocPerTypeAndSeverity`; use their counts as a fast
audit-depth and PoC-burden prefilter before opening every finalist page.
For the full Immunefi program list in one fetch, the HackenProof public
program-list filter recipe, escaped JSON snapshots on other platform pages, and
the deployed-contract fork-test recipe, see
`references/program-recon-and-fork-tests.md`.

Do not rank freshness by `updatedDate`. A platform-wide metadata refresh touches
most programs in the same week, so a 151-program list can show nearly every entry
updated within seven days and the field stops discriminating. Rank by
`launchDate`, then confirm real new surface from each asset's own "Added on" date
and the repo's commit history. The `featured` tag `Launched Recently` is stale
the same way: multi-year programs carry it, so compute days since `launchDate`
and treat the tag as decoration. When the ask is "which programs are most
updated", sweep every scope page and rank by the newest per-asset `addedAt`,
counting only `smart_contract` assets and resolving the explorer host to a
chain/language; recipe, batching and 429 handling are in
`references/program-recon-and-fork-tests.md`, section "Rank a whole platform by
scope freshness".

Treat that ranking as a changed-surface map, not a to-do list. Run the workspace
ledger, verdict register and artifact inventory before recommending any row as
fresh: a top entry by `addedAt` is often already parked with a verified
negative, and handing it back as "new" spends the next session re-deriving a
dismissal.

HackenProof has no per-asset `addedAt`: its scope table lists targets without an
Added-on date, so `lastUpdated` is the only platform date signal available. When
asked for the most updated scopes there, sweep the public list by `lastUpdated`,
state plainly that it is a metadata field which can be bulk-refreshed, cross-check
`startDate` to separate genuinely new listings from refreshed old programs,
classify rows by in-scope surface type, and give the toolchain-matching entries
after the top ten. Read each finalist's gate from its own program-page Nuxt
payload, not from the headline card fields. The list-sweep decoder and its
pitfalls are in `references/program-recon-and-fork-tests.md`, section
"Whole-list sweep from the SSR Nuxt payload".

When the request is phrased as a month ("bounties from November"), answer in two
cohorts before ranking: `updatedDate` (the bulk-refreshed set, often nearly the
whole platform) and `launchDate` (the actual new-listing set, often one or two
programs). State both counts and which one is the real freshness signal; do not
present the refreshed set as new programs.

Before calling a fresh listing unaudited, open its known-issues repo tree. A
program 17 days old can already carry five reports, including a public contest on
the exact code:

```bash
gh api "repos/<org>/Known_issues/git/trees/main?recursive=1" --jq '.tree[] | select(.type=="blob") | .path'
```

Audit PDFs sit in firm-named folders (`zellic/`, `sherlock/`, `other/`). Count
them before ranking; a listing date is not an audit date.

## Verify the reputation gate on the PROGRAM PAGE, not a list

Third-party lists and PDFs publish stale/optimistic reputation requirements.
Always open the program page and read the real "Reputation N points required".
Verified example (Nov 2026, HackenProof) vs what the list claimed:

| Program | Real rep | List claimed |
|---|---|---|
| RedStone | 150 | ">50" |
| GMGN, Starknet Web&SC/Staking, XT, Gate US, Turbos, NAVI | 100 | ">50" |
| Rhea, Arcadia, WhiteBIT | 50 | "11-50" |

Your rep must be >= the requirement to submit. A missed gate = zero payout for
 the whole engagement. Factor rep INTO target choice, not after.

Before recommending rep grinding to close a gate gap, check profile-completion points first. HackenProof's Points Guide grants up to 80 extra reputation points for avatar (30), country (10), bio (20) and social links (20), which can clear a 150 gate from 80 with zero hunting (verified 2026-11-27 at `https://docs.hackenproof.com/bug-bounty/reports-basics/points-guide.md`). Public pages do not show whether those points count toward a program gate, so tell the operator to check the dashboard number after completing the profile instead of asserting it. Resolved reports pay +10 Low, +30 Medium, +50 High, +100 Critical; Informative +2, Duplicate +5, N/A -5, Spam -20.

Do not deep-dive a program whose gate you fail, even to "bank" a finding for
later: most rules require the report within 24 hours of discovery, and the gate
blocks report creation, so a finding made below the gate can never be submitted
on time. Deep work below the gate is not deferred work, it is work that cannot
be reported at all. Say that plainly in the verdict instead of offering a
pre-hunt.

Read the gate from raw HTML when the reader drops it: a Jina-rendered program
page can carry the full policy yet omit the sidebar requirement chips
(Reputation, identity, paid-report rules). Fetch the page directly and grep the
`<dt>...</dt><dd>...</dd>` pairs, for example the `<dt>Reputation</dt>` chip
followed by `50 points required`. Why: a gate absent from rendered text means
unknown, not "no gate", and it decides eligibility before any code work.

On HackenProof the same raw HTML carries a devalue-encoded Nuxt payload whose
fields are integer indices into a flat array; decode it to recover
`minReputation`, `kycRequired`, `pocRequired`, `submissionFee`, `maxReward`,
`startDate`, `endDate` and `repoLink` when the reader drops those chips. Recipe: in the opportunity-vetting skill's bounty-program-verification.md,
section "HackenProof program pages".

A pasted `dashboard.hackenproof.com/user/programs/<slug>` URL that redirects to
`/login` is not a blocker and not a reason to ask for credentials: the public
`hackenproof.com/programs/<slug>` page serves the same program dict, so vet from
that and note in the deliverable that the login wall was bypassed by using the
public route.

Some platforms gate at the ACCOUNT level, not the program level, so no
program-page chip reveals the blocker. Read the platform's access ladder docs
and the program page's own "cannot submit yet" banner before ranking anything.
A list of live programs on an invite-only network is a watchlist, not work
today: a lowest-rung account sees the listing but not the scope, reward table
or report form. Manual promotions with no published threshold are a hard stop,
not a grind target. WHY: deep work below the submitting rung yields a finding
that cannot be filed, and most policies require the report soon after
discovery.

Treat a platform's KYC filter as a fast prefilter only, never as proof the
scope is open. A program can pass `kyc=false` while its Program Rules require
KYC plus at least one paid Medium-or-higher report to unlock the code. Grep the
finalist page text for `KYC`, `paid report`, `access to the code` and
`permission` before ranking it. Why: structured filter chips encode metadata,
while scope-access conditions live in free-text rules and can block every
submission until satisfied.

## Find the right program, and read what the reward mechanic rewards

- Program slugs follow the *program*, not the protocol: `<platform>/programs/<protocol>` is often a 404 because the deployment sits inside an umbrella program named after the chain or ecosystem. Search by chain/ecosystem name, then expand the scope table ("Show all targets") and read any **Additional Scope** clause — it frequently extends coverage to the docs' address-book link listing ALL production deployments, so the visible core list is only a subset.
- Calibrate any slug-status sweep with a known-good slug AND a bogus control before calling programs live or dead. Some bounty platforms answer HTTP 200 with a 'Page not found' body for every slug, while others return a real 404, so a status-only probe either invents programs or misses them. Read the rendered program list on platforms that return 200 for everything. WHY: the status code is platform behavior, not program liveness, and ranking from an uncalibrated sweep sends the operator into accounts or code for a target that does not exist.
- Rank finalists by VERIFIED paid history, not the headline maximum. An Immunefi program page embeds `performanceMetrics.totalPaidAmount` and `totalPaidReports` in its escaped JSON, so one fetch per finalist returns what the program has actually paid. Cantina and Sherlock pages publish no paid total, and a local snapshot's `payout` field is usually the pot or cap rather than an amount paid. Read the pair together: many submissions beside a near-zero paid total means the program is unproven whatever its cap, and a thin paid total across many reports means most reports were rejected or paid in the lowest tier. Why: among candidates at the same headline cap, one showed $2.7M paid across 49 reports while another showed $0 across 58, and only the first justified a deep dive.
- A retired paid bounty remains in aggregator lists and X roundups long after
  it stops paying. Read the program's own doc for "ended / no longer pays" and
  the platform changelog for paused or removed status before ranking an entry
  as available. A closed program with a referral tail is not a bounty.
- Verify the rendered program status and the file-level exclusion list on the
  official page before any audit. A list or aggregator `status` enum can lag and
  `endDate` can be a plan date: a page showing FINISHED or PAUSED, or an OUT OF
  SCOPE tab naming the exact file, makes the target unpayable no matter how
  clean the bug is. When the payload says LIVE but `endDate` is already past,
  treat the program as unconfirmed: check the page's own banner and recent
  submission count, and tell the operator about the date conflict before deep
  work. Check both for every finalist, and re-check them when
  batching candidates from a list. WHY: a whole audit pass on a closed program
  or an excluded periphery file produces a portfolio sample, not a submission.
- Verify the submission host, not only the status enum. A live API listing can
  coexist with a page banner such as "Migrated to Clarion"; the old platform may
  still show the program while intake has moved. Open the page and confirm where
  reports are actually accepted before deep work. Why: a valid finding submitted
  to the retired host is not paid.
- A reopen announcement is a lead, not a green light. Verify live status on the
  platform and confirm with a submission timestamp after the reopen; if the
  scope is hidden behind an application, park the target until approved rather
  than scouting blind.
- Read the reward mechanic as a hunting hint. A program defining the damage baseline in a specific way — e.g. "maximum reward = 10% of funds directly affected, calculated from the circuit breaker's maximum withdrawal limit; if the bug BYPASSES the circuit breaker, funds affected equals the TVL" — is telling you which bug class pays: anything that moves value out while skipping the rate limiter. Definitions like "significant freezing of funds for >1 year" also pay; read them as target classes, not fine print. When the table applies modifiers,
read whether they multiply, then price the finding with the subset you can
defend and name the fallback tier: a defensible low tier beats a flattering
stack the reviewer rejects.
- Read the known-issues list before hunting (usually an `<org>/security` repo, e.g. `KNOWN_ISSUES.md`): your intended surface being absent from it is a reason to invest, and the *neighbourhood* of a disclosed issue is where variants live. The list often lives ON the platform page itself (e.g. Sherlock's "Previous Audits" section), scrape it there even if the linked repo 404s (private). When the program links audit PDFs as known issues, also read each report's conclusion and its paragraph about issues noticed outside audit scope: acknowledged residuals and out-of-scope observations are rejection-prone, so a report built on one must add a runnable, unprivileged exploit with quantified loss, not restate the auditor's note. Extract every linked PDF with `pdftotext -layout <report>.pdf <report>.txt` and grep the mechanism you derived from source before drafting a report; a derived issue that matches an acknowledged finding is a verified negative, not a new submission. When the extracted findings table collapses its columns, attribute each finding's status from its own section header (`HAL-001 SOLVED` versus `RISK ACCEPTED` lines), not from the summary table: a garbled table can read as three solved when three were risk accepted, and that split decides which surfaces are genuinely known.
- Read the program's GRADING CLAUSES before deep work and pre-classify your candidate finding classes against them. The trusted-roles clause ("privileged roles are fully trusted... if any privileged role can harm the protocol or the users in any way, it's considered informational") zeroes out entire classes: admin-set oracles/NAV feeds, dormant admin-gated powers (bypass/lock functions), trusted-forwarder bypasses. Check each candidate: can a NON-privileged actor trigger it? If not, it is informational — do not invest or stake on it. For a live role-gated entry point, read the on-chain authority before deep work (Solmate-style `canCall(address(0), target, selector)` plus a couple of random EOAs). If every EOA is denied, a bug inside an admin/decoder component cannot pay by itself: the report must show that an unprivileged address GAINS that capability. Do not spend a stake on a component whose only gate cannot be crossed.
- When the platform program page and the project's own docs disagree on reward
  tiers or submission channel, treat the platform page (the escrow holder) as
  authoritative for submission and do not switch to the project's email until
  the discrepancy is resolved: an email route bypasses the escrow that made the
  target worth selecting in the first place. Record both versions with their
  modification dates and ask for written confirmation. The platform's paid-history
  fields outrank the docs' advertised maximum: a live program showing $0 total
  rewards after hundreds of submissions is unproven regardless of the headline
  cap, and a platform page that omits a maximum does not confirm the docs' number.
- When the program page names chains but the repository docs or deployment page lists more, the program page wins for scope. Do not spend fork time on an unlisted chain without written scope clarification; a correct bug on an unpriced chain is zero payout.
- Treat the program's own address book as a LOOKUP, not as scope, when the terms say so: a registry page can list retired, shut-down and migrated products beside live ones. Select contracts from the named live-product scope and confirm each candidate's production status before mapping its money flow.
- Fork-only evidence clauses pre-kill whole report classes. When the terms demand a fork of the deployed implementation at a recent block, a PoC on mocks, a local redeploy, or storage patched over a production address is invalid. Check also for a named on-chain victim, a control run without the bug, and a ban on impersonating governance or keepers to manufacture the condition, then price the extra fork work before committing.
- A minimum demonstrated-loss floor plus a percentage-of-loss cap (payouts only above a stated USD amount, capped at a fraction of loss, with no Medium/Low tiers) means the reward formula decides eligibility, not the severity label. Compute the funds at risk needed to clear the floor before choosing a bug class.
- Separate the platform from the payer. A platform-hosted program can still pay directly from the protocol in its own token while the platform only triages and mediates; escrow protection and payout liquidity are then different from a platform-paid bounty. Quote the token, chain and payer before ranking. Divide the headline maximum by the token's 24h volume, and compare the live price with the payer's own recent buyback or treasury cost basis: a tier worth a large share of one day's volume is nominal, not cash, and the gap to the payer's own basis is the haircut it is already carrying (recipe: opportunity-vetting -> bounty-program-verification -> Payout asset reality check). Why: a large USD maximum in a volatile project token is not the same exposure as a stablecoin escrow.
- Route by ROOT CAUSE when a protocol appears in more than one program. An app's own program (for example a Mantis bounty) pays for bugs in app-owned code even when the same transaction touches a shared base protocol; the base protocol's own program (for example Yearn Immunefi or Sherlock) pays only for bugs whose root cause is in the shared base. Read the app program's `contactRules` for the exact routing sentence. Do not submit a base-layer bug to the app program, or an app-wrapper bug to the base program: neither pays, and a duplicate ruling on the app side does not transfer. Why: the payer's scope is defined by code ownership, not by where the exploit was observed. Yearn-specific scope, rewards and target selection are in `references/yearn-programs.md`.
- Before deep work on an in-scope repo, search that repo URL across the other platforms. The same code can sit on two programs for months: a repo already under a HackenProof or HackerOne scope has been hunted, and its paid or disclosed reports can make your report a known issue on the second platform even though a duplicate ruling does not transfer. For HackerOne, the per-asset scope CSV published for each team quotes the full scope text and the asset's date and report count, and search engines index it; use that as a lead and confirm live status on the program page. When the repo appears on two platforms, diff the tier tables and the access gates, not only the headline cap: the same maximum can come with fewer payable severities and a stricter researcher gate on one of them. Route to the open, fully tiered program and keep the gated copy as a watch item. WHY: choosing the gated duplicate costs access work for a strictly worse payout.
- Price the submission against the plausible payout: Sherlock stake (~$250/report, refunded if valid), Cantina deposits that are refunded for valid AND legitimately invalid reports (slashed only for spam, low-effort/AI content or inflated severity, see `docs.cantina.security/researchers/participation/deposits`), against floors like the platforms' own minimum for a valid Critical. Look for "Deposit required" on the bounty page and never record a refundable deposit as a sunk fee.
- Compare the percentage-of-funds mechanic and the funds-at-risk needed to hit the cap, not only the advertised maximum: a 20% mechanic halves the required damage versus 10%, which changes which bug classes justify deep work. Read the live balance of each in-scope contract before pricing anything (Blockscout v2 `/api/v2/addresses/<proxy>` `coin_balance` plus `/token-balances`; read the proxy, never the implementation) instead of assuming TVL: when the slice holds less than the damage the floor implies, every real finding pays the minimum, and a floor-sized award against a non-refundable submission fee is a different decision. Funds held off-chain (LP servers, keeper wallets) count only if the terms name them. When severity is defined as a percentage of AGGREGATE TVS instead of one contract's balance, compute the absolute loss each tier demands before scouting: 3% of a stated $10bn TVS is a $300M exploit for a $250k cap, roughly 0.08% of the damage, and High at 0.3% still needs $30M for $50k. If the required loss dwarfs any single in-scope balance, only a cross-integration failure of a shared oracle or library can qualify, so rank the program as low-probability regardless of the headline maximum.
- Economics + life-signs pre-check (deployment TVL vs payout mechanic; frontend banner/news) before any deep work — worked numbers and the full method live in the **evm-bounty-source-audit** skill's economics reference.

## Immunefi scope pages hide most in-scope instances

Read the scope from the page payload before rendering anything: unescape the
`self.__next_f.push` blob, bracket-match `"assets":[`, and take `type`, `url`,
`description`, `addedAt` and `isPrimacyOfImpact` per asset. One fetch returns
every category (Blockchain/DLT, Smart Contract, Web/App) with no tab click, and
`addedAt` is the per-asset "Added on" date that shows which surface arrived in
the latest release. The same fetch on the information page yields
`programImpacts` and the prose reward formulas. Recipe and field list in
`references/program-recon-and-fork-tests.md`.

When the payload is stripped or the table is client-side, the visible asset
table is only the core list. Click the `Show all` button and
extract every `a[href*="etherscan.io/address/"]`, dedupe by address, and walk up
to the card containing `Name` and `Added on`. The `Added on` dates reveal which
contracts came from the latest release. Then open the protocol's own
address-registry repo (`maple-labs/address-registry`, `address-registry.json` is
a good pattern): the program's \"all instances deployed from all factories\"
clause makes those live proxy instances in-scope even when absent from the 40-row
table. Verify new entries with `eth_getCode` on a public RPC
(`https://ethereum-rpc.publicnode.com` works when hosted RPCs return 403).

Validate every scope address before deep work. An EVM address must be 42 characters with 40 hex digits; a 39-digit entry is a typo, not a contract, and `eth_getCode`/`cast call` will fail on an odd-length hex string. Recover the intended address from the asset description, the explorer token page or the deployment manifest, then verify `eth_getCode` and the EIP-1967 implementation slot. Treat the corrected address as unconfirmed scope until the program acknowledges it, and keep the unambiguous repo/file lane moving in parallel. Why: an Immunefi scope row can list a truncated vault address, and a PoC built against the truncated value targets no code at all.

For EVM view calls without web3, compute selectors with
`Crypto.Hash.keccak(digest_bits=256)` and batch `eth_call` on publicnode. The
correct `totalAssets()` selector is `0x01e1d114`; do not rely on memorised
selectors. Comparing pool `totalAssets()` and strategy `assetsUnderManagement()`
separates funded instances from bootstrap-only (1 unit) deployments before
choosing where to hunt. For scopes with dozens of addresses across many chains,
use `references/multichain-scope-recon.md` to normalise the list and rank by TVL.

When a view returns a struct, ABI encoding gives EVERY field its own 32-byte word
regardless of how the struct is packed in storage. Read the field order from the
repo's deployment artifact (`deployments/<chain>/<Name>.json` in Hardhat/Foundry
projects) and decode one word per field, in order. Applying storage-packing
arithmetic to the returned hex produces plausible but wrong values, for example
a boolean flag read as false when it is true. Prefer those deployment artifacts
over explorer verified-source APIs when the explorer is gated: they carry the
proxy address, implementation address, constructor args and the full ABI.

## Fuzzing a funded instance: harness pattern that works here

Medusa accepts property functions WITH arguments; Echidna property mode does
not (`Test "..." has arguments, aborting`). Build two harnesses over the same
setup: a Medusa harness with `echidna_*()` entry points that take random args
and wrap risky calls in low-level `call`/`try` so expected reverts are not
counted as property failures, and an Echidna harness in `--test-mode assertion`
whose `fuzz*()` entry points end with `assert(invariant)`. Put privileged
entry points behind a small actor contract registered through the protocol's
own Globals/registry so no VM prank cheatcode is needed.

crytic-compile (used by both Medusa and Echidna) spawns `forge` from PATH. The
`~/bin` shim makes bare `forge` Foundry here; still assert `forge --version`
starts with `forge Version:` before a fuzz run, because a `manifest.yml` line
means the Atlassian CLI answered and compilation will fail.

## Commit messages are not proof of new code surface

A release message like "deploy X", "setup X market" or "upgrade auditor" usually
means deployment JSONs, OpenZeppelin manifest entries and config changes, not a
new `.sol` implementation. Before scoring a target as fresh code, list the files
each recent commit touched and check the source file's own history:

```bash
gh api --jq '.files[] | [.filename, .status] | @tsv' \
  "repos/<org>/<repo>/commits/<sha>"
gh api --jq '.[0] | [.commit.author.date, .sha[0:10], .commit.message] | @tsv' \
  "repos/<org>/<repo>/commits?path=contracts/<File>.sol&per_page=1"
```

Why: deploying existing code changes deployment artifacts on every release, so a
message-only freshness check turns a plain new listing into a false "unaudited
new code" claim. Newly deployed instances can still be a real edge, but classify
them as deployed-config surface, not unaudited source.

When the program page publishes audit completion dates, use the LATEST audit date as
the freshness boundary, not the program launch or scope-added date. List commits after
that date, then keep only those whose changed source file is both in scope and deployed.
A decoder or fee module fixed after the last audit is a real fresh surface; a deployment
script or config commit is not.

## Before claiming an area is unaudited, match hashes

Audit PDFs usually list a repo commit and per-file SHA256. Recompute those
hashes with `git show <commit>:<path> | sha256sum` before assuming coverage. If the pinned commit cannot be fetched from the public repo (a private contest branch), do NOT infer from the missing hash that the release is unaudited. Read the PDF's Scope file list and each finding's code snippet, then diff the release commit against the prior version; if the changed files and mechanisms match the report, the release is covered. Verify delegated recon claims the same way: treat "outside every report" as a hypothesis until the report's file list and finding text have been read.
Then diff the audited file against the verified deployed source: a handful of
cosmetic lines (interface removed, public→external) still counts as direct
coverage. Also check the live authority: `getRolesWithCapability(target, selector)`
and `isCapabilityPublic(target, selector)` can show a whole component is
decommissioned (all capabilities revoked), which ends the hunt faster than
source review alone.

The audit PDF's own scope table is the file list, not the program page's
"audited by" label. Extract the scope pages (`pdftotext -f <start> -l <end>
report.pdf -`) and diff the named files and commit against the current tree:
modules absent from that table, plus everything added after the audit commit,
are the only defensible fresh surface. Why: a four-audit protocol still had
about 110 KB of cross-VM encoder code that no report's scope covered, and a
review built on the "audited" label would have re-read the depository three
firms had already cleared.

## Verify deployed source before trusting repo HEAD

Blockscout's API v2 (`https://<chain>.blockscout.com/api/v2/smart-contracts/<address>`)
returns verified `source_code`, `additional_sources`, compiler version, EVM
version, and `is_changed_bytecode` without an API key. On Etherscan-only chains
use `api.<domain>/api?module=contract&action=getsourcecode&address=...`.
Etherscan V2 uses the unified endpoint with `chainid` and `apikey` instead. Multi-file `SourceCode` arrives as a JSON string wrapped in one extra brace pair: strip the first and last character before `json.loads`, then read `sources`. Compare main contract files by basename; dependency files under `node_modules` show as missing if the local index excluded them, so a raw missing-file count is not evidence of a source mismatch.
Compare each returned file against repo HEAD after stripping comments and
whitespace. A repo can be far ahead of what is live: a Veda vault's decoder had
0/27 matching files (deployed version rejected compose messages and SVM CCIP;
HEAD supported both). Auditing HEAD then gives false confidence. `is_changed_bytecode=false`
only means bytecode was not changed after verification, not that repo HEAD is
the deployed version. When many files differ, compare the economic formulas
rather than the file count: a rename plus helper extraction can be a large diff
with identical fee math. For sanitizer/decoder code, a scan for unused `address`
parameters is not sufficient; separately scan address-typed fields inside
struct/bytes arguments and confirm each reaches the packed output.

If live bytecode differs in size from the locally compiled artifact, do not
report a source mismatch yet: read distinctive view functions and immutable
constants (`name()`, `symbol()`, `cap()`, fixed fee bps, role and lock getters)
with `eth_call` and compare them with the pinned source. Why: optimizer and
via-IR settings change deployed bytecode while leaving public state and logic
identical, so selector-level agreement is the cheaper provenance check.

A listed address can be a deployed-but-uninitialized implementation: `eth_getCode`
is non-empty, but `name()`, `symbol()`, `totalSupply()` and `owner()` return
empty or zero. Read the proxy and the token or vault supply before ranking.
Zero supply means no user funds are at risk, so a bug there cannot clear a
funds-at-risk or percentage-of-loss floor; treat it as a portfolio sample unless
the program explicitly pays code-only findings. Why: a source-only contract can
look live by address count while holding no funds and paying nothing.

A module inside the repo is not production surface until the live registry
registers it. A deployed builder, adapter or depository can sit in the repo,
with tests and an audit, while the production allocator or config has no entry
for its chain or key. Read the registry's per-chain count and the keyed getter
before pricing a bug there, and probe the registry with the exact key encoding
production uses; a wrong byte width returns zero and looks like "not
registered". A config-dependent defect in an unregistered module is theoretical,
so the likelihood tier drops to its lowest rung. WHY: a scaling bug in a
builder looked payable until the allocator returned a zero count for that
chain and the chain itself was absent from the live chain list.


## Price impact from live execution data, not constants or NatSpec

A constant like `MAX_FEE` or `DEFAULT_FEE` is a ceiling or a default, and NatSpec
describes intent, not deployed behavior. Before pricing a fee, payout or scaling
bug, decode the live artifact: on-chain event payloads, token balances, or the
API response, and measure the actual value. A source-level bug with a live value
of zero pays nothing. WHY: a Lighter payload builder reported a zero withdraw fee
while the signed payload was documented to carry a 1 USDC fee, but 70 production
`PayloadBuilt` payloads decoded to `usdcFee = 0`, so the finding was withdrawn
before submission.

## Bytes32 address halves in sanitizer outputs are left-aligned

When a decoder splits a `bytes32` recipient into two `address` halves via
`address(bytes20(bytes16(x)))` and `address(bytes20(bytes16(x << 128)))`,
the resulting address contains the 16 source bytes as its HIGH bytes with four
zero bytes appended. A test that constructs the `bytes32` by right-aligning an
`address` (`bytes32(uint256(uint160(a)))`) puts the value in the low bytes and
will see zeros in the first half. Left-align with `bytes32(uint256(uint160(a)) << 96)`
or assert against `address(bytes20(bytes16(original)))` instead of the raw
address.

## Mainnet-fork invariant suites need an archive RPC

Stateful invariant tests pinned to an old block fail on publicnode with
"Archive requests require a personal token". `https://eth-mainnet.public.blastapi.io`
answered archive `eth_getBalance` at block 25,523,119 without a key and ran the
suite to completion. Budget time: a 2-pool modular-strategy invariant run took
~400 seconds. Verify archive access with a single `eth_getBalance` at the pinned
block before launching the full campaign.

Event-log recon has per-RPC range caps that vary wildly: `https://arb1.arbitrum.io/rpc`
accepted a 2,000,000-block `eth_getLogs` window, `https://rpc.mevblocker.io` accepted
10,000-block windows, while blastapi caps it at 10 blocks, dRPC at 100, and Tenderly at
1,000; publicnode demands an archive token. Parallelise wide scans with a thread pool
and chunk to each provider's real cap, with retries because a provider can 429 once the
bulk scan ends. Stop the scan when a whole chunk returns zero logs instead of assuming
the cap was too small. Etherscan V1 `module=logs` endpoints now return a deprecation
notice; use V2.

For explorer logs, Blockscout v2 exposes
`/api/v2/addresses/<address>/logs?topic=<topic0>` with pagination via
`next_page_params` (`block_number`, `index`, `items_count`). Direct `urllib` fetches
can get 403 while the explorer HTML loads; retry with `curl -A 'Mozilla/5.0'
-H 'Referer: <explorer origin>'` or extract the address page through a text reader.
`base.blockscout.com` may 403 while `explorer.base.org` serves HTML, not the v2 API.
When a factory event names a proxy, read state from the proxy: SDK manifest
addresses are frequently uninitialized implementations returning zeros.

When a test helper creates a new pool it may overwrite an inherited
`poolManager` state variable (Maple's `_createPoolSharingStrategy` does). Cache
the original pool manager address before creating the second pool, or the
"other pool" assertions silently test the same pool twice.

## Before trusting an audit report, diff its final commit against HEAD

Published audit PDFs pin an audited commit and a final commit. Clone the repo
and run `git diff -w <audit-final> HEAD -- contracts`: formatting-only diffs
mean the report still applies; semantic diffs are fixes that landed after the
review (often the audit's own recommendations) or unaudited new logic. Name
exactly which findings were fixed before calling a surface "still open".

For Foundry repos on this host, bare `forge` is Foundry through the `~/bin`
shim; if it ever prints `15.1.0` or writes `manifest.yml`, the Atlassian CLI
answered: call `C:/Users/TUF-GAMING/.foundry/bin/forge.exe` directly. For repos
that omit `foundry.toml` and vendor libraries, clone the exact tagged
dependencies named in the repo or audit into `lib/` with git
(`git clone --depth 1 --branch <tag> <repo> lib/<dir>`) and write remappings for
`forge-std/` and `@openzeppelin/contracts/`. Set `via_ir = true` with the
optimizer when legacy tests hit stack-too-deep. Run `forge test --match-path
<file>` for the PoC after a baseline run: missing docs/config fixtures can fail
unrelated tests for filesystem reasons, which is not a finding. Maple-style repos use `modules/`
with git@github.com submodules: init with
`git -c url."https://github.com/".insteadOf=git@github.com: submodule update --init --recursive`
or compilation fails on missing imports. Run `forge test -q` as a baseline
before any PoC work. If `forge build` fails inside `script/` on stale helper
signatures, do not treat it as a blocker: `forge test --match-path <file>`
compiles src + test but not scripts and usually still runs. For an oversized
submodule, shallow clone with `--filter=blob:none --sparse` then
`git sparse-checkout set` only the directories the imports need.

## Verify audit depth from the repo before investing

Some repos ship per-deployment component-level audit gaps (for example
`deployments/addresses/<chain>/*.json` with `contractMetadata[*].auditGap`).
Aggregate the gap values across deployments and cross-reference components
marked `unaudited` or `state,selectors,auth` against the INSTANCES THAT HOLD
FUNDS. This is how fresh surfaces are found inside a codebase that looks
uniformly well-audited at the top level.

In a multi-package monorepo, map audit PDFs per package instead of counting
them once for the repo: `gh api "repos/<org>/<repo>/git/trees/main?recursive=1"
--jq '.tree[]|select(.path|test("audit";"i"))|.path'` returns
`packages/<name>/audits/` paths, and a package with no such folder is
unaudited evidence, not a packaging detail. Why: one audited connector beside
four unaudited ones makes a repo-level "audited" label look like coverage of
the whole scope. When the unaudited package is also the one matching the local
toolchain and it holds a live deployment, that is the only slice worth reading.

"Well-audited" = the repo ships audit PDFs or the protocol names established
firms (OtterSec, MoveBit, Veridise, Asymptotic, Trail of Bits, Sherlock, Hacken,
Zellic, CertiK, BlockSec) or has formal verification. Well-audited ~= verified
negatives. Check `find -iname '*audit*.pdf'`, an `/audits` docs page, a Security
section. Also read the program page's own audit statement: it may say the base
contracts are audited while the actual in-scope deployments are not. Treat
that as a claim, not a finding: pull the deployed source (Etherscan HTML
`data-csource`, Blockscout v2, or Sourcify) and byte-diff it against the repo
commit named in the audit PDF after stripping whitespace. A byte-match means
the code IS covered and kills the fresh-listing thesis; only a genuine diff
opens the hunt. Sui/Move protocols are
routinely audited (MoveBit/OtterSec/Veridise) - assume audited unless the repo
is fresh. Prefer fresh/less-audited: recently deployed V2s, new protocols, small
TVL, code the audits did not cover.

## Self-hosted / non-platform bounty programs

When a program uses its own landing page and form instead of Immunefi /
HackerOne / Sherlock / Cantina, there is no platform escrow, no published
payout history and no platform-enforced severity contract. Vet before deep
work:

- **Prove the portal is not a front-end demo before reading a single term.**
  A self-hosted bounty site can ship with no backend: the programme list is
  hardcoded in the SPA bundle, the app runs in a demo/devnet mode, and reports
  and payouts live in `localStorage`. Check the footer disclaimer and the app
  header mode, then fetch the SPA bundle (the hashed `index-*.js` script named
  in the page HTML) and grep it
  for hardcoded programme ids (`demo-*`), a demo wallet string, placeholder
  payout signatures (a truncated `5Kq9...Wm3x` is not a transaction) and any
  real escrow program id or escrow address. A portal whose only network calls
  are RPC status checks has no report intake and no escrow. Confirm with the
  domain's RDAP age and the platform X account's age and follower count, and
  when the platform has its own token, price it on DexScreener: a pump.fun mint
  with four-figure liquidity and single-digit daily volume cannot pay a bounty.
  A "Powered by <brand>" bio is a claim until the brand acknowledges it. WHY:
  these pages look identical to a live programme, and hunting a demo scope
  produces a finding with no payer.
- **Read the portal's own config endpoint before the page.** A self-hosted bounty
  portal is usually a static front end whose program list, fee, burn address and
  category ranges come from one JSON route (`/api/config` is the common name;
  when the page is JS-only, grep the served scripts for `fetch(` to find it). One
  request then returns the live program list, the exact non-refundable
  submission fee and its recipient, the cluster, and each program's in-scope
  components with per-category reward ranges. Price the fee against the
  plausible award, and confirm the program you intend to hunt is the one listed:
  a closed competition and a standing program can share a marketing site, and
  the standing one is usually a different, narrower scope. WHY: the rendered page
  hides fee and scope behind sign-in while the config route is public, and
  reading the closed program's scope instead of the standing one wastes the
  deep-dive budget.
- A severity guide saying "Critical = loss or theft of funds" is a
  CLASSIFICATION, not a payout promise. Search the launch thread, landing
  page, poster images and the form for an actual reward table or payout
  terms. If none exists anywhere, label it "no reward published" and do not
  imply it pays. Matching the user's loss-of-funds-only criterion is not
  enough when the payment commitment itself is missing.
- Verify the operating entity, not just the brand: WHOIS the old and new
  domains separately (a young product domain on a decades-old brand domain
  is normal, not proof of legitimacy), the parent's own press releases,
  company registries, and the site's Terms for regulator disclaimers. A
  public-company parent confirmed in a press release is a real signal. A
  "scam / withdrawal issues" write-up is not evidence until its BODY is read:
  such pages often just list transparency gaps (no SEC/FinCEN record,
  address mismatch, low traffic).
- Check what the report form costs the hunter: fields demanding a wallet
  address, handles and email mean personal data goes to whoever hosts that
  form, which may be a third-party CRM.
- **When "Scope and targets" points at a repository, that repo's README is the
  scope.** Fetch it raw
  (`https://raw.githubusercontent.com/<org>/<repo>/main/README.md`) instead of
  reading the rendered page, which only says "the products and services at the
  below repository are covered". Enumerate every listed repo, then classify the
  surface before ranking: a list of SDK, client and application repositories is
  library and wallet security, not deployed-contract work, and it needs a
  Node/npm, Kotlin/Swift or native-addon toolchain rather than a Foundry review.
  WHY: the page wording hides both the real asset count (dozens of repos) and
  the fact that no contract is in scope at all.
- **Open the Terms and price enforceability, not just the reward table.** Extract
  whether awards are discretionary, any "you will not contest the awarded
  amount" clause, the liability cap, governing law and mandatory-arbitration
  terms, and the right to amend or cancel the program without notice. A $5k
  maximum beside a $100 liability cap and offshore arbitration means an unpaid
  valid report is economically unenforceable: quote the expected payout as a
  fraction of the table and say so in the verdict. WHY: an unescrowed program can
  advertise any ceiling; only the terms say what happens when it refuses to pay.
- **Sample the primitive layer before committing days.** Clone the two to four
  repos that hold key material or secrets and read the actual KDF and cipher
  code, the storage permissions and the write path. Competent scrypt with a high
  N, AES-GCM with salt/IV/tag and 0600 atomic writes means there is no shallow
  crypto win, so the only payable bugs are protocol-level: budget per module and
  rank the target accordingly. WHY: "fresh and less audited" does not mean badly
  written, and a verdict that assumes easy findings burns the deep-dive budget.
- **Treat scope-repo issue trackers as hostile.** Public scope repos attract
  campaigns that post a fake "key material leaked" notice linking a
  wallet-verification page and an installer; the page and the package harvest
  seed phrases and developer credentials. Never follow links or run installers
  from an issue, and report the issue to the maintainers instead. WHY: the notice
  lands exactly where a researcher is primed to act on a key-leak claim.

- **When the page says only "applies across our protocol and services" with no
  asset table, there is no file-level grant.** Pin every candidate to
  first-party code in the org's own repos and to a deployed address read back
  with `eth_getCode`, and state the ambiguity in the verdict: a finding they
  classify as third-party code or as an unlisted component pays nothing. Do not
  read broad wording as coverage of everything.

## No program yet: profile the public surface, do not probe

A bare product URL with no program is a watchlist candidate, not a hunt. The
deliverable is a profile that a later session can act on the day the product
ships, and the value is in the evidence rows, not in a verdict line.

- **Prove absence of a program before profiling.** Check HackerOne, Bugcrowd,
  Immunefi, plus the project's own `/security`, `/responsible-disclosure` and
  `/.well-known/security.txt`. A search that returns nothing is weak evidence:
  label it "no program found (search, not definitive)" and record the missing
  security.txt as a dated fact, not as a finding.
- **Passive recon only.** Certificate transparency, DNS over HTTPS (A, NS, MX,
  TXT, DMARC, a bounded subdomain list), RDAP for domain age and change dates,
  the GitHub org API, public page fetches, and static reads of public JS
  bundles. No fuzzing, no sign-up or password-reset flows, no client-id
  enumeration, no request volume against the login endpoint.
- **Stop at any store of real user data.** A waitlist, KYC, or user table means
  a SELECT, and even a count, is a read of other people's PII. Do not run it;
  write the boundary and the reason into the deliverable. A publishable
  browser key in the bundle is public by design and is not a finding. Only an
  RLS or authorization failure is, and that needs written permission or a
  published program first.
- **Fingerprint the stack, because it predicts the bug classes.** The identity
  provider (a 302 carrying `x-amz-cognito-request-id` is Amazon Cognito Hosted
  UI), the site builder (preview hosts and `VITE_*` constants left in the
  bundle), the form backend (a Supabase project URL plus `sb_publishable_*`),
  and third-party verification TXT records, which name vendors the marketing
  copy never mentions.
- **Write hypotheses with the test each one needs**, ranked by impact: policy
  engine versus signed bytes, allowlist bypass through routing, decimal and
  unit confusion, prompt injection reaching a transaction, stored conditional
  orders, community-skill supply chain, tenant isolation, recovery and account
  takeover, custodian release binding. Name the component each hypothesis
  attacks; an unranked wish list is not a profile.
- **Close the file with what converts the target**: app in the stores, SDK or
  sandbox release, program launch, security.txt appearing, on-chain
  deployments, new custody partnerships, security hiring posts, public repos.
  "Not payable today, watch" is a real verdict; state the trigger and keep the
  watch cheap.
- **Ship a durable file per target** under the audit root (`E:/audit/<target>/`
  on this host) and deliver it with a `MEDIA:` line, then numbered next-step
  options in Indonesian. Include the disclosure channels found, a short
  ready-to-send outreach note that asks for a security contact and permission
  rather than disclosing, and re-verification commands.

Recipe, working snippets and the file skeleton: `references/prelaunch-surface-profiling.md`.

## Platform landscape (rep gates are HackenProof-specific)

- **HackenProof**: rep gates are commonly 50/100/150 but arbitrary values such
  as 120 occur, so read the exact number from the program page; curated
  (well-audited); scopes often KYC- or paid-report-gated
  (`hackenproof-public/*`).
- **Immunefi**: ~150 programs, NO reputation gate; KYC per program, PoC
  required, loss-of-funds focus. Breaks the rep deadlock.
- **Intigriti**: no reputation gate, but many programs are application gated:
  scope and policy stay hidden until approval, and the public programs API's
  `status`/`confidentialityLevel` is the live signal. ID verification is now
  required at submission creation for reward-eligible programs, not just at
  payout. Verify both before scouting code; recipe in the opportunity-vetting
  skill's bounty-program-verification reference.
- **Mantis**: no reputation gate, platform escrow, and orgs are marked
  `verified` by Mantis staff. Its published set can be very small, so enumerate
  every published/verified bounty instead of trusting aggregator lists; newer
  programs often carry precise loss-floor and fork-PoC grading clauses. Full
  API and field-name recipe lives in the opportunity-vetting skill, in its
  bounty-program-verification reference file.
- **CertiK Hunt**: invite-only researcher network with a three-rung ladder:
  Challenger opens time-boxed challenges, Sentinel adds full program detail,
  Vanguard alone can submit bounty reports. New accounts and manual invite
  codes start at Challenger, promotions are manual operator decisions with no
  published automatic threshold, and program scope, rules and reward tables
  stay locked to lower rungs. The platform triages but does not hold funds;
  the project pays directly, and the API publishes no paid total. Its reward
  framework has Critical/High/Medium only, with Critical scaled to 10% of value
  at risk and clamped to the program band, plus a feasibility downgrade. The
  only entry route is the researcher-access application (name, email, Telegram,
  X, profile URL, ranking textarea); the form has no file upload, so the
  evidence pack goes in the follow-up email. Sign-in is CertiK SSO only and the
  application email must match the verified CertiK account. Never redeem an
  invite code after applying: a code always lands at Challenger and consumes
  the direct-review slot. A
  report submitted to Hunt is under responsible disclosure and cannot be
  filed on another platform during triage. Public API endpoints, field map
  and gate checks are in `references/program-recon-and-fork-tests.md`.
- **Cantina**: ~47 programs, optional per-program deposit (commonly $50, refundable except spam/AI/inflated severity), KYC at join or at payout depending on the program. **Sherlock**: ~38, a 250 USDC deposit per report in native USDC on Polygon, refunded when the report closes unless it is spam, AI-generated or clearly out of scope; docs are GitBook, so append `.md` to a `docs.sherlock.xyz` URL for clean markdown. Read the reward table tier by tier: a Critical-only table means a High or Medium candidate cannot route there at all. Check Sherlock's `/contests` and
  `/bug-bounties` separately: contests can be empty while staked bug bounties
  are still live.
- **Guardian Audits**: contest and managed-bounty platform in the Guardian Defender series. Its public contest API (`https://api.guardianaudits.com/api/contests`, detail `/api/contests/<id>`) carries `startDate`, `endDate`, `lifecycleStatus`, `rewardPools`, `requiresKyc` and `githubRepoUrls`; some contests return `rewardPools: null`, so read the contest page for the pot. Scope is a GitHub repo per contest, KYC is required at payout, and pots are smaller than Cantina's, so the field is thinner. Add it to the competition discovery list.
- **CodeHawks (Cyfrin)**: competitive audits with public, private and invite-only tracks. Cadence is low: a contest can sit in judging for months while the page shows no new public round. Treat it as a track-record venue and check the contests page before promising a live opportunity.
- **Code4rena**: winding down. The homepage says it is closing its doors, bounties show 0 and submissions are closed. Do not rank it as a live venue.
- **Hats Finance**: hosted operations closed on 31 December 2025; the contracts remain on chain behind an unmaintained IPFS front end. Its app subdomain no longer resolves. Not available for new engagements, and an old roundup that still lists it is stale.
- **Sorona**: Solana open-source uplift, pays 1.25x the programme's own reward up to +$1,000 per finding plus a complexity bonus. It is an add-on to a programme, not a primary escrow platform, and it is new and small, so verify its current terms before relying on it.
- **Anza / Firedancer**: self-hosted Solana core programmes (Agave validator, on-chain programs, Firedancer). KYC, a SOL submission fee (Firedancer: 1 SOL non-refundable), and payouts in locked SOL or USDC depending on the programme. Rust/C core work, not DeFi contracts.
- **New platform check**: before ranking an unfamiliar platform, prove it is not a demo front end. The portal may hardcode `demo-*` programmes, run in devnet mode and keep reports in `localStorage`; see `opportunity-vetting` -> "Prove the portal is not a front-end demo before reading a single term". A "Powered by <brand>" bio is a claim, not an endorsement. Platforms copied from a blog roundup are leads; verify live status on the platform's own API and check the dead list first.
- Rep-gated out of good HackenProof targets -> pivot to a no-gate platform
  instead of grinding low-rep web2 for rep points.
- Vendor-run OSS programs (MSRC Open Source and similar) scope their own public
  repositories, not deployed contracts: read them as library audits with a
  maintained-branch reproducibility gate, check the named local-impact exception
  (it decides whether local-only bugs pay), and confirm the repo resolves before
  planning. Program facts and the Agent Framework carve-outs:
  `references/msrc-open-source-bounty.md`.
- Full matrix of these venues, their API endpoints, gates and re-verification commands: `references/platform-landscape.md`.

## Read your own closed reports before returning to the same org

Before a second engagement with an org, pull your own history on the platform
(`list_my_submissions`, then each closed submission's status history). Reviewer
notes name the exact prior submission or design decision that killed the report,
which is prior art you cannot see from the program page. Three design or
duplicate rejections in a row on one org is a park signal: the team has already
reviewed that layer, and a new economic or edge-case finding on the same code
will be closed the same way. Inverse Finance and Monolith both rejected
design-adjacent findings within hours, citing prior submission ids. Spend the
next budget on a different org or a competition instead of a fourth variant.

## Reality check: "less audited" rarely coexists with "SC + high reward"

High-reward SC programs ARE the well-audited ones. In the rep<=100 band the
genuinely less-audited targets are web2/apps or small/zero-payout. If a target
seems to be all of {less-audited, SC, high-reward, accessible}, re-check - one
of those is usually false.

## Fresh code when every program is audited: hunt a competition

Competitions put NOT-yet-deployed code in scope for a fixed window - the only
target class that is genuinely less-audited, and a level playing field (first
valid finder wins; no reputation gate).

Discovery: `bbradar.io/contests` (calendar across platforms - check "live now"
first), `cantina.xyz/opportunities/competitions`, the Immunefi site's
audit-competition section, `codehawks.cyfrin.io` and the Guardian Defender
contest list at `guardianaudits.com`. Read each contest's status, not just its
listing: CodeHawks can show a round in judging while no new public contest is
open.

Mechanics to read off the competition page before investing:
- The pool is set by the highest valid severity and shared among all valid
  finders (e.g. Critical->$250k, High->$125k, Medium->$70k, Low->$30k), not
  paid per finder.
- A runnable PoC is required for EVERY report (no PoC = closed); KYC is
  required for payout; mid-contest fixes are often allowed.
- Read the PoC environment clause: if it demands a local devnet / real binaries,
  the slice matching your tooling (e.g. a Foundry test for the Solidity
  contracts) is the tractable part; the rest is heavy node/firmware work.
- Read the scope off the competition page's own Scope tab (Immunefi:
  `/audit-competition/<slug>/scope/`) - it pins the exact commit per repo and
  names the accepted PoC environments per component.
- Weigh difficulty BEFORE investing: a competition on a major chain's own core
  protocol draws hundreds of researchers plus tier-1 firms and the code is
  already audited many times over - a long shot for a solo hunter. Time-box one
  focused pass over the slice matching your tooling, then park it; smaller/newer
  protocols are where the field is thinner.

## Cross-chain source-binding analogues

A source-binding finding transfers only to a bridge whose handler verifies a proof at a height that carries its own state-machine id, while an app trusts `message.source`. Before switching targets for the same class:

- Read the program's OUT OF SCOPE prose for a named exclusion. Snowbridge lists a bridge repo but explicitly excludes missing `message.origin` checks in Gateway V2 handlers, so it is not an analogue despite its TVL and payout.
- Inspect the signed payload, not the field name. NEAR OmniBridge's `finTransfer` includes `originChain` in the signed hash; a signature or MPC bridge with a source field is usually immune to source spoof.
- Reject ECDSA or centrally signed bridges such as Whitechain as analogues. They have no proof height to mismap.
- Treat a public source-signal exploit such as Taiko as a patched known issue. Switch only for a distinct unfixed path in the current code.
- If no analogue passes these checks, record the negative and keep the current target instead of forcing a switch.

## Target vetting checklist (run before deep work)

1. Rep requirement on the program page <= my rep?
2. Scope accessible (not application-gated with hidden scope, KYC, or
   >=1-paid-report gated)?
3. Audit depth (repo PDFs / named firms)?
4. Payout history ($ paid > 0; $0 = unproven)? Pull the platform's own paid total, not the cap: Immunefi exposes `totalPaidAmount`/`totalPaidReports` in the page payload, Cantina and Sherlock do not publish one, and an aggregated `payout` field is a pot. A large cap with a near-zero paid total does not justify deep work.
5. Submission count and its delta between snapshots (a count climbing several reports per day means the easy surface is already picked over)?
6. Language matches my tooling? Verify from the program page's language tags AND the repo's file extension (.sol / .rs / .clar / .move / .cairo) - a protocol's name or an aggregator label can mislead (a "Solana LST" from the list was actually Clarity/Stacks). Run `gh api repos/<o>/<r>/languages` as well: a nominally Solidity repo can hide a large Vyper core that needs a separate compiler. Confirm the compiler and test runner before ranking the target: Cairo needs `scarb` plus a Starknet test runner, Substrate runtime work needs the `wasm32-unknown-unknown` rustup target, and Clarity needs its own toolchain. A Bitcoin-derived chain is a C++ Bitcoin Core fork plus Go indexer, staking and proof services, with no contracts to audit: check the docs and `src/` tree for an EVM module before ranking it as contract work, and otherwise treat consensus code plus the indexer and reward services as the payable surface. When one is absent, park with the named install and source-unlock conditions instead of reading source you cannot turn into a PoC.
7. Known issues / disclosed hacks excluded from scope? Read the list itself (a `security` repo, `KNOWN_ISSUES.md`), not just the fact that one exists.
8. Submission cost (stake/fee) priced against the plausible payout?

9. Grading clauses (trusted roles / severity formula / known-issues content) extracted and applied to your candidate classes?
10. For an on-chain target, every deployed address validated with `chain-scope-guard` against a transcribed program scope file, including the Additional Scope address book?
11. Public report corpus checked for the candidate class/program, discovery paths read, and annotations verified against the original report?
12. Every finalist scope asset confirmed DEPLOYED, not merely audited? An asset
    pinned to a private dev repo and absent from the first-party deployment
    manifests is a "Latest audited" item and cannot carry a fork PoC yet. Then
    confirm it is REACHABLE: a facet whose selectors are not wired into the live
    dispatcher is dormant surface, not a payable one.
13. In-scope asset types match my toolchain (SC vs web/API/repo), and the rules checked
    for AI/automation clauses, disclosure duties and fee-forfeiture terms?
14. Self-hosted program: Terms read for discretionary awards, a no-contest
    clause, the liability cap and the arbitration venue; every repository named
    by the scope link enumerated, with the surface type recorded?

Skip the target if (1) or (2) fails, or if (3) says well-audited AND (4) says $0.

## Liveness gate: deployed and in scope is not the same as used

A payable bug needs value at risk, and a program nobody calls has none. Before
deep work on a small or newly discovered program, measure real usage, not just
TVL and scope membership:

- Count instructions, not accounts: `getSignaturesForAddress(program, {limit: 100})`
  returning a handful of signatures total means the program is dormant no matter
  how much TVL the protocol reports elsewhere.
- Decode before counting. `getTransaction` with `encoding: "json"` returns
  instruction data as **base58**, and failed probes are common: empty-data
  instructions, `InvalidInstructionData`, `ProgramFailedToComplete`. Separate
  successful instructions from failed spam and name the discriminator you actually
  see.
- Look for usage through the caller. When the program is a helper that another
  program CPI's into, sample the parent program's recent transactions and scan
  `meta.innerInstructions` for the target program id. Zero hits in a 20-50 tx
  sample is evidence of dormancy even when the program account is live.
- Park a dormant program with "no live usage" and move on. A technically correct
  bug in a program nobody calls has no funds at risk and usually no payable
  impact, and writing it up spends the remaining budget on a report the program
  cannot price. Re-open it when the signature count or CPI volume changes.

## Verified-negative is a real outcome

Well-audited targets yield verified negatives (observed: 5 surfaces on one EVM
lending core, an LST, all clean). Record the negative, note the remaining
untested edge, and move on - do not keep grinding a target whose audits already
cover the code. The edge, if any, is the fresh / deployed-config surface, not
the audited library.

When the negative comes from reading code, make it reproducible instead of
asserting it. Cite exact `path:line` for each ruled-out point and record the source revision (registry tarball `gitHead` or repository commit and version) in the durable note. A bare "clean" claim is unverifiable and reads as an assertion, not evidence. Drive the real functions through the repository's OWN test
doubles (a fake SQL driver via `sql.OpenDB` with a custom `Connector`, a fake
Redis client that embeds the interface and overrides only the pipeline methods
called) instead of inventing mocks that reimplement the code under review. Add
a negative-control run that flips the ordering or the input and shows the
invariant is load-bearing: an undo replayed ascending instead of descending must
reproduce the phantom record, otherwise the passing test proves nothing. If the
repo's own test double is missing a method the path needs, extend the fake, not
the production code. Baseline first with `go build ./...` plus the package's own
suite, keep one durable file per target, and close it with the exact rerun
command: a verified negative without a rerunnable artifact is a claim, not
evidence.

For an audit contest with a public prior audit report, transcribe its finding
table and map each candidate PoC to an accepted finding or a privileged-role
path before submitting. A runnable PoC that only reproduces an accepted finding
is a verified negative, not a payable report. Why: contest rules exclude known
issues and rogue privileged roles, so the technically correct exploit is ground
the program refuses to pay.

Time-box the DEEP phase: extract the grading clauses + map the money surface
FIRST (a few hours); if the clauses pre-kill your candidate classes and the
style is uniformly guarded (constructor/argument checks, Ceil/Floor rounding
conservatism, per-order limits, post-action HF sweeps), park after the
surface-map sweep instead of line-reading every seam. 30+ deep reads to zero
payable is a signal to stop, not to push harder; leave a findings ledger +
an upgrade watch (proxy impl-slot + public address-book hash on a cron) so new
deployments re-open the hunt cheaply. Keep the watch's asset list and the cron
job's prompt in sync: when a new market, borrower set or implementation enters the
watch, update BOTH the script config and the job prompt, and treat a baseline
`HEALTHY` output as no action rather than as a new verification request.
When the operator chooses to park everything behind watches, list the cron jobs
and check `last_status` plus delivery errors, not just that the schedule is
enabled: a script-only job can be running while its delivery target is broken, so
report that gap instead of claiming the watch is healthy.

## Post-hack rebuilds: the known hack is OUT of scope

A program launched after a hack targets the REBUILT code; the disclosed exploit
is excluded. The value is whether the fix is complete / has variants and whether
other logic is sound - not re-finding the public bug. The rebuilt repo is often
KYC-gated; the public upstream mirror is the pre-hack version.
