# AI-slop patterns in bug bounty reports

Reference for `report-draft-triage`. Read the draft and flag everything that
looks like unverified model output. Be strict: these patterns are why a report
comes back closed as informational or as a non-finding.

## Critical red flags (any one means DO NOT SUBMIT)

### 1. Hallucinated facts

- A CVE ID that does not exist or does not describe this bug. Verify every CVE
  against the vendor advisory. A wrong CVE is the fastest way to lose the
  triager's trust.
- Endpoints, parameters or function signatures that do not exist on the target.
  Every path and selector must resolve against the pinned source or a live call.
- Library or version claims with no fingerprint. "The target uses lodash
  4.17.20" needs the evidence that produced it.
- Headers, cookies, decimals, chain ids or addresses that do not appear in the
  artifact. Copy them from the response or the deployment, never from memory.
- A token amount quoted in human units without dividing by the token's
  `decimals()`. A `cast call` balance is raw base units: 8,666,550 raw at 6
  decimals is 8.66655 USDC, not 8.66M. An impact inflated by 10 to the power of
  the decimals is a Critical factual error, not a rounding nit.
- Transaction hashes, block numbers or commit hashes that do not resolve, or
  resolve to something other than the claim.
- Quotes from a program's scope or docs that were paraphrased rather than
  copied. A severity table from another program is not this program's table.

### 2. Theoretical-only impact

- "An attacker could potentially gain access to" without the access shown.
- "This may lead to remote code execution" without the execution.
- "With the right conditions" with no statement of which conditions and whether
  they are present.
- An impact escalation the PoC does not reach: claims session hijack but shows a
  cookie read; claims drain but shows a failed transfer.

### 3. A PoC that is not a PoC

- Pseudocode, or `curl https://target/vuln?payload=<XSS>` with no real payload.
- "Send this request and you will get" with no actual response.
- Steps that skip the interesting part with "..." or "as shown above".
- Screenshots described in text but never attached.
- A fenced block containing only logs, with no source and no command that
  reproduces the run.

## Strong red flags (any one means NEEDS FIXES)

### 4. Structural tics

- H2 and H3 sections for a one-step bug: Introduction, Background, Vulnerability
  Details, Technical Details, Impact, Recommendations, Conclusion.
- "In conclusion", "It is important to note", "This vulnerability highlights".
- Three-item bullet lists that paraphrase each other.
- A closing paragraph that summarizes the report already delivered.
- Bold on generic terms for emphasis.

### 5. Boilerplate

- Multi-paragraph definitions of the class copied from OWASP, PortSwigger or MDN.
- "Cross-Site Scripting is a type of injection attack where" as a standalone
  paragraph.
- Generic mitigation: "validate all user input", "use parameterized queries".
  Either name the fix at the exact code path, or omit the section.

### 6. Confidence without evidence

- Critical or High severity with no demonstrated impact.
- A CVSS vector that contradicts the stated preconditions or the proven impact.
  Score CVSS 3.1 Base metrics only. Environmental and Temporal belong to the
  program; setting them yourself reads as inflation.
- The max vector defaulted onto a bug it does not fit.
  `AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H` scores **10.0**, not 9.8. The 9.8 figure
  belongs to the same vector with `S:U`. Verified against the FIRST 3.1
  calculator; do not repeat the 9.8 pairing.
- Privileges Required inverted. `PR:N` means the attacker is unauthorized before
  the attack. Open self-registration does not remove the need to register, so an
  attack that starts from a freshly registered account is `PR:L`, not `PR:N`.
  Use `PR:N` only when no account is needed at all. Source: FIRST CVSS v3.1
  specification, section 2.1.3.
- `UI:N` claimed when a victim must click, paste or load something.
- `S:C` claimed with no trust boundary crossed.
- `AC:L` claimed when the resource id is a non-guessable UUID, or when the
  exploit needs a race window or a specific ordering.
- "Easily exploitable" or "trivially exploitable" with no working exploit.

### 7. Suspicious neutral tone

- The whole body reads like a textbook instead of lab notes.
- No mention of what failed, what had to be bypassed, what was retried.
- A polished narrative where nothing went wrong. Real exploitation rarely looks
  that clean.

## Minor red flags (MINOR)

- Unicode arrows, em-dashes inside code blocks, smart quotes in payloads. They
  break copy-paste reproduction.
- "The AI assistant" or "as an AI language model" left in the text.
- Literal `**bold**` in a field that renders plain text.
- Basis points written as percentages, or percentages written as basis points.
  Token decimal mistakes belong in Critical, not here.

## Output

For each flag:

```
[CRITICAL|STRONG|MINOR] <category>: <quote or paraphrase>
-> Fix: <concrete instruction>
```

If there are no flags, say so explicitly. Do not pad with caveats.

---

Adapted from the YesWeHack `claude-kit` `triage` reference (GPL-3.0-or-later,
copyright YesWeHack), with the CVSS 3.1 scope pairing and the PR:N/PR:L
guidance corrected against the FIRST specification, and on-chain artifact
classes (decimals, chain ids, tx hashes) added.
