---
name: report-draft-triage
description: "Use before submitting: triage a finished report draft."
version: 1.0.0
author: Hermes Agent
license: GPL-3.0-or-later
metadata:
  hermes:
    tags: [bug-bounty, reporting, triage, ai-slop, review]
    related_skills: [finding-validation-gate, report-writing, triage-validation]
---

# Report draft triage

A second, adversarial read of a finished report body before the operator spends a
submission fee or a triager spends a queue slot. It hunts unverified claims, LLM
slop, and proofs that do not replay. It does not decide whether the bug is real.

`finding-validation-gate` is the single validation owner on this host and runs
first. `report-writing` owns per-platform templates and the body itself. This
skill owns the review pass over the assembled draft, which neither of them does.

Ported and adapted from the YesWeHack `claude-kit` plugin (GPL-3.0-or-later,
copyright YesWeHack), with platform framing removed and the CVSS and privilege
guidance corrected against the FIRST specification.

## When to Use

- The draft exists and the operator asks "is this ready?", "triage this",
  "cek draf", "validate my draft", "review before submit".
- After the 7-question gate passed. A clean triage of a finding that fails the
  gate is wasted work, so if the gate has not run, run it first.
- On a draft handed over by someone else, where the author's summary cannot be
  trusted and only the body, the PoC and the scope page should be read.
- Not for deciding scope, dedup, or payout. Those belong to the gate.

## Procedure

1. **Collect the inputs.** The draft body, the program scope page with its reward
table, and the PoC artifact (command plus output, or the request/response pair).
Include any prior progress or handoff PDF the operator attaches, and diff its
numbers and open gaps against the draft; it may already record a correction the
draft missed. If any input is missing, ask for it. Never infer scope from a domain
name or severity from a title.

1b. **Pin the version and the upstream state.** Establish the exact released
commit for the version named in the body (the release tag, not the audit HEAD).
Prove the affected files are identical between the tag and the tested commit
with `git diff <tag>..<tested> -- <affected files> | wc -c`; on a non-zero
result, state the delta or reproduce on the tag. Then check whether a pending
release branch already carries a fix: `gh pr view <release-pr> --json
headRefName,headRefOid`, fetch that head, and `git show` or `git diff` the
affected files. Put the result in the body as a short upstream-status line so
triage cannot dismiss the finding as already fixed.

2. **Scope sanity, not a second gate.** Confirm the asset named in the body is the
one in scope, the class is not excluded, and the severity does not exceed the
program's cap for that class. A mismatch is Critical in the verdict below, and it
is also a gate question: point to it and stop until it is answered. Read the
program rules for a privileged-role or compromised-key exclusion: a finding whose
only actor is the sequencer, admin, or oracle dies there even when the code path
is real.

3. **AI-slop pass.** Load `references/ai-slop.md` and apply it in full. Map each
red flag to Critical, Major or Minor exactly as that file defines.

4. **PoC replay.** Replay the proof from the body alone, as a triager with zero
context would. The interesting step must be present, the preconditions stated,
expected versus actual shown, and cleanup noted for stateful PoCs. A body whose
fenced block is only a log satisfies a code-block check and proves nothing. For
every token amount, query `decimals()` and convert the raw value before accepting
a human or USD figure. `cast call` returns base units and prints a raw bracket
such as `8666550 [8.666e6]`; at 6 decimals that is 8.66655 USDC, not 8.66M. An
An impact inflated by the decimal factor is a Critical factual error, not a minor
typos. Internal 18-decimal balances are the other decimal trap: recompute every
human figure from the raw log (`1.5274e31`, not `15,274.30e30`). A 1000x error
from dividing an int128 by 1e21 instead of 1e18 is the same class of error, and
a triager who compares the prose to the forge output will see it immediately.

Then find the cash-out leg. A vQuote, share, or health delta is a ledger entry,
not a withdrawable amount. Locate the cap that gates realization
(`availableSettle`, liquidity, cooldown, health, claim delay), run the
settle-and-withdraw path, and assert a token balance change. If the path reverts
or pays less than the draft claims, the impact is capped: say so, or drop a
severity tier.

5. **Class gotchas.** If the draft claims a class, load the matching section and
apply it:
   - `references/evm-gotchas.md` for Solidity and EVM/DeFi classes.
   - `references/solana-gotchas.md` for Anchor and Solana runtime classes.
   - `references/web-gotchas.md` for web2 and API classes.

6. **Write the verdict.** Worst first, one line per issue in `issue -> fix` form.
Then stop. Do not rewrite the body unless the operator asks, and when you do,
never add a fact to close a gap.

## Verdict format

```
VERDICT: READY | NEEDS FIXES | NOT SUBMITTABLE

## Critical (blocks submission)
- [issue] -> [fix]

## Major (needs fixing)
- [issue] -> [fix]

## Minor (cleanup)
- [issue] -> [fix]

## What is good
- [things to keep]
```

`NOT SUBMITTABLE` means the draft cannot be defended as written: an invented
fact, a proof that does not replay, or a claim the evidence does not carry. It is
a writing verdict, not a scope ruling, and it does not override the gate.

## Drafting discipline (always on)

These apply while investigating, drafting and reviewing, not only at the end.

- **Never invent facts.** CVE IDs, endpoints, parameters, function signatures,
  library versions, headers, decimals, response bodies, addresses, transaction
  hashes. If there is no direct evidence, say so. Do not fill a gap with a
  plausible value.
- **A local hardening patch breaks your own PoC.** If you patched the working
  copy to verify the fix, the repo spec no longer reproduces the vulnerable
  path. Keep the submission PoC on a clean checkout of the released commit,
  label the recorded evidence as pre-patch, and put the fix details in the
  recommendation, not in the proof. Never ship the patched tree's test as the
  reproduction.
- **Separate wallet-config values from endpoint-served values.** In an EVM
  wallet, a chain ID can be answered from local configuration while balances,
  code and calls come from the RPC. A report that says the endpoint serves all
  of them is factually wrong and easy to dismiss. Check what the approval UI
  actually renders (numeric chain ID, name, URL) before claiming it hides
  them.
- **Verify cleanup claims and dates.** If the draft says the test account,
  local app data, installed build, or PoC files were removed, check the
  filesystem and platform state; a cleanup claim contradicted by leftover
  artifacts is a factual error, not a minor note. When evidence is added after
  the draft date, update the evidence heading date and every "as of" statement.
- **Never write theoretical impact.** "Could lead to", "may allow", "an attacker
  with the right conditions". Write only what the PoC demonstrates, bottom up:
  I executed X, I observed Y, the victim lost Z.
- **Propose, do not impose.** Offer two or three phrasings built from the
  operator's facts so the author keeps ownership. If a fact is missing, ask
  instead of writing around it.
- **PoC bar.** A triager with zero prior context must replay it from scratch.
- **Prove the boundary, not only the extreme.** For a missing lower or upper
  bound, show one unit below the enforced limit and a control at the limit. An
  absurd zero can be dismissed as an outlier; the boundary proves the check is
  absent.
- **Refuse slop at scale.** No multi-paragraph OWASP intros, no generic
  mitigations, no Introduction / Background / Conclusion scaffolding around a
  one-step bug. One sentence of class context is fine when the reviewers are
  non-specialists.
- **Label the bounds.** Live-confirmed versus source-only versus mock-confirmed,
  and any substitution (fork block, mocked clock, `deal`-funded balance) goes in
  the opening, not a footnote. When the mocked piece is a trusted issuer
  (attestation, oracle, relayer), verify its published request schema and
  validation list, and say the issuance path is documented, not executed.
- **A mocked API is not an API vulnerability.** A hostile response fixture
  proves the decoder accepts a field, not that the production API can return
  it. Before calling a hosted-response gap Critical, name the API input or
  endpoint that produces the value, or label the finding as code-path only and
  keep it out of the send kit. A sibling zero-check does not create an
  invariant for another field: read the type comment, README, and changelog for
  a legitimate nonzero use (a native bridge fee or native input amount) before
  claiming `value` must be zero.
- **Strengthen a pending finding without refiling.** When a report is already
  in the queue and new evidence arrives, add it as a supplement in the same
  triage thread: a boundary test, a control, and one user-facing path such as a
  progress event, returned quote, or simulation. A second submission for the
  same root cause is a duplicate.
- **Respect the operator's payout rule.** On a loss-of-funds program, a DoS,
  griefing, centralization or informational finding is a note, not a submission
  candidate. Say which one it is in the verdict.
- **Scale severity to the demonstrated amount.** State the live balance and the
  severity the PoC supports. If the code class argues for a higher tier than the
  current balance, say that explicitly instead of silently keeping a Critical
  label carried over from an earlier, larger figure.
- **A ledger delta is not a withdrawal.** Prove the cash-out leg or label the
  finding accounting-only. An internal variable with no public getter (an
  insurance ledger, a fee reserve, a cumulative counter) is not evidence of a
  balance; use a getter, a proven storage slot, or the token balance the
  contract actually holds.
- **Verify every address and selector in the body on-chain.** Read the EIP-1967
  implementation slot, recompute the selector with `cast sig`, and call the
  getter for any sequencer, implementation, or pool named in the
  affected-deployment table. A stale address costs credibility even when the
  bug is real.
- **Platform neutrality.** Use the target program's form and field names. Do not
  import another platform's structure into the body.

## Submission packaging

When the operator will submit, deliver one folder and one zip: one body per
finding in English with the program's field names, a PoC spec that runs on the
clean released commit, raw evidence recorded before any local fix (command and
output, approval screenshots), and a checklist with the program's gate facts
(reputation, KYC, fee, known-issue check), the upstream version status, and an
honest note on the weakest claim in the set. Give the absolute zip path. Public
submission stays with the operator.

Before calling a private-program body READY, check that it carries a short
**Scope and duplicate checks** section: the asset's `eligible_for_bounty` and
`eligible_for_submission` flags, the public disclosed-report count with the exact
root-cause search terms, and the caveat that private reports are not visible. If
the gate produced that conclusion but the body omits it, add the section and
regenerate any PDF from the markdown. Do not re-run the gate or re-decide dedup;
you are checking that its result landed in the artifact the triager reads.

## Hard rules

- Do not re-run the gate's questions as a second gate. If the draft raises a
  scope, dedup or privileged-precondition question, name it and send it back to
  `finding-validation-gate`.
- Never approve a PoC you cannot replay step by step.
- Never upgrade a claim to make a section read better. An empty section is
  honest; a fabricated one is the rejection.
- No false reassurance. Bluntness now beats a rejected report and a lost fee.
- No em-dashes in the report, the verdict, or any summary. Use a comma, colon or
  full stop.

## After a rejection

A rejection that quotes the product's own type comment, README, or an enumerated
invariant list is an intended-behaviour ruling, not a misread. Re-derive the
claim against that exact text before appealing.

- If the field has a documented legitimate use, or the program's severity tier
  omits it from the listed invariants, the report is dead. Do not pay an
  escalation fee to repeat the same theory.
- Kill it, record the negative in the target's checklist, and move to the one
  path the rejection left open: a live API probe, a different listed invariant,
  or a separate finding.
- A live probe for the remaining path needs its own scope gate, host allowlist,
  request cap, and a self-test that asserts both the finding and the negative
  path. Without a live result, do not refile the same claim.

## Output to the operator

One verdict block, then numbered next-step options. The report body stays in
English. The chat summary for this operator can be Indonesian, and it should name
the verdict and the single fix that matters most.
