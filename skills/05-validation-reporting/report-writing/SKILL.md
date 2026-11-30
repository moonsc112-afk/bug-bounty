---
name: report-writing
description: Bug bounty report writing for H1/Bugcrowd/Intigriti/Immunefi — report templates, human tone guidelines, impact-first writing, CVSS 3.1 scoring, title formula, impact statement formula, severity decision guide, downgrade counters, pre-submit checklist. Validation gates and the submittability/always-rejected decision are owned by finding-validation-gate; this skill owns the written report itself (templates, tone, formulas). Use after validating a finding and before submitting. Never use "could potentially" — prove it or don't report.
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

## HACKERONE REPORT TEMPLATE

```markdown
## Summary

[One paragraph: what the bug is, where it is, what an attacker can do. Be specific.
Include: endpoint, method, parameter, data exposed, required access level.]

Example: "The `/api/users/{user_id}/orders` endpoint does not verify that the
authenticated user owns the requested user_id. An attacker can enumerate any
user's order history, including PII (email, address, phone) and purchase history,
by incrementing the user_id parameter. No privileges beyond a standard free
account are required."

## Vulnerability Details

**Vulnerability Type:** IDOR / Broken Object Level Authorization
**CVSS 3.1 Score:** 6.5 (Medium) — AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N
**Affected Endpoint:** GET /api/users/{user_id}/orders

## Steps to Reproduce

**Environment:**
- Attacker account: attacker@test.com, user_id = 123
- Victim account: victim@test.com, user_id = 456
- Target: https://target.com

**Steps:**

1. Log in as attacker@test.com, obtain Bearer token

2. Send the following request:

```
GET /api/users/456/orders HTTP/1.1
Host: target.com
Authorization: Bearer ATTACKER_TOKEN_HERE
```

3. Observe response:

```json
{
  "orders": [
    {"id": 789, "items": [...], "email": "victim@test.com", "address": "123 Main St..."}
  ]
}
```

The response contains victim's full order history and PII despite being requested
by a different user.

## Impact

An authenticated attacker can enumerate all user orders by iterating user_id values.
This exposes: full name, email, shipping address, purchase history, and payment
method (last 4). With ~100K users, this represents a mass PII breach affecting
all registered users. Exploitation requires only a free account and takes minutes
with a simple loop.

## Recommended Fix

Add server-side ownership verification:
```python
if order.user_id != current_user.id:
    raise Forbidden()
```

## Supporting Materials

[Screenshot showing attacker's session returning victim's order data]
[Video walkthrough if available]
```

---

## BUGCROWD REPORT TEMPLATE

```markdown
# [IDOR] User order history accessible without authorization via /api/users/{id}/orders

**VRT Category:** Broken Access Control > IDOR > P2

## Description

[Same impact-first paragraph as HackerOne summary]

## Steps to Reproduce

[Same structured steps — exact HTTP requests, exact responses]

## Proof of Concept

[Screenshot/video showing the actual impact]

## Expected vs Actual Behavior

**Expected:** 403 Forbidden when user_id does not match authenticated user
**Actual:** 200 OK with victim's full order data

## Severity Justification

P2 (High) — Direct read access to other users' PII. Affects all user accounts.
No user interaction required. Exploitable by any authenticated user.
Automated enumeration could exfil all [N] user records in minutes.

## Remediation

Add ownership verification: `if order.user_id != current_user.id: raise 403`
```

---

## INTIGRITI REPORT TEMPLATE

```markdown
# [Bug Class]: [Exact Impact] in [Endpoint/Feature]

## Description

[Impact-first paragraph. Start with what an attacker can do, not with how you found it.
Include: endpoint, method, parameter, data exposed, required privileges.]

## Steps to Reproduce

**Environment:**
- Attacker: email=attacker@test.com (standard account, no special role)
- Victim: email=victim@test.com
- Tested: [date]

**Reproduction steps:**

1. [Login as attacker / visit URL / send request]

2. Send the following HTTP request:

\```http
METHOD /endpoint HTTP/1.1
Host: target.com
Authorization: Bearer ATTACKER_TOKEN
Content-Type: application/json

{"param": "victim_id_here"}
\```

3. Observe response contains victim's private data:

\```json
{"email": "victim@test.com", "address": "123 Main St", ...}
\```

## Impact

[Specific, quantified impact. What data, how many users, what can attacker do.]

CVSS 3.1 Score: X.X ([Severity]) — AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:N/A:N

## Remediation

[1-3 sentence concrete fix. Include code if helpful.]

## Attachments

[Screenshot or Loom video showing the impact — Intigriti triagers prefer video for complex bugs]
```

**Intigriti-specific notes:**
- Title format: `[Bug Class]: [One-line impact]` (no formula required, but keep it specific)
- Severity is set by you: Critical/High/Medium/Low/Exceptional
- CVSS 3.1 is standard (CVSS 4.0 also accepted on newer programs)
- PoC video is valued much more than screenshot alone — record with Loom
- Safe harbor: Intigriti enforces it, be comfortable going slightly aggressive with testing

---

## IMMUNEFI REPORT TEMPLATE

```markdown
# [Bug Class] — [Protocol Name] — [Severity]

## Summary

[One paragraph with: root cause, affected function, economic impact, attack cost.
Include numbers where possible: "attacker can drain $X in Y transactions."]

## Vulnerability Details

**Contract:** `VulnerableContract.sol`
**Function:** `claimRedemption()`
**Bug Class:** Accounting State Desynchronization
**Severity:** Critical

### Root Cause

[Exact code snippet showing the vulnerable code with comments]

## Proof of Concept

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;
// Foundry PoC — run: forge test --match-test test_exploit -vvvv

contract ExploitTest is Test {
    // ... full working exploit
}
```

## Impact

[Quantified: "Attacker can drain X% of TVL = $Y at current rates.
Requires $Z gas. Attack is repeatable."]

## Recommended Fix

[Specific code change with before/after]
```

---

## CANTINA SUBMISSION FORM

Cantina uses one finding per form. The field map, the six-heading Finding Description template, the 512-character Risk rule, attachment rules and duplicate-credit behavior are in `references/cantina-submission-form.md`.

## MANTIS SUBMISSION VIA MCP

Mantis runs the program as MCP tools: `get_bounty` for scope, assets and rewards, `submit_report` for the report, `get_submission` and `list_messages` for the thread. Field caps, assetId mapping, the approval boundary, `add_submission_note` (a private team note the hunter never sees) versus `add_submission_followup`, and the monitor recipe are in `references/mantis-submission.md`. Never submit before showing the exact description, title, severity and asset; the operator owns the account steps and the final go-ahead.

## CVSS 3.1 QUICK SCORING

### Formula
```
CVSS = f(AV, AC, PR, UI, S, C, I, A)
```

### Metric Quick Picks

| Metric | Value | Weight | When |
|---|---|---|---|
| **Attack Vector (AV)** | Network | +0.85 | Via internet |
| | Local | +0.55 | Local access needed |
| **Attack Complexity (AC)** | Low | +0.77 | Repeatable |
| | High | +0.44 | Race/timing needed |
| **Privileges Required (PR)** | None | +0.85 | No login |
| | Low | +0.62 | Regular user account |
| | High | +0.27 | Admin account |
| **User Interaction (UI)** | None | +0.85 | No victim action |
| | Required | +0.62 | Victim must click |
| **Scope (S)** | Changed | higher | Affects browser/OS/other |
| | Unchanged | lower | Stays in app |
| **Confidentiality (C)** | High | +0.56 | All data exposed |
| | Low | +0.22 | Limited data |
| **Integrity (I)** | High | +0.56 | Can modify any data |
| **Availability (A)** | High | +0.56 | Crashes service |

### Typical Scores by Bug Class

| Bug | Typical CVSS | Severity |
|---|---|---|
| IDOR (read PII) | 6.5 | Medium |
| IDOR (write/delete) | 7.5 | High |
| Auth bypass → admin | 9.8 | Critical |
| Stored XSS (any user) | 5.4–8.8 | Med–High |
| SQLi (data exfil) | 8.6 | High |
| SSRF (cloud metadata) | 9.1 | Critical |
| Race condition (double spend) | 7.5 | High |
| GraphQL auth bypass | 8.7 | High |
| JWT none algorithm | 9.1 | Critical |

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

## Self-hosted form submission packaging

A self-hosted program often uses WordPress Contact Form 7 or a similar CRM form with its own field limits, attachment rules and captcha. Read the rendered form before drafting; the program page's prose can be stale.

- Enumerate every field and read `maxlength`, `accept`, required flags and the slider bounds from the DOM. CF7 commonly caps single-line inputs at 400 characters and textareas at 2000. A paste over the cap is silently truncated, often cutting the impact or the fix.
- Count each field programmatically after drafting, not by eye. Keep the summary, steps and impact under the cap. If the cap is too small for the full proof, move the detail into an attached evidence file and keep the form text to the claim, the path and the pointer.
- The file input's `accept` list is authoritative, not the page text. When TXT, PDF or ZIP is accepted, attach a plain-text or PDF evidence bundle with the pinned commit, the source excerpt, the data flow, the PoC command and output, the impact and the fix. Use a PNG evidence card only when images are the only accepted format, and attach both when the form allows more than one file.
- Deliver the submission as field-by-field copy-paste blocks in form order, with the slider value and the absolute attachment path, and no field labels inside the blocks. The operator submits from their own browser: CF7 carries hidden nonce and captcha fields, the account step is theirs, and an agent submission would need their identity and their consent to the terms.
- After submission, ask for the confirmation text or reference number. A self-hosted form often states it will not reply to duplicates or non-security reports, so silence is not proof of a bad submission.

## Local submission kit for email handoff

When preparing a report kit the operator will email, build a directory with `REPORT.md`, `EMAIL.md`, `README.md`, `EVIDENCE/`, and `SHA256SUMS`. Make every evidence path in the report relative to the kit root, not an absolute local path. Regenerate `SHA256SUMS` after every text edit, verify with `sha256sum -c`, then create the ZIP and check its CRC with `zipfile.testzip()` or `unzip -t`. Keep quoted vendor text verbatim even when it contains an em-dash; apply the no-em-dash rule to your own prose in REPORT, EMAIL, and README. Fill researcher placeholders with `[TOFILL: ...]` rather than inventing a name.

## GitHub private advisory (open-source maintainers)

When the target is an open-source project with a GitHub security policy rather than a bounty platform, the channel is `https://github.com/<org>/<repo>/security/advisories/new`. Field map, impact discipline, incomplete-fix follow-ups, sanitized attachment bundle and the triager questions to pre-answer: `references/github-private-advisory.md`.

## Hardening notes are a different artifact from a finding

A defense-in-depth observation, an operational recommendation, or an improvement suggestion is not a vulnerability report. Write it as its own document with these rules:

- Open by saying explicitly that no exploitable issue was found and no reward is requested. Do not borrow a vulnerability title, severity, or impact section; a hardening note wearing a finding template reads as an overclaim.
- State the invariant that is currently true and what would have to change for it to break. A passing regression test with a flipped-input control is the right evidence; an exploit PoC is not.
- Do not attach exploit code, test patches, or repo diffs to the first note. Offer them in one line and send them only on request.
- Programs commonly publish two channels: a security email for private reports and a public community channel for improvements. Repository `SECURITY.md` files may name a third. Do not silently pick one. Draft for the private channel when the security impact is uncertain, add one short question asking which channel they want, and let the operator choose.

For an email handoff, deliver the subject line, the absolute body file path, and numbered send steps (fill the name, copy the body, keep the subject, do not attach artifacts, save the sent copy, wait for the stated acknowledgement SLA). Never send it and never type credentials. This is the same operator-owned submission boundary as the self-hosted form: the agent prepares the draft and the proof, the operator performs the public action.

## Hosted submit forms: the PoC is a fenced block in the body, pasted intact

When the operator says to package a report "like the last one", the deliverable is always the same set: fence check, number reconciliation against the cited artifact, an LF `<name>-submission.md` copy, the copy page, and the title plus severity for the form. Reconcile first; every number fix invalidates the copy and the page.

Sherlock and the hosted platforms render and validate the report body you type into the form. Their own warning says the PoC must be added as a code block inside the report, not as a gist or a file, and a badge reading "No code block yet" stays up until a fenced block is detected. Never attach the report when the form says that. The local `.md` is a clipboard source, not a deliverable.

Never have the operator copy a long report out of rendered chat. The renderer drops fence lines, elides long lines mid-identifier, and masks secret-shaped assignments (`apiKey: '...'` arrives as `apiKey: ***`), so the paste loses the code block and the PoC stops compiling. Clipboard from the file instead, or build a copy page with `scripts/make_copy_widget.py`. Procedure, verification commands and post-paste checks: `references/hosted-form-paste.md`.

## Make every number and proof pointer resolve to its artifact

A fenced block of program logs satisfies the form's code-block check without being a PoC. The proof requirement is a runnable harness, so append the test source and the command that runs it; a logs-only body reads as evidence of a run nobody can repeat.

Recompute each cited figure from the artifact the body names, in code, before packaging:

- A regenerated census or scan overwrites the snapshot the draft was written from. If the slot, row count, or totals no longer reproduce, update the body to the artifact on disk, or freeze the original snapshot beside the submission and cite that path with its sha256. Never ship a body whose numbers exist only in a file that has since changed.
- Try the plausible alternative set before calling a figure wrong: a total that looks high may be the sum over the wider population rather than the flagged subset. Fix the antecedent, not the number.
- Keep the unit the sentence claims. Obligations, borrow rows and slots count differently; a row count written as an obligation count survives review only until someone recounts.
- Recheck prose arithmetic, especially basis points: 5 bps is `9995/10000`, not `9950/10000`. A wrong multiplier beside a right result is enough for a reviewer to distrust the rest.
- A local absolute path (`E:/audit/...`) is not evidence for an external reviewer. Inline the log or the source, or replace the path with the exact command plus the artifact hash.

Reconciliation patterns, the freeze-and-cite recipe and the verification script: `references/artifact-consistency.md`.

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
[ ] Submission handed off as field-by-field text + attachment path; agent did not submit
```

---

## CVSS 4.0 QUICK REFERENCE (newer programs)

CVSS 4.0 replaced CVSS 3.1 in November 2023. Some newer programs require it.

### Key Differences from CVSS 3.1

| Metric | CVSS 3.1 | CVSS 4.0 |
|---|---|---|
| Attack Vector | Network/Adjacent/Local/Physical | Same |
| Attack Complexity | Low/High | Low/High |
| **NEW**: Attack Requirements | (didn't exist) | None/Present (replaces some PR/UI) |
| Privileges Required | None/Low/High | Same |
| User Interaction | None/Required | None/Passive/Active |
| Scope | Unchanged/Changed | REMOVED |
| **NEW**: Sub-Impact metrics | (didn't exist) | Vulnerable/Subsequent system impact |

### CVSS 4.0 Score Examples

| Finding | CVSS 4.0 Score | Vector |
|---|---|---|
| Unauthenticated RCE | 10.0 | CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:H/VA:H/SC:H/SI:H/SA:H |
| IDOR read PII, auth required | 6.9 | CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:N/VC:H/VI:N/VA:N/SC:N/SI:N/SA:N |
| Stored XSS, admin views it | 8.2 | CVSS:4.0/AV:N/AC:L/AT:N/PR:L/UI:P/VC:H/VI:H/VA:N/SC:H/SI:H/SA:N |
| SSRF → cloud metadata | 8.7 | CVSS:4.0/AV:N/AC:L/AT:N/PR:N/UI:N/VC:H/VI:N/VA:N/SC:H/SI:H/SA:N |

### Quick CVSS 4.0 Calculator
```
Use: https://www.first.org/cvss/calculator/4.0
Key fields:
  VC/VI/VA = Vulnerable System Confidentiality/Integrity/Availability
  SC/SI/SA = Subsequent System (downstream impact)
  AT = None (no special condition) | Present (race/specific config needed)
  UI = None | Passive (victim visits URL) | Active (victim takes explicit action)
```

**Practical rule**: If program uses CVSS 4.0 and you don't know the vector, use the calculator and include the full string starting with `CVSS:4.0/AV:...`. Programs cannot dispute a valid vector string.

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

## Closed or out-of-scope findings are portfolio samples

When the program is finished, paused, or the affected file is explicitly out of scope, the report is a portfolio sample. Put the program status and the exclusion in the header, do not imply it was submitted, and do not price a submission fee or promise a payout. Keep the root cause, PoC and fix precise; a technically correct finding on a dead program is not a payable report. If the operator wants it for a portfolio, say which parts transfer (the bug class, the PoC, the fix) and which do not (severity, payout, platform credit).

## Cross-check dossier (independent-review package)

When the operator asks for a report to be examined by another model or auditor, the deliverable is an adversarial review package, not the submission report. Its purpose is to let the reviewer try to break the conclusions, so build it in this order:

1. Executive verdict: status of every finding and what changed since the last version.
2. Source-data table: clickable URLs for the repo at the pinned revision, the program scope page, the prior audits/known-issue lists, and the explorer pages of every cited address. Aggregator pages are not primary sources.
3. Reproduction block: local artifact paths, SHA-256 hashes computed while building the document (never copied from memory), and the exact commands including any non-default binary path.
4. One section per finding: root cause with pinned file:line, asserted impact, on-chain or fork proof, and the honest bound of the proof.
5. Closed observations: candidates that were investigated and rejected, with the disproof, so the reviewer does not redo them.
6. Verification table: baseline tests, negative controls, scope checks, freshness checks.
7. **Unsanitized limitations section**: enumerate process mistakes, weak findings, unverified assumptions, coverage gaps, and confirmation-bias risks in plain language. End with concrete questions for the reviewer, phrased so a yes answer would overturn a conclusion.
8. Conclusion that does not restate the whole document.

Write this dossier in the operator's language with English technical terms preserved, and use no em-dashes anywhere in it. A reviewer cannot challenge a claim whose source, hash, or command is missing; omitting the limitations section turns the exercise into confirmation rather than cross-check.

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
- **`bounty-hunt-pipeline`** — When P6 Deliver starts. Workflow primitive: P6 loads this skill for the platform-specific template (H1 / Bugcrowd / Intigriti / Immunefi).
