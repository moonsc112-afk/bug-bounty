---
name: writeup-intel-digest
description: "Use when shared X links need a verified digest."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [BugBounty, Writeups, X, Twitter, Medium, Triage, Checklist]
    related_skills: [blocked-page-recovery, web-api-bounty-hunt, grounded-citations]
---

# Writeup intel digest

Turn a link dump from an X/Twitter security roundup into a verified summary
plus a compact, actionable checklist. Links may be writeups, tools, agent
skills, repos, or data sites. Companion to `web-api-bounty-hunt`; retrieval
rules live in `blocked-page-recovery`.

## When to Use

The user sends an X post or list of links and asks "apa isinya" / "cek" /
summarize / learn from them. Load this at the start of the task, before
fetching anything. Security roundups mix writeups with tool promos and data
sites, so a thread that looks like writeups can turn out to be a tool review.
Also applies when the user drops the URLs with no question at all: treat it as
a verification-and-digest request, give a per-item verdict plus numbered
next-step options, and do not ask what he wants first. If he re-sends the exact
same link after the digest was delivered, do not redo the fetch: point to the
saved report and re-offer the numbered options still open. WHY: a duplicate
drop is a request to continue, not a new task, and repeating the same
verification spends the turn without advancing it.
Not for choosing a target program (opportunity-vetting /
bugbounty-target-selection) and not for validating one's own finding
(finding-validation-gate). When the drop is a price or market map of AI
providers rather than a writeup, keep this digest shape (verified table, then
numbered options) but take the price, tier and privacy verification from
`ai-model-tooling-vetting`; a plotted monthly cost is a computed token bill at
one assumed volume, not a plan price. When the drop is an agent-platform
architecture post (memory file, skills, hooks, subagent rules, plugin packaging)
rather than a security technique, keep the digest shape but take the claim checks
from `ai-model-tooling-vetting` ("Agent-platform architecture claims"): the
deliverable is a per-layer verdict plus the mapping onto the user's own harness,
not a bounty checklist. When the dropped links announce a new program or
program changes (new scope, reopening, payout change) rather than techniques,
hand the task to opportunity-vetting and bugbounty-fyi-monitor and use their
program-status recipes; those posts name programs, not writeups. This handoff
holds even when the user dropped the links with no question: a silent dump of
bounty announcements is a program vetting job, not a writeup digest. When the
drop is a job-board or career-advice thread (where to apply, salary and equity
tips), keep this digest shape but hand the claim checks to
`promo-deal-verification` and its `promo-deal-verification: references/job-and-gig-offers.md` (job-board
section): confirm each board is live, match every pay figure to a role stage in
live listings, and report the country and timezone gate before the boards. A
job search is not a bounty target and not a security technique.

## Workflow

Steps 1 to 3 live in references; load the one you need before fetching anything.

1. Post and article retrieval: `references/retrieval.md`.
2. Tool, skill and data-site verification: `references/tool-and-site-verification.md`.
3. Writeup triage: `references/triage.md`.

### 4. Deliver in two layers

1. Chat answer: numbered or tabular summary of ALL items (so nothing is silently
   dropped), a provenance note (live render vs member-only teaser), then a
   prioritized Web/API focus section. Mark explicitly which items are off-scope
   (kernel/CVE news) and which are weak.
2. A file the user can keep: write the checklist to a stable path (home dir, not
   scratch, since scratch is pruned) and deliver it with `MEDIA:/absolute/path`.
   The ready-made template is `references/web-api-checklist-template.md`.
   That template is Web/API-specific. For a smart-contract methodology article
   or researcher profile, write a workflow checklist adapted to the user's
   actual stack instead of copying the Web/API sections, and mark every
   earnings, payout and severity figure as the author's claim. Use
   `templates/stack-adapted-workflow.md` for that artifact. A method-guide
   workflow file is a different artifact class from the Web/API field
   checklist, so keep them as two named stable files and state in each which
   one it is rather than merging unrelated material into one document.
   When the method guide is an AI bug-bounty workflow written for Web/API,
   adapt only the absent-case test (missing field or signer rather than a wrong
   value), the generation versus validation split on client-carried signed
   payloads, and the closed-ground ledger with its recorded conditions. Drop
   HTTP session stripping, tenant IDs and ViewState as off-stack for EVM/Solana.
   WHY: those three mechanisms survive a chain change, the HTTP plumbing does
   not, and copying it sends a smart-contract hunt after requests it cannot run.

   The same template also fits a workflow derived from the operator's verified
   installed toolchain when the shared post is a tool list rather than an
   article. In that case state in the provenance note that the source is the
   toolchain check, not the post, and record the exact tool versions observed.
   Before delivery, run an explicit regex scan on BOTH the written file AND the
   chat answer before sending it, fix every hit, and rescan:
   `re.findall(r'[\u4e00-\u9fff]+', text)` plus `text.count('\u2014')`, then
   check for stray English connector words and copy-paste artifacts. Scope the
   scan to authored prose by stripping fenced verbatim blocks first, so source
   punctuation inside a quoted payload is not rewritten. WHY: a visual pass
   misses single CJK words and stray tokens buried mid-sentence, and the
   processor reads them as source language, while editing a verbatim block
   damages the artifact itself. A clean scan of the durable file proves nothing
   about chat prose composed afterwards, so run the same regex over the answer
   text immediately before sending it.
   Also verify that every numbered step from the source article, and every part
   of a split multipart prompt, is present. WHY: translated and templated prose
   silently picks up source-language words the reader then has to decode.
   Scan the WHOLE artifact line by line for fused-word damage, not only the
   opening paragraph and numbered options: joined words with a duplicated seam
   letter, an Indonesian root carrying an English suffix (a root plus `ly`),
   and stray doubled punctuation. A regex pre-pass flagging doubled vowels,
   `\w+ly` / `\w+ing` endings, and a case-seamed fusion
   (`re.findall(r'\b[a-z]{2,}[A-Z][a-z]+', text)`) gives candidates for the slow
   read. WHY: typing damage in ordinary Latin-script prose ships in the artifact,
   and neither the CJK and em-dash regexes nor the suffix pre-pass sees a seam
   marked only by a capital letter.
   When the payload is a prompt split across
   numbered reply statuses, fetch each status id from the attached context
   with the fxtwitter id-only route and concatenate them in order into one
   file; do not leave the user to reassemble the thread himself.
   Store a prompt payload verbatim in the durable file, typos and source
   punctuation included, and put any cleaned-up variant in a separate named
   section. WHY: the exact string is the artifact the operator wants to paste,
   and silently fixing a typo turns a verified copy into a different prompt.

Keep ONE canonical checklist file. When a later thread yields extra patterns,
merge them into that same file and remove the intermediate addendum, so the
user never has to combine two documents. Mirror the merged result back into the
skill's reference template when it changes. Patch three places in one pass: the
body section, the condensed index near the end of the file, and the provenance
table; then confirm the canonical file and template are byte-identical. WHY:
the index and provenance table are easy to leave stale, which makes the
checklist contradict itself, and a drifting template silently drops the new
pattern on the next copy.
The canonical Web/API file is `<home>/checklists/web-api-checklist.md`, in the
`checklists/` dir beside AGENTS.md. Check it before creating any checklist;
patch it in place and mirror substantive changes to
`references/web-api-checklist-template.md`. When copying the template through
`read_file`, strip the `N|` line-number prefixes before writing, or the canonical
file inherits them. WHY: the prefixes are read_file output formatting, not
document content, and they break every later patch match.

Overwrite guard: `write_file` refuses to replace a file whose last read was a
paginated one (an `execute_code` `read_file` with `limit`, or a `read_file` with
`offset`/`limit`). Read the whole file in ONE plain `read_file` call before a
full rewrite, or use `patch` for a targeted merge. Do not retry the same
blocked `write_file` call repeatedly.

Distill patterns, not titles. The durable lesson from a $1000 IDOR is "derived
endpoint (`/diagram`, `/export`, `/preview`) skipped the authz that sibling
endpoints enforced", not the payout amount.
The same shape recurs outside Web/API, so carry it across domains instead of
re-deriving it: two sibling enforcement paths where only one carries the
parameter the invariant needs (a proof verifier that checks length beside a
short variant that only checks the root). When the finding's value is the
pattern rather than the target, use `references/bug-pattern-transfer.md` to
restate it as one invariant, one divergence and one test
A path wordlist or header dump is a test-input reference, not a field pattern.
Keep it in reports/ or a notes file; do not paste its variants into the canonical
Web/API checklist when that checklist already carries the denial-baseline plus
body-hash differential rule. WHY: raw variants without a baseline turn a
verified test into noise and make future hunts repeat requests that prove nothing.

When the thread is a tool roundup, give each item a one-line verdict
(use / skip / needs audit) with the evidence behind it, then say which of them,
if any, is worth turning into a reusable skill. When a numbered pick turns the
roundup into a hands-on lab, quote the exact run command and pass/fail counts in
the durable report, and label every unrun item `needs audit` instead of implying
the matrix row was exercised. Why: a clean matrix reads as verified evidence even
when only one row had a PoC actually run. When the user picks an install
follow-up, hand off to `windows-package-upgrades` and its
`windows-package-upgrades: references/github-release-binary-install.md`: verify the release digest and
any `checksums.txt` before copying a binary, and report the installed version
only after the binary actually runs. When the headline credits a set
of named companies for the whole list, count how many entries actually belong
to those companies and state the mismatch instead of repeating the headline's
attribution. A single tool is rarely a new
skill; prefer extending an existing class-level skill with a reference.
When he asks what can be learned from the drop (`skill apa yang bisa
dipelajari`, "ada skill gak"), answer with a learning map instead of a
checklist: per item give the mechanic with file-level evidence, the on-stack
adaptation, the artifact to build, the pass gate and the effort, then a
recommended order and an explicit do-not-build line. Use
`templates/learning-map.md`. Count what he already owns before proposing a
skill: a pattern already named in `references/bug-pattern-transfer.md` or
present in the local library gets "already owned", not a new skill. WHY: the
one reusable asset in a link drop is usually a mechanic buried in a generator
script rather than the headline item, and an uncounted proposal duplicates a
skill he already loads. When a
writeup in the same thread describes a pattern that a shared skill bundle already
names (a race-condition finding and an external Claude-BugHunter reference named hunt-race-condition, for example),
cross-map them and say no new skill is needed. Keep the per-item evidence in a
compact triage note under `<home>/reports/`, using `<home>/checklists/` only for
genuine Web/API patterns, with the verdict table up front and the source checks
below it. Before creating that note, scan `<home>/reports/` for an earlier
report on the same theme, read it, and cross-map what it already established
instead of writing a parallel artifact. A later numbered-option pick that adds
items to that theme is the same artifact continuing: patch the new items into
the existing note, replacing any candidates-to-check placeholder, instead of
creating an addendum file. WHY: two digests on one theme become two files the
operator must combine himself.
A PoC or exploit repo digest belongs in that third artifact class, and
  so does an infrastructure or container privilege-escalation method thread:
  neither is a Web/API field pattern, so keep it in reports/, not the canonical
  checklist, and state plainly how many items apply to the operator's stack,
  including zero. WHY: a host or container primitive is not an endpoint test, and
  copying it into the Web/API checklist sends future hunts after requests that
  cannot exercise it.

Close with a short numbered list of next actions (the user picks by number).
This operator answers those menus with terse digits: a single number selects one item. For several picks, separate them by spaces, a hyphen, or the word `lalu` (`1 2 3`, `2-1`, `1 lalu 3`) and execute them left to right in one pass. State the interpretation in one line, then carry out the whole sequence without asking him to repeat himself. One exception: when one pick's artifact records a fact that another pick changes (a version, a path, an installed state), run the changing pick first and say in one line why the order moved. WHY: he selects from menus and expects the chosen work carried to completion, and documenting a value before the same pass changes it ships a stale fact.

Put the on-stack action first. This operator's paying stack is EVM/Solana
smart contracts; a Web/API, AI-agent, or kernel item is practice, not payout.
Label off-stack options plainly, do not offer a build-a-lab follow-up for a
zero-relevance link drop unless he explicitly asks, and after a second off-stack
digest recommend stopping. WHY: a menu of interesting off-stack work creates
drift, and he has said only loss-of-funds smart-contract findings pay.
When the chosen action applies a pattern to a live target, hand off to
`web-api-bounty-hunt`: carry the pattern as a hypothesis, require a minimal
read-only differential before treating it as applicable, and keep the field
checklist as the source of candidate tests. Verify the current engagement's
written scope before calling any host a live target, and search the whole scope
store before declaring none: per-program scopes are under
`E:/audit/<target>/scope*` here, while `Documents/*bounty*.md` are vetting notes
whose "scope hidden until application approved" line describes the public page,
not the absence of a local scope file. Cross-check the inventory with
`find E:/audit -maxdepth 3 -iname '*scope*'` before declaring none, because a
file-search glob can return empty while the files are present. A stored scope
file is a snapshot, so re-read the live policy before probing. A scope file listing only contract
addresses means the Web/API pattern has no target there. When none exists, say
so plainly and deliver a target-agnostic field test matrix with the request
variations and required evidence. Never report a simulated or paper
test as verification, and do not probe an out-of-scope domain to manufacture a
result. WHY: the operator counts honest negatives as progress, and an
unauthorised probe creates real exposure for no finding.
Write in the user's register: casual Indonesian for this operator, no em-dashes.
Keep Chinese source terms only when they are the actual product, model, or API
name; translate connective words and explanations into Indonesian rather than
leaving them mid-sentence from the source language.

When he asks "ini semua untuk apa" or "cukup gak", answer with the criterion:
payout versus learning. Name which artifacts are off-stack and say plainly that
a lab or a skill does not advance a bounty until a matching target exists. Give
one on-stack next step; do not defend the work or open another off-stack menu.

## References

- [references/x-post-verification-recipe.md](references/x-post-verification-recipe.md)
  - proven recipe for a shared X post: mirror + Jina, quoted article blocks, image OCR with the Windows backslash-path trap, four-surface attribution check, live-release filtering, dead Drive/PDF payload recovery, and verdict shape. Load this first when the post's payload is an image, a PDF, or a promo caption.
- [references/web-api-checklist-template.md](references/web-api-checklist-template.md)
  - field checklist + report skeleton, merged from multiple writeup threads;
    copy and adapt per target
- [templates/stack-adapted-workflow.md](templates/stack-adapted-workflow.md)
  - skeleton for turning a generic method-guide article into a durable,
    stack-specific workflow file; copy and fill with the operator's real tools
- [templates/learning-map.md](templates/learning-map.md)
  - skeleton for "what can I learn from this drop": per-skill mechanic, on-stack
    adaptation, artifact, pass gate, effort, then an order and a do-not-build line
- [references/video-and-image-payloads.md](references/video-and-image-payloads.md)
  - frame sampling and OCR recipe for X posts whose content is a video or image
- [references/poc-repo-verification.md](references/poc-repo-verification.md)
  - one-call GitHub inventory, runnable-completeness diff, threat-model checks and
    verdict shape for linked repos of exploit PoCs
- [references/onchain-artifact-verification.md](references/onchain-artifact-verification.md)
  - read-only proof of a claimed on-chain artifact: Solana metadata PDA derivation,
    uri offset, EVM code/log checks, and what counts as evidence of a redeploy
    rather than a fix
- [references/dead-spa-data-recovery.md](references/dead-spa-data-recovery.md)
  - recover a curated dataset from an archived static bundle when the live app
    ships a redacted API key, plus the reader-cache trap and link-health sweep
- [references/curated-bounty-index-audit.md](references/curated-bounty-index-audit.md)
  - two-layer audit for a curated bounty-writeup index: article and social
    link health with content match, then per-row payout evidence.
- [references/bug-pattern-transfer.md](references/bug-pattern-transfer.md)
  - turn a finding from another chain or domain into one reusable bug class:
    the transfer test, plus writer-outlives-reader, asymmetric sibling checks
    and pinned-wrong-reference with their on-chain instances and impact bars.
- [references/agent-skill-sandbox-trial.md](references/agent-skill-sandbox-trial.md)
  - pinned-release install, isolated HOME and runtime, dry run, doctor/validate, and visual output check when the user asks to trial a vetted agent skill or CLI.
- [references/agent-skill-marketplace-claims.md](references/agent-skill-marketplace-claims.md)
  - verify install-count and leaderboard claims from skills.sh: telemetry source,
    combined-total arithmetic, the audit triad, and how a screenshot dates itself
- [references/tool-promo-local-claims.md](references/tool-promo-local-claims.md)
  - verify a tool promo against repo, registry and star-shape claims, discover
    whether the host already runs it as an MCP, and smoke-test both fetch paths
- [scripts/windows_ocr.ps1](scripts/windows_ocr.ps1)
  - WinRT OCR reader for a single image path; returns one line per recognised line
- `web-api-bounty-hunt` - the full authenticated hunt workflow this checklist serves
- `blocked-page-recovery` - X mirrors, Jina, archive fallbacks, fake-success detection
- `bugbounty-target-selection/references/public-report-corpora.md` - REST/MCP
  recipe for disclosed-report corpora when a roundup links a data site


## Reference index

| Topic | File |
|---|---|
| Post and article retrieval | [references/retrieval.md](references/retrieval.md) |
| Tool and data-site verification | [references/tool-and-site-verification.md](references/tool-and-site-verification.md) |
| Writeup triage | [references/triage.md](references/triage.md) |
