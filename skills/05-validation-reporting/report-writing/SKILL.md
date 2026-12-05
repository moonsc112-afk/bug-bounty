---
name: report-writing
description: "Use when writing a bounty report."
version: 1.1.0
sources: community, operator_experience
---

# REPORT WRITING

Impact-first. Human tone. No theoretical language. Triagers are people.

Write every report, email, and user-facing document for this operator with NO
em-dash. Replace separators with a comma, colon, semicolon, or full stop. A
cleanup request applies to all future output, not just the file currently being
edited. Leave quoted material verbatim: an em-dash inside a block quote from the
program's documentation or an audit report stays, because rewriting it breaks the
quote. Clean the prose around the quote, not the quote itself. If a document is produced by a build script, patch the generator or
regenerate after any manual edit, otherwise the next build silently restores
what you removed.

Never round-trip a generated report through a line-numbered `read_file` view.
The display prefixes (`1|`, `2|`) get written back and corrupt the file. Re-author
the section with `write_file`, or strip `^[0-9]+\|` and verify before hashing.

---

## THE MOST IMPORTANT RULE

> **Never use "could potentially" or "could be used to" or "may allow".**
> Either it does the thing or it doesn't. If you haven't proved it, don't claim it.

```
BAD:  "This vulnerability could potentially allow an attacker to access user data."
GOOD: "An attacker can access any user's order history by changing the user_id
       parameter to the target user's ID. I confirmed this using two test accounts:
       attacker@test.com (ID 123) successfully retrieved victim@test.com (ID 456)
       orders, including their shipping address and payment method last 4 digits."
```

---

## TITLE FORMULA

```
[Bug Class] in [Exact Endpoint/Feature] allows [attacker role] to [impact] [victim scope]
```

**Good titles (specific, impact-first):**
```
IDOR in /api/v2/invoices/{id} allows authenticated user to read any customer's invoice data
Missing auth on POST /api/admin/users allows unauthenticated attacker to create admin accounts
Stored XSS in profile bio field executes in admin panel — allows privilege escalation
SSRF via image import URL parameter reaches AWS EC2 metadata service
Race condition in coupon redemption allows same code to be used unlimited times
```

**Bad titles (vague, useless to triager):**
```
IDOR vulnerability found
Broken access control
XSS in user input
Security issue in API
Unauthorized access to user data
```

---

## SEVERITY DECISION GUIDE

### Critical (P1)
- Full account takeover of any user without interaction
- Remote code execution
- SQLi with ability to dump/modify entire DB
- Auth bypass to admin panel
- SSRF to cloud metadata → IAM credentials exfil

### High (P2)
- Mass PII exposure (email, phone, SSN, payment data)
- Privilege escalation from user to admin
- SSRF reaching internal services (data returned)
- Stored XSS executing for all users of sensitive feature
- Payment bypass / financial loss without limit

### Medium (P3)
- IDOR on specific user's non-critical data
- XSS on low-sensitivity page requiring victim interaction
- CSRF on important but non-critical action
- Rate limit bypass on OTP (with effort demonstrated)

### Low (P4)
- Information disclosure (non-sensitive, no PII)
- Clickjacking on sensitive action WITH working PoC
- CORS on limited data

---

## SEVERITY SELF-ASSESSMENT

Each YES raises severity:
```
1. Exposes PII / health / financial data of other users?        → +1 severity
2. Allows account takeover or privilege escalation?             → +2 severity
3. Requires ZERO user interaction from victim?                  → +1 severity
4. Affects ALL users (not specific condition)?                  → +1 severity
5. Remotely exploitable with no internal network access?        → baseline for High+
```

---

## DOWNGRADE COUNTERS

| Program Says | Counter With |
|---|---|
| "Requires authentication" | "Attacker needs only a free account — no special role or permission" |
| "Limited impact" | "Affects [N] users / exposes [PII type] / $[amount] at risk" |
| "Already known" | "Show me the report number — I searched hacktivity and found none" |
| "By design" | "Show me the documentation stating this is intended behavior" |
| "Low CVSS" | "CVSS doesn't capture business impact — attacker can extract [X] in [Y] minutes" |
| "Not exploitable" | "Here is the exact response showing victim's data returned to attacker session" |

---

## Hardening notes are a different artifact from a finding

A defense-in-depth observation, an operational recommendation, or an improvement suggestion is not a vulnerability report. Write it as its own document with these rules:

- Open by saying explicitly that no exploitable issue was found and no reward is requested. Do not borrow a vulnerability title, severity, or impact section; a hardening note wearing a finding template reads as an overclaim.
- State the invariant that is currently true and what would have to change for it to break. A passing regression test with a flipped-input control is the right evidence; an exploit PoC is not.
- Do not attach exploit code, test patches, or repo diffs to the first note. Offer them in one line and send them only on request.
- Programs commonly publish two channels: a security email for private reports and a public community channel for improvements. Repository `SECURITY.md` files may name a third. Do not silently pick one. Draft for the private channel when the security impact is uncertain, add one short question asking which channel they want, and let the operator choose.

For an email handoff, deliver the subject line, the absolute body file path, and numbered send steps (fill the name, copy the body, keep the subject, do not attach artifacts, save the sent copy, wait for the stated acknowledgement SLA). Never send it and never type credentials. This is the same operator-owned submission boundary as the self-hosted form: the agent prepares the draft and the proof, the operator performs the public action.

When no mail account is configured, also build a ready-to-open `.eml` with `To`, `Subject`, `X-Unsent: 1`, the body, and the attachments, plus a plain-text copy. The operator opens it in their own client. Do not attempt SMTP setup and do not ask for an app password in chat.

## Hosted submit forms: the PoC is a fenced block in the body, pasted intact

When the operator says to package a report "like the last one", the deliverable is always the same set: fence check, number reconciliation against the cited artifact, an LF `<name>-submission.md` copy, the copy page, and the title plus severity for the form. Reconcile first; every number fix invalidates the copy and the page.

Sherlock and the hosted platforms render and validate the report body you type into the form. Their own warning says the PoC must be added as a code block inside the report, not as a gist or a file, and a badge reading "No code block yet" stays up until a fenced block is detected. Never attach the report when the form says that. The local `.md` is a clipboard source, not a deliverable.

Never assume the operator can copy a long report out of rendered chat. The renderer drops fence lines, elides long lines mid-identifier, and masks secret-shaped assignments (`apiKey: '...'` arrives as `apiKey: ***`), so the paste loses the code block and the PoC stops compiling. Clipboard from the file is the default, or build a copy page with `scripts/make_copy_widget.py`. Procedure, verification commands and post-paste checks: `references/hosted-form-paste.md`.

When the operator explicitly asks for the full text in chat, give one plain-text block with `===== TITLE =====`, `===== SUMMARY =====`, `===== DETAILS =====`, `===== PROOF OF CONCEPT =====`, `===== IMPACT =====` separators, then a field-to-line-range index for each block. The operator copies the exact range for each form field; do not make them reconstruct the report from rendered prose. Keep the canonical file on disk and attach it as the fallback.

## Make every number and proof pointer resolve to its artifact

A fenced block of program logs satisfies the form's code-block check without being a PoC. The proof requirement is a runnable harness, so append the test source and the command that runs it; a logs-only body reads as evidence of a run nobody can repeat.

Recompute each cited figure from the artifact the body names, in code, before packaging:

- A regenerated census or scan overwrites the snapshot the draft was written from. If the slot, row count, or totals no longer reproduce, update the body to the artifact on disk, or freeze the original snapshot beside the submission and cite that path with its sha256. Never ship a body whose numbers exist only in a file that has since changed.
- Try the plausible alternative set before calling a figure wrong: a total that looks high may be the sum over the wider population rather than the flagged subset. Fix the antecedent, not the number.
- Keep the unit the sentence claims. Obligations, borrow rows and slots count differently; a row count written as an obligation count survives review only until someone recounts.
- Recheck prose arithmetic, especially basis points: 5 bps is `9995/10000`, not `9950/10000`. A wrong multiplier beside a right result is enough for a reviewer to distrust the rest.
- A local absolute path (`E:/audit/...`) is not evidence for an external reviewer. Inline the log or the source, or replace the path with the exact command plus the artifact hash.

Reconciliation patterns, the freeze-and-cite recipe and the verification script: `references/artifact-consistency.md`.

## Pin the released tag, not the tested HEAD

Name the released tag and the commit the PoC actually ran on, and prove the affected files are identical. Resolve the tag with `git rev-parse vX.Y.Z`, then run `git diff <tag>..<tested-commit> -- <affected files>`; an empty diff lets the header say "v2.1.4 (tag `<tag-sha>`); PoC executed on `<tested-sha>`; the affected files are identical between the two commits". WHY: a report that calls a branch HEAD "the affected version" invites a "not reproducible on the shipped build" rejection, and the program patches and pays against the tag.

## Check the release branch that targets main

Before submitting, inspect the open release PR for the next version. Diff the affected files at its head: if the vulnerable pattern is gone, the finding may already be fixed in the next release and must be reframed or held. If it is unchanged, add a short "Upstream status" line naming the branch, its head and the unchanged pattern. WHY: triage checks the latest branch first, and a finding already patched there becomes a known issue.

## The PoC spec must reproduce on the released tag

Hardening the audit copy changes the repo spec to assert the fixed behavior, so that spec no longer reproduces the finding. Package a separate spec reconstructed for the released tag, name the checkout it targets, and keep the pre-fix output in the evidence file. Never point a submission at a spec that passes only on the patched tree: the triager runs it and sees a rejection.

## Sequence multiple findings on one program

Submit the strongest finding first and hold the weaker sibling until triage answers. The first response usually states how the program reads its exclusion clause, and that answer decides whether the weaker finding is worth the fee and the reputation risk. Put the rule in the operator checklist: accepted or clarification means submit the second; exclusion or duplicate means park it.

## THE 60-SECOND PRE-SUBMIT CHECKLIST

```
[ ] Title follows formula: [Class] in [endpoint] allows [actor] to [impact]
[ ] First sentence states exact impact in plain English
[ ] Steps to Reproduce has exact HTTP request (copy-paste ready)
[ ] Response showing the bug is included (screenshot or JSON body)
[ ] Two test accounts used — not just one account testing itself
[ ] CVSS score calculated and included
[ ] Recommended fix is 1-2 sentences (not a lecture)
[ ] No typos in endpoint paths or parameter names
[ ] Report is < 600 words — triagers skim long reports
[ ] Severity claimed matches impact described — don't overclaim
[ ] Never used "could potentially" or "may allow"
[ ] Artifact prose has no stray tokens from another language; grep the final file for scripts outside the document's language
[ ] No line-number prefixes from a read_file round-trip; grep for `^[0-9]+\|` and strip before hashing
[ ] Every numeric error code cited matches its name in the SDK IDL or the program's own error table
[ ] After any edit to a manifest-covered report, regenerate the manifest and re-verify with sha256sum -c
[ ] PoC is reproducible by triager from a fresh state
[ ] Body carries runnable PoC source, not only a fenced log block
[ ] Every figure recomputed from the artifact the body cites, basis points included
[ ] No citation to a local path the platform cannot open
[ ] PoC sits in the report body as a fenced block, not a gist or attachment; fences counted at column 0 before the paste
[ ] Field values fit the rendered form's maxlength; counts checked programmatically
[ ] Attachment format is in the form's accept list; TXT/PDF/ZIP evidence bundle built when accepted
[ ] Hardening note opens with "no finding, no reward requested" and asks which channel
[ ] Email handoff gives subject, body path and numbered send steps; agent did not send
[ ] Release tag resolved; tested commit's affected files identical to the tag; both named
[ ] Open release PR checked; upstream status line added when the pattern is unchanged
[ ] PoC spec reproduces on the released tag, not only on the patched audit tree
[ ] Multi-finding order: strongest first, weaker held until triage responds
[ ] Submission handed off as field-by-field text + attachment path; agent did not submit
```

---

## HUMAN TONE GUIDELINES

**Write to a person, not a system:**
- Triagers are tired. Get to the impact in sentence 1.
- Use "I" not "the researcher" — you found it, own it
- Short paragraphs, bullet points for steps
- Hyperlink relevant docs if needed

**Escalation language (when payout is being downgraded):**
```
"This vulnerability does not require any special privileges — only a free account."
"The exposed data includes [PII type], which is subject to GDPR requirements."
"An attacker can automate this with a simple loop — all [N] records in minutes."
"This is exploitable externally without network access to any internal system."
"The impact is equivalent to a full data breach of [feature/data type]."
```

**Avoid:**
- Jargon the triager might not know
- 5-paragraph explanations of what IDOR is (they know)
- Theoretical chains ("could be combined with X to...")
- Passive voice ("it was observed that...")
- Qualifying language ("seems to," "appears to")

---

## STEPS TO REPRODUCE FORMAT (triager-optimized)

```markdown
**Setup:**
- Account A (attacker): email=attacker@test.com, ID=111
- Account B (victim): email=victim@test.com, ID=222
- Both created via normal registration — no special access

**Steps:**

1. Log in as Account A
2. Send this request (replace `111` with victim ID `222`):

\```
GET /api/v2/resource/222 HTTP/1.1
Host: target.com
Authorization: Bearer ACCOUNT_A_TOKEN
\```

3. Response contains Account B's private data:

\```json
{"id": 222, "email": "victim@test.com", "name": "Victim User", "address": "..."}
\```

**Expected:** 403 Forbidden
**Actual:** 200 OK with victim's private data
```

---

## Program-rule alignment and honest proof claims

When a report mixes evidence tiers, label each finding as live-confirmed, mock-confirmed, or source-only in its status line and in the pre-severity answers. A live control in one finding does not upgrade a mocked sibling; a mock proves the code path, not the deployed behavior.

When a PoC relies on a declared substitution (a substituted signer key, a synthetic balance, a controlled
clock), quote the program's verbatim proof or eligibility rule in the report and label the risk in the
opening section. State separately which part of the proof is visible from program logs or chain data before
the substitution matters, and which step needs it. WHY: eligibility is judged before severity, and a
substitution disclosed only in a footnote reads as concealment rather than honesty.

When the substitution is a patched rejecting layer (for example, a blockifier check gated off so a flow-test harness can emit execution info), say exactly which layer was patched and that the layer under test was untouched. Call the result a soundness or divergence finding unless a victim path reaches loss of funds; a patched builder is not an exploit, and a triager will treat an overclaimed payout as a false positive.

When the program excludes curator, manager, or other privileged-role decisions but names the exact impact
class, the opening scope paragraph is not a footnote: quote the class verbatim, name the attacker role and
victim, and state why the protocol-enforcement gap controls rather than the role's discretion. A hidden role
precondition reads as concealment. The structure lives in the `finding-validation-gate` skill's scope and submission-order reference.

Claim independent verification or reproduction only when a persisted artifact supports that exact claim.
Name the supported fact instead of upgrading it, for example "a separate agent re-read 19 configuration
values, 19 of 19 passed" rather than "a second person reproduced the PoCs". WHY: one unsupported
verification claim damages the credibility of every other number in the report.

When the operator asks for a draft before the PoC has been run, produce a
working draft with explicit `[TOFILL]` markers and a `DRAFT ONLY` header, and
state in chat that it is not submittable. Never fill an observation field with
a plausible example value, and never let the draft imply a card, transaction or
impact was observed. Regenerate the draft and its hash manifest together once
real evidence arrives, and again after every later text edit, so no stale
placeholder or stale hash survives into the send kit.

Carry a first-class "what I am not claiming" section in submission reports too: unresolved inferences,
classes that were measured but not individually reproduced, and conditions never observed live. WHY: a
bounded claim survives triage; a claim that has to be walked back does not.

When the finding is a design observation rather than an exploit, write it as one: open with the gross
mechanism and the countervailing economics, state that the protocol's docs call it intended and that
net impact is negative or zero, and submit at the lowest valid reward tier. Do not use theft, exploit,
or drain framing for behavior the protocol documents as intended; a triager reads that as a
false-positive signal. If the program's reward table has no informational tier, file at Low only after
telling the operator that Informational is not paid.

Governance-authorized minting is not unauthorized minting. If the attacker passes a proposal through the
deployed quorum, the mint is authorized by governance. Call it a quorum or parameter risk, disclose the
trusted Gov role and any admin or design exclusion, and do not use the Critical unauthorized-minting
bullet unless the program explicitly pays governance capture.

When the operator asks you to name your shortcomings, produce an unsanitized limitations ledger with concrete process mistakes (wrong target, stale claim, undetected layout defect, unverified assumption, skipped check), not an apology. Pair it with a ranked list of remaining surfaces, each with its unblocking condition, and deliver it in the requested format. WHY: the operator wants a usable review document a later session can act on, and a ranked lead list turns the self-critique into work.

## Prior CVEs and duplicate policy

Before writing a local privilege-escalation report on a product with a public CVE history, search the component and the program's duplicate or known-issue rules. If the current build still carries the root cause, frame the report as a regression or a distinct vector and cite the prior CVE with its affected and fixed versions. If the same mitigation covers it, say so plainly; a first-valid-report rule can make it a duplicate regardless of the new vector. A current-build marker plus the old CVE is a legitimate report; staying silent about the CVE is not.

## Closed or out-of-scope findings are portfolio samples

When the program is finished, paused, or the affected file is explicitly out of scope, the report is a portfolio sample. Put the program status and the exclusion in the header, do not imply it was submitted, and do not price a submission fee or promise a payout. Keep the root cause, PoC and fix precise; a technically correct finding on a dead program is not a payable report. If the operator wants it for a portfolio, say which parts transfer (the bug class, the PoC, the fix) and which do not (severity, payout, platform credit).


## Reference index

| Topic | File |
|---|---|
| Submission templates: HackerOne, Bugcrowd, Intigriti, Immunefi, Cantina, Mantis | [references/templates-and-cvss.md](references/templates-and-cvss.md) |
| CVSS 3.1 and CVSS 4.0 quick tables | [references/templates-and-cvss.md](references/templates-and-cvss.md) |
| Submission packaging, advisory and cross-check dossier | [references/templates-and-cvss.md](references/templates-and-cvss.md) |

## Related Skills & Chains

- **`finding-validation-gate`** — When deciding whether to write a report at all. Workflow primitive: NEVER open this skill before `finding-validation-gate`'s 7-Question Gate passes; a finding that fails the gate should be killed, not written up.
- **`bugcrowd-reporting`** — When the target is a Bugcrowd program. Workflow primitive: this skill's body template is the foundation; `bugcrowd-reporting` overlays VRT selection, severity-request paragraph, OOS-clause rebuttals on top.
- **`evidence-hygiene`** — When PoC screenshots / HARs are being attached to the report. Workflow primitive: every artifact referenced in the "Supporting Materials" / "Proof of Concept" section gets routed through `evidence-hygiene` for cookie + PII redaction before attachment.
- **Engagement mode check** — Confirm via `bounty-hunt-pipeline` P0 whether the work is bug bounty or an external red team. No red-team report template is installed here; for a red-team audience use this skill's structure with Subject / Observations / Description / Impact / Recommendation / PoC.

---

## Operator Notes (Claude-BugHunter)

> Engagement-derived additions to the vendored foundation. Wisdom from real
> authorized engagements + Phase 2 verification across this repo's 31+
> skill-area live tests. The upstream methodology covers the WHAT; this
> layer covers the WHEN-IT-ACTUALLY-WORKS and the FAILURE-MODES.

### Title formula in practice

`<asset> | <bug class> | <impact>` — three components, no fluff. Triagers read titles in roughly three seconds and use them to order the queue.

- BAD: "Interesting finding on /api/users"
- BAD: "IDOR vulnerability in API"
- GOOD: "Authenticated IDOR on /api/users/{uid} -> admin email + role disclosure"
- GOOD: "Unauthenticated SSRF on /preview?url= -> AWS metadata 169.254.169.254 reachable"

The bad titles get opened last. The good titles get opened first. Same finding, different queue position, different triage day, different payout speed.

### What triagers actually read

Their reading sequence on a fresh report:

1. **Title** (3 seconds)
2. **First paragraph of impact / summary** (15 seconds)
3. **The curl command or HTTP request block** (30 seconds)
4. **Reproduction steps** (only if the first three were convincing)
5. **Everything else** (only on follow-up review)

Optimize the top of the report ruthlessly. Save narrative for the middle. Triagers who are convinced by step 3 will rubber-stamp the rest; triagers who aren't convinced by step 3 won't read step 5.

### CVSS 3.1 vs Bugcrowd VRT vs H1 default severity

These three systems disagree about 30% of the time. The most common gap: a finding that scores CVSS 7.x (High) maps to Bugcrowd P4 (Low) or H1 Medium-default. When the platform default rates lower than CVSS:

1. **File the severity-request paragraph as the first body section.** Bugcrowd respects this. (See `bugcrowd-reporting` for the canonical template.)
2. **Anchor the request in CVSS vector string + business impact, not feelings.** "CVSS 3.1 AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N = 7.5 High because Confidentiality:High applies to cross-tenant data exposure."
3. **Cite the platform's own VRT entry** that matches your finding. Don't argue against the platform; route within it.

An authorized bug-bounty engagement saw P4-default findings escalated to P3 via the severity-request paragraph. The escalation isn't automatic — you have to ask, with grounded reasoning, in the first body section.

### Evidence rotation

Everything in the submission body is logged forever by the platform. Operate accordingly:

- Use throwaway test accounts created specifically for the engagement.
- Rotate cookies / tokens after each submission (don't reuse the cookie that's pasted in the report).
- Never paste production cookies, real user emails, or real PII into the report body — redact in the PoC step.
- Screenshots of admin panels: blur the user list, blur the URL bar if it contains tokens.

Cross-link `evidence-hygiene` for the full capture-and-redact protocol.

### Templates by platform — when they differ

| Platform | Tone | Required Structure | Severity Mechanism |
|---|---|---|---|
| HackerOne | Narrative | Summary -> Steps -> Impact -> Suggested fix | Triager-set, contestable |
| Bugcrowd | Structured | Severity request -> VRT category -> Title -> Body -> Remediation | VRT-default + manual override paragraph |
| Intigriti | Between | Summary -> PoC -> Impact -> Recommendation | Researcher-proposed, triager-confirmed |
| Immunefi | PoC-first | Working PoC code -> Walkthrough -> Impact -> Severity | Foundry/Hardhat code is the primary deliverable |

Picking the wrong template style costs validity. A narrative-heavy Bugcrowd report misses the VRT mapping the triager needs; a structured H1 report reads as terse and gets follow-up questions that delay payout.

### The single biggest report-writing mistake

Claiming an attack works "in theory" or "could be chained to [bigger impact]" without demonstrating it. Triage-validation Q6 (impact beyond technically possible) kills these on the validation side; report-writing has to mirror it on the writing side.

Two valid paths:

1. **Show concrete impact end-to-end.** Capture the chain on a test account. Paste the full request/response sequence. Done.
2. **Downgrade the severity claim to match what you actually demonstrated.** "IDOR on /api/users/{uid} reading email + role" is real and reportable; "IDOR chained to potential admin takeover" is not until you demonstrate the takeover.

Pick one. Never split the difference with "could potentially" or "may allow" — those phrases are the triager's signal that the report is theoretical, and theoretical reports get N/A.
- **`report-draft-triage`** — When the draft is assembled and the question is "is this ready". Workflow primitive: it runs the AI-slop pass and the class gotchas over the finished body; this skill owns the templates it checks against.
- **`bounty-hunt-pipeline`** — When P6 Deliver starts. Workflow primitive: P6 loads this skill for the platform-specific template (H1 / Bugcrowd / Intigriti / Immunefi).
