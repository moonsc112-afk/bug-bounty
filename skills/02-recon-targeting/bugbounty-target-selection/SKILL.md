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
    related_skills: [session-crosscheck]
---

# Bug-Bounty Target Selection

Choosing WHERE to hunt matters more than hunting harder. A third-party list or
PDF draws you to a target; verify it on the platform BEFORE investing days.

Self-hosted programs (no platform escrow) need the API and on-chain deposit checks in `references/self-hosted-program-vetting.md` before any hunting time.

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
Do not start a "new" target until that scan is clean. A hit in
`<audit-root>/pipeline/delta_scan*.jsonl` is a program-scan record, not an
engagement: require a target directory, verdict note or PoC before calling it
worked. The same applies to a skill's `references/<target>.md` routing note: it
records that the target was scouted, not that it was worked. WHY: a stale register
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
The same applies to the verdict register's heading: a heading that still says
ACTIVE CANDIDATE is a snapshot, not a verdict. Read the newest `*-DEEP*`,
`*-PASS*`, `AUDIT-NOTES*` or `result.json` before resuming, and correct the
heading when a later pass closed the target.

`engagement-status.md` and `STATUS.md` are append-only logs: the top is history and the bottom is current. Before offering the `Next` list as work, read the LAST `PASS*` section and compare the file's mtime with the current turn; a status file modified minutes ago can already close the lead written at the top. Reading only the first screen repeats a stale plan and proposes work that is already done. A stale ACTIVE heading is the most
expensive read because it invites a fresh session on a parked target.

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
written. When a P0 scope pass reaches no finding, label the note and any
register entry `P0 SCOPED <date>, no verdict yet` and link the P0 note and
scope JSON. Without the explicit no-verdict marker, a later session reads the
entry as cleared and skips a real opportunity.

On a recheck, diff the full program-rules prose, not just the structured gate chips and `updatedAt`. A program can add a named list of common findings that are out of scope, or redefine severity and trusted-role exclusions, while every chip and the metadata date stay identical. Read the long rule strings in the page payload and compare them with the prior recon note before re-endorsing a parked target. WHY: the chip diff reports "nothing changed", but the exact hypotheses behind the old traces can have become unwinnable, and re-running the same campaign would spend days on reports the program now refuses to pay.

A platform move silently kills every watcher pinned to the old host or ID. Grep the Hermes scripts directory for the dead URL and rebaseline after the fix; a watcher whose fetch throws and whose `except` returns 0 will keep running with null state and never alert. Prove a repaired watcher with two runs: one seeded with an older state that must print the alert line, and a second identical run that must stay silent. A single clean run only proves the fetch did not crash.

When asked which targets from a list have NOT been worked on, never answer from
recollection. Scan the Hermes session DB read-only, then corroborate with the
audit tree:

```python
import sqlite3
c = sqlite3.connect('file:C:/Users/<user>/AppData/Local/hermes/state.db?mode=ro', uri=True)
# Fast path on the ~690 MB DB: use the FTS index, not a full messages scan.
rows = c.execute("""
    select m.session_id, m.role, m.timestamp, substr(m.content, 1, 240)
    from messages_fts f join messages m on m.id = f.rowid
    where messages_fts match 'alias1 OR alias2'
    limit 100
""").fetchall()
# A full-table LIKE over messages can time out; FTS returns in under a second.
```

Exclude every copy of the current session, not just one id, before counting hits. The user's own list or question injects every target name into this session, and a duplicated or forked desktop session carries the same title and start window, so a single-id exclusion still counts the current turn as prior work. Select the recent local sessions with that title, exclude the whole set, then group the remaining hits by session and role before corroborating with artifacts.

Follow with an inventory of the audit workspace (`E:/audit` on this host): a
cloned repo plus a PoC, harness or verdict note means the target was really
worked; one or two mentions inside a research PDF or an aggregator post mean
it was only scouted. Report the two buckets separately and name the artifact
that justifies each classification.

Scan with a bounded ripgrep, not `os.walk`. The audit root holds clone trees
and `node_modules`, so a Python walk over it exhausts the 300 s execute_code
budget and returns nothing; `rg -li --max-depth 3 --glob '!node_modules'
'<target-name>' E:/audit` plus `ls` of the directory names settles "worked"
versus "never seen" in seconds. Match against `Documents/*bounty*.md` filenames
the same way before naming the target in chat.

Use program-specific phrases when scanning, not bare brand words. Short or
common names generate substring false positives (`raac` inside an unrelated
Android class name, `exactly` as ordinary English), so corroborate every hit
with an artifact path before calling a target worked on.

## Read the in-scope surface type and AI clauses before ranking

Open the in-scope asset groups, not just the pot: a top-paying program can list
only website / web-app / API assets, which disqualifies a Solidity-only operator
regardless of reward size. Read each asset group's `outOfScope` flag and its
asset names/descriptions, then match the surface to the operator's toolchain
before scoring. Why: a large pot on a web-only scope wastes the whole deep-dive
budget.

A fresh wildcard is not automatically a testable wildcard. Resolve the highest-value host and follow its login redirect before mapping the app: a CDP, admin or partner subdomain can be a third-party SaaS behind an employee SSO with no self-registration, which reduces the scope to unauthenticated testing. A 90-endpoint JS map behind a 401 is a surface map, not an authz test plan; record the gate and pivot or park. Why: the asset can be the freshest on the program and still be unpayable for a researcher without an account. A listed asset URL can also 302 to an unlisted `app.` or `dashboard.` subdomain where the real app lives, while the out-of-scope clause excludes subdomains that are not listed. Treat that as unresolved scope, not an implicit wildcard: test only the listed host, keep the app-side bug on HOLD, and ask the program for written confirmation before submitting.

The same asymmetry decides subdomain-takeover work: an exact-URL asset such as `example.com` does not grant `*.example.com`, so a dangling CNAME on a subdomain is unpayable unless the policy prose says "and subdomains" or the asset is a WILDCARD entry. Read the asset's own `instruction` and the policy sentence before spending time on a claim. Why: a claim on an unlisted subdomain can be correct and still be closed as out of scope.

When the map is a served client bundle instead of a 401, read it as the authz
surface: admin ability labels and state-to-route maps name privileged methods
(`card-avs-bypass`, `card-unblock`, financial-report endpoints) that a
low-privilege account can be pointed at. Record each as a hypothesis, not a
finding: the bundle proves the endpoint exists, a 2xx from a client account
proves the missing check. Why: the fastest BFLA candidates sit in the same
bundle every user downloads.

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

Rank duplicate risk from the directory's own GraphQL rather than the rendered
cards: launch date plus per-program `resolved_report_count`, then separate a real
new launch from a private program that just went public by the oldest asset
`created_at` in the per-team scope CSV. A paid listing with a recent launch date
and a hundred resolved reports is a picked-over private program, not fresh
surface. Recipe: same file, section "HackerOne duplicate risk from the directory
GraphQL".

Policy, bounty table, and the full per-asset map come from the same GraphQL.
The deep-dive deliverable shape, the policy-vs-asset ambiguity, and the
group-specific payout trap are in `references/program-recon-and-fork-tests.md`,
section "HackerOne program deep-dive: policy, bounty table, scope map".

When a scope lists npm packages and GitHub repositories as separate assets, treat each as its own grant. If a package's metadata points to a private or 404 repository, fetch the registry tarball (`https://registry.npmjs.org/<pkg>/-/<name>-<version>.tgz`) as a source proxy, but do NOT assume its version matches the named GitHub repository: clone that repository and read its `package.json` before claiming coverage. A clean review of the npm release says nothing about an older in-scope GitHub revision of the same package name. WHY: the two assets can be the same library at different revisions, so reviewing the wrong one produces a confident but unpayable verdict.

A repo-level scope URL is not a file-level grant. Read the program's OUT OF SCOPE
tab and match the candidate file path before deep work: an in-scope monorepo can
exclude `src/periphery/*`, rewarders or `src/testnet` while the root URL stays
listed. An excluded file is unpayable regardless of how good the bug is. WHY:
the scope table lists the root, the exclusion tab lists the carve-outs, and only
the page shows both.

The inverse also holds: an address-scoped package is a grant even when the repo
file allowlist names no source file for it. Framework packages listed as
addresses stay payable; audit the deployed package and cite the address rather
than a file path the allowlist omits. WHY: address scope and file scope are
separate grants, and the allowlist can omit a package's sources entirely.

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

When the pinned commit is newer than the program's audit, diff the audited commit against the pin: the post-audit delta is the only un-audited surface, and every finding in the audit report stays a known issue. A file whose last change is the pinned commit means the scope equals the live deployed code even when the listing is years old.

When the pin and the eligibility prose name different code, the prose wins. A
continuous-release program pins a commit for citation while requiring the latest
tag running on a live network, and any fix already in a public commit is
ineligible even when that commit is not deployed. Measure the gap before
auditing (`gh api repos/<o>/<r>/compare/<pin>...<branch> --jq
'{ahead:.ahead_by, files:(.files|length)}'`) and audit the release tag, citing
tag and pin together. WHY: auditing a months-old pin produces findings the
program already fixed in public, and the report is unpaid by definition.

Check the program rules for AI/automation eligibility clauses. Some programs
state that unverified AI-forwarded reports are spam, that the fee is forfeited
for them, that AI assistance must be disclosed, and that a finding without human
review is ineligible. Treat that as a fee-risk gate: keep PoCs local, verify every
function, address, code path and exploit step against deployed code, and require
human review before any submission. Why: the fee is non-refundable on those
programs, so an agent-drafted report can cost money and pay nothing.

Read the testing mechanics before the first request. Extract the daily check-in URL and token, required researcher header, test-account prefix, test-data rules, per-second rate limit and autonomous-agent ban into one checklist. A program can forfeit an otherwise valid award when the daily check-in was skipped, so the checklist is part of scope compliance, not administrative noise. Why: the check-in is often the program's only way to tie traffic to an authorized researcher, and the award terms can make it a condition of payment.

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
and treat no-free-mediation as an extra dispute cost. Re-read
`payToSubmitFeeUsdc` on the live payload before pricing a submission: the fee can
rise between an aggregator snapshot and a page update (Arbitrum went 50 to 75
USDC in the same 2026-11-27 update that touched its reward table). The same JSON carries an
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
them before ranking; a listing date is not an audit date. Read the same
README's reported/fix-pending table too: a component can be named as reported
after the audits, and a program with a same-root-cause clause makes that lane
ineligible even when the report details stay private. Treat that component as
closed, not as fresh surface.

When the scope is a repository plus a Primacy of Impact placeholder rather than
named addresses, measure freshness from commits after the latest audit and
verify a live deployment from the broadcast log or explorer separately. A repo
grant carries no address grant, and a fresh commit is not proof that the
deployed strategy holds funds.

## Verify the brief on the live page, not a directory

Bugcrowd program pages can render the target cards and per-target reward charts
inside shadow DOM: `document.body.innerText` returns the description and rules
while the Targets block looks empty. Walk every shadow root, or take a full-page
screenshot, before concluding the scope is missing. The page also labels the
scope rating "Targets 4 out of 4"; that is a rating, not four assets.

Each target group can carry its own P1 to P4 chart. A Cloud chart can pay a
fraction of the Devices chart, and the program header's top reward is only the
maximum across groups. Read the chart attached to the target you will actually
test. "Average payout" and "validation within N days"
are rolling three-month stats and change between sessions; re-read them instead
of repeating a prior session's number. Aggregators can overstate the top reward,
summarize one target's chart as the whole program, or mark disclosure allowed
when the brief forbids it; the live program page wins.

When the advertised maximum is a percentage of funds at risk, compute the effective ceiling before ranking: cap percent x live funds at risk (the in-scope contract's `totalAssets()` or the protocol's TVL) x token price from a DEX quote. A $100k headline with a 10% cap needs $1M at risk, so a staking contract holding $178k is an ~$18k program. WHY: the headline caps a formula, and pricing deep work against it overpays for a small pool.

Sherlock moved its bug bounties to the new Audit Engine (`app.sherlock.xyz`). Only the singular `/bug-bounty/programs/<n>` route is Clerk-gated. The plural `/bug-bounties/<n>` route that the public listing links to renders the full Details and Scope tabs anonymously: open it in a browser, read `document.body.innerText`, then click the `<button>` whose exact text is `Scope` (the tab is a button, not an anchor; a text-matched anchor click lands on the `/bug-bounty/reports` sign-in), and read again. The URL becomes `?tab=scope` and the panel lists `owner/repo` plus `branch @ shortsha`. Old `audits.sherlock.xyz/bug-bounties/<n>` pages are mixed: some still serve the 2024 detail and scope, others 404, so use them as a cross-check only. The public listing `app.sherlock.xyz/bug-bounties` embeds one JSON card per program with `number`, `title`, `max_payout_cents`, `display_currency`, `live_since`, `last_updated`, `ready` and per-severity `deposit_amount_cents`; parse it for payout, accepted tiers, deposit and page-update date without login. The audit-engine REST API is NOT an anonymous path: `/v1/bug-bounty/programs` answers HTTP 200 with `{"error":"Sign in to use the studio.","code":"unauthenticated"}`, so a 200 status is not proof of data. IDs renumber across the migration (old #5 is now #42), so carry the project name and re-resolve the number from the listing. Read the reward table, not the `Severities it takes` chips: a severity can carry a per-report deposit while the table has no amount, and only table rows pay. Read the deposit-refund terms before pricing a submission, because Sherlock refunds the 250 USDC on valid, duplicate and ordinary-invalid reports: the AI-slop clause is the real forfeiture gate. Recipe: `references/program-recon-and-fork-tests.md`, section "Sherlock post-launch bounties".

When the ask is to cross-check a prior session's claims about a program, use the
generic workflow in `session-crosscheck`: `session_search`, primary-source
verification, stale/wrong/missing classification, `<target>-crosscheck-<date>.md`,
and venue-table sync. For Bugcrowd-specific page extraction, per-target charts
and rolling stats, use `references/bugcrowd-brief-verification.md` after that.

## Target vetting checklist (run before deep work)

1. Rep requirement on the program page <= my rep? Before parking on this gate,
   check whether the platform raises rep from profile fields (HackenProof has
   historically given avatar/country/bio/social points), so a gate can be
   reachable without reports.
2. Scope accessible (not application-gated with hidden scope, KYC, or
   >=1-paid-report gated)?
3. Audit depth (repo PDFs / named firms)?
4. Payout history ($ paid > 0; $0 = unproven)? Pull the platform's own paid total, not the cap: Immunefi exposes `totalPaidAmount`/`totalPaidReports` in the page payload, Cantina and Sherlock do not publish one, and an aggregated `payout` field is a pot. A large cap with a near-zero paid total does not justify deep work. For a new program from a company that already has a program in the register, read the sibling verdict's paid total and fee before ranking: a fresh scope does not reset a zero-paid history.
5. Submission count and its delta between snapshots (a count climbing several reports per day means the easy surface is already picked over)?
6. Language matches my tooling? Verify from the program page's language tags AND the repo's file extension (.sol / .rs / .clar / .move / .cairo) - a protocol's name or an aggregator label can mislead (a "Solana LST" from the list was actually Clarity/Stacks). Run `gh api repos/<o>/<r>/languages` as well: a nominally Solidity repo can hide a large Vyper core that needs a separate compiler. Confirm the compiler and test runner before ranking the target: Cairo needs `scarb` plus a Starknet test runner, Substrate runtime work needs the `wasm32-unknown-unknown` rustup target, and Clarity needs its own toolchain. A Bitcoin-derived chain is a C++ Bitcoin Core fork plus Go indexer, staking and proof services, with no contracts to audit: check the docs and `src/` tree for an EVM module before ranking it as contract work, and otherwise treat consensus code plus the indexer and reward services as the payable surface. When one is absent, park with the named install and source-unlock conditions instead of reading source you cannot turn into a PoC.
7. Known issues / disclosed hacks excluded from scope? Read the list itself (a `security` repo, `KNOWN_ISSUES.md`), not just the fact that one exists.
8. Submission cost (stake/fee) priced against the plausible payout, with the refund terms read: Sherlock refunds its 250 USDC deposit on valid, duplicate and ordinary-invalid reports and forfeits only for spam, AI-slop or a rule breach, so its AI clause is the real cost gate, not the invalidity risk.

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
14. Self-hosted program: portal proven non-demo (no `sample: true` fixtures,
    `/api/*` returns JSON and not the SPA `index.html` fallback), Terms read for
    discretionary awards, a no-contest clause, the liability cap and the
    arbitration venue; every repository named by the scope link enumerated,
    with the surface type recorded?
15. Artifact obtainable: for a mobile target, the current build actually
    downloads (the APKPure download page is not 410, or a Play Store pull path
    exists); for a web target, the host and login/API surface are live. A scope
    hit with no reachable build is not a startable target. For a hardware or
    firmware target, confirm the operator or a partner has the device or lab
    access, or the program accepts emulator evidence; a vendor that demands
    device reproduction cannot be closed from static firmware alone.
    Check the vendor's public source before parking it: a wallet whose
    Play/TestFlight listing is closed can still publish its apps and backend as
    repositories, and a source review is startable with no credentials. A live
    A live API behind gateway client auth (401 at the gateway, not 404 at the
    root) is a dynamic-testing blocker, not a source blocker, so record which half is
    gated before calling the target unstartable. For a wallet product whose
    smart-contract asset has no repo or address, enumerate live accounts from
    EntryPoint `UserOperationEvent` logs and read their EIP-7702 delegation
    before calling the contract scope empty; recipe in the
    `evm-bounty-source-audit` skill, `eip7702-account-recon` reference.
    A host that answers 503 on every path, or completes TLS then resets the
    first GET, is not proven dead from one network. Repeat the probe from a
    second egress in another country (a cloud box): identical results from both
    mean no healthy load-balancer target or a host allowlist, not a geo-block,
    so park the asset until the program confirms it is serving. Why: a 503 from
    an ELB with no healthy target and a regional block look identical from the
    operator's own IP, and only the second vantage separates them.
    Check DNS before calling a host dead or alive. Resolve the name through the
    local resolver and through DoH
    (`https://cloudflare-dns.com/dns-query?name=<host>&type=A`,
    `https://dns.google/resolve?name=<host>&type=A`) and classify:
    NXDOMAIN in both = the asset is not deployed yet (a scope row can be added
    before DNS exists); SERVFAIL in both while the parent DS still validates =
    a broken child zone, not a dead service; local A returning a private or ISP
    address while DoH returns a CDN address = resolver interception, and the
    host IS reachable at the DoH IP with `curl --resolve host:443:<doh-ip>` (SNI
    stays correct). Why: all three present as "connection failed", and only the
    DoH comparison tells you whether the target or your resolver is at fault.
    Do not report a newly added scope asset as "dead" from a single failed GET
    before that check: a scope expansion can land days before the hosts serve.
16. Percentage-capped reward: effective ceiling computed from live funds at
    risk (cap percent x `totalAssets()` x token price), not the advertised
    maximum?

Skip the target if (1), (2), or (15) fails, or if (3) says well-audited AND (4) says $0.


## Reference index

| Topic | File |
|---|---|
| Target vetting details and gates | [references/target-vetting-details.md](references/target-vetting-details.md) |
| Yearn routing, yRoboTreasury scope, yvUSD route | [references/yearn-programs.md](references/yearn-programs.md) |
| Bugcrowd brief extraction, per-target charts, crosscheck | [references/bugcrowd-brief-verification.md](references/bugcrowd-brief-verification.md) |
