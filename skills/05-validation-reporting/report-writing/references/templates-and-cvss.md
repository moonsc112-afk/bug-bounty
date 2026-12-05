# report-writing reference

Submission templates, CVSS tables, packaging notes. Load on demand.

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
| Hardcoded at-rest crypto key (local file read) | 5.5 | Medium (often Low) |
| GraphQL auth bypass | 8.7 | High |
| JWT none algorithm | 9.1 | Critical |

At-rest crypto findings (hardcoded key/IV, weak KDF, fallback encryption) are a
distinct class: score them with AV:L/PR:L and C:H, usually 5.5 Medium, and state
that most programs cap local-file-read issues at Low. The proof is the shipped
constant plus a runtime log showing the fallback is active on a clean official
install; do not claim that user data was decrypted unless you actually decrypted
a real file. Report the cipher mode, key/IV and affected stores, and keep it
separate from any loopback/IPC finding.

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

## Self-hosted form submission packaging

A self-hosted program often uses WordPress Contact Form 7 or a similar CRM form with its own field limits, attachment rules and captcha. Read the rendered form before drafting; the program page's prose can be stale.

- Enumerate every field and read `maxlength`, `accept`, required flags and the slider bounds from the DOM. CF7 commonly caps single-line inputs at 400 characters and textareas at 2000. A paste over the cap is silently truncated, often cutting the impact or the fix.
- Count each field programmatically after drafting, not by eye. Keep the summary, steps and impact under the cap. If the cap is too small for the full proof, move the detail into an attached evidence file and keep the form text to the claim, the path and the pointer.
- The file input's `accept` list is authoritative, not the page text. When TXT, PDF or ZIP is accepted, attach a plain-text or PDF evidence bundle with the pinned commit, the source excerpt, the data flow, the PoC command and output, the impact and the fix. Use a PNG evidence card only when images are the only accepted format, and attach both when the form allows more than one file.
- Deliver the submission as field-by-field copy-paste blocks in form order, with the slider value and the absolute attachment path, and no field labels inside the blocks. The operator submits from their own browser: CF7 carries hidden nonce and captcha fields, the account step is theirs, and an agent submission would need their identity and their consent to the terms.
- After submission, ask for the confirmation text or reference number. A self-hosted form often states it will not reply to duplicates or non-security reports, so silence is not proof of a bad submission.

## Local submission kit for email handoff

When preparing a report kit the operator will email, build a directory with `REPORT.md`, `EMAIL.md`, `README.md`, `EVIDENCE/`, and `SHA256SUMS`. Make every evidence path in the report relative to the kit root, not an absolute local path. Regenerate `SHA256SUMS` after every text edit, verify with `sha256sum -c`, then create the ZIP and check its CRC with `zipfile.testzip()` or `unzip -t`. Keep quoted vendor text verbatim even when it contains an em-dash; apply the no-em-dash rule to your own prose in REPORT, EMAIL, and README. Fill researcher placeholders with `[TOFILL: ...]` rather than inventing a name.

## Numbered multi-finding package

When several findings target one program, one folder plus a zip keeps the handoff unambiguous:

- `00-submission-checklist.md` in the operator's language: gate status (reputation, KYC, per-report fee), asset mapping, submit order, honest risk notes, and the evaluation rule for whether the weaker finding goes out.
- `01-<slug>-submission.md`, `02-<slug>-submission.md`: English, one finding each, title and severity at the top, upstream status included.
- `attachments/`: the PoC spec built for the released tag, screenshots, raw output files.
- `03-submit-<slug>-now.md`: paste-ready title, body pointer, attachment list, numbered account-side steps, and the decision rule after the first triage response.

Name the zip after the program and date. State in chat that account-side submission remains the operator's action.

## GitHub private advisory (open-source maintainers)

When the target is an open-source project with a GitHub security policy rather than a bounty platform, the channel is `https://github.com/<org>/<repo>/security/advisories/new`. Field map, impact discipline, incomplete-fix follow-ups, sanitized attachment bundle and the triager questions to pre-answer: `references/github-private-advisory.md`.

The report can also be submitted by API: `POST /repos/{owner}/{repo}/security-advisories/reports` with `summary`, `description`, `severity`, optional `vulnerabilities` and `cwe_ids`. Check `GET /repos/{owner}/{repo}/private-vulnerability-reporting` for `enabled: true` first. A repository can enforce a daily cap on PVR reports and return 403 "This repository has reached its daily limit of private vulnerability reports" even when the token is valid; that is a repository limit, not an auth failure. Fall back to the security email with no exploit detail, or retry after the UTC day resets. The web form hits the same cap.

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
