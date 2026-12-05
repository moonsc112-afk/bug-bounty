# finding-validation-gate reference

Material moved out of SKILL.md. Load on demand.

## 3. Four pre-submission gates

All four must pass.

- **Gate 0, reality (30s):** reproduced with a real command, scope checked
  explicitly, reproducible from a fresh checkout or session, evidence saved.
  For a fork PoC, reproduction includes a pinned block passed to
  `createSelectFork`; a head-only run is time-sensitive and is not a
  fresh-session reproduction. Check the test log's block number against the
  claimed block and confirm the RPC serves historical state there; if it does
  not, use an archive endpoint or rebuild at the head with dynamic parameters.
  Add a negative control: run the same PoC against a throwaway patched copy of
  the contract. If it still passes, the green result was never evidence and the
  PoC is testing the setup, not the bug. Re-run once on a different fork state
  or asset pair so the exploit is not an artifact of the one setup it was
  developed against; a PoC that survives the fix and generalizes is the bar.
  A fuzz or invariant PASS is evidence only after checking handler call counts:
  require non-zero successful calls for every handler and a sanity assertion that
  a handler changed state. Green suites with early-reverting mocks prove nothing.
  Before claiming a code path is dead or unreachable, build the callee's full
  caller set: grep the callee, then every wrapper, then each wrapper's callers.
  A dead top-level helper does not make its callee dead, and a live second
  wrapper (a keeper roll, a cleanup hook) keeps the path reachable.
- **Gate 1, impact (2m):** answer "what can the attacker do that they could
  not before?"; the answer names a victim and an asset, not "non-sensitive
  data seen"; it does not depend on unlikely victim behavior.
- **Gate 2, dedup (5m):** searched known issues, disclosed reports, GitHub
  issues, the platform's existing submissions/findings list (titles and
  descriptions), and the last five reports for this program; not documented
  behavior.
- **Gate 3, report (10m):** title in the formula below; PoC is one command;
  evidence shows the impact rather than a status code; severity matches both
  the matrix and the program's definitions; remediation is 1 to 2 concrete
  sentences; no "could potentially" or "may allow".

Title formula: `[Bug class] in [contract/function] allows [actor] to [impact]`.

**Run the gate in its own process.** The gate is only worth something when the
session asking the questions has not already decided the answer. Run it as a
separate session or process with an empty context that receives only the report
path, the PoC path and these gate questions, never the author's summary or chat
history. A different model is better, but an empty context on the same model
beats a shared thread. Pay for the strong model here: this is the role that
decides whether a submission fee is spent, and it is cheaper than a rejected
submission. Routing and model pricing live in the `ai-model-tooling-vetting`
skill.

**Make the kill pass machine-readable before the human read.** Run
`scripts/challenge_claims.py <claims.json> --scope-file <scope> [--check-urls]
[--check-rpc] --md`. It attacks each claim against its own artifacts and emits
one verdict: `killed`, `needs_evidence`, or `survives`, with the exact failed
check. Hard kills are stale or missing evidence (sha256 mismatch, absent file),
an asset that appears only in a scope exclusion, a loss claim without a runnable
command, a cited EVM transaction that is missing or reverted or whose sender is
not the claimed one, an address with no bytecode where a deployed contract is
claimed, and a challenger kill that carries a reason plus its counter-artifact.
A kill with no artifact is `needs_evidence`, not a kill. Exit 1 means at least
one claim died; exit 3 means nothing is confirmed yet. Treat `survives` as "not
yet killed", never as validated: the 7 questions above still own the verdict.
Re-run after any evidence edit, since a hash mismatch is what a stale artifact
looks like. Recipe and worked example:
`references/adversarial-claim-challenge.md`. WHY: a hunter who wrote the finding
cannot be the one scoring its evidence, and a self-reported "verified" label is
worth nothing without an artifact a second process can check.

### Report deliverables for this operator

The agent drafts and verifies; the operator submits by default. Do not submit,
push, or file on the operator's behalf unless the operator explicitly instructs
you to submit this specific prepared report; then show the final title, severity,
assets and PoC summary, submit through the platform's MCP, and verify with a
read-back (`get_submission` or equivalent). That instruction is per-report, never
standing permission. Keep the submission draft in English and write
a separate Indonesian summary for the operator. Store drafts under
`E:/audit/<program>/findings/` so they sit beside the PoC and evidence.

A material revision of a filed report gets a versioned file beside the original
(`...-v2.md`), headed as the local report of record and stating that it does not
change the filed submission; leave what was filed untouched. Prefer `patch` for
edits to an existing draft. If an overwrite is refused because the file was
read through a paginated view, do not resend the same write: create the
versioned file and patch that, then cite its new hashes in the follow-up. If the
refusal names a sibling subagent, the sibling's draft is newer and may carry
evidence your draft lacks; read it and merge with `patch` instead of overwriting
it with a shorter draft.

### Platform submission mechanics

Before filling a platform form, read the live rules and the program's exact internal name. On Immunefi the confirmation field is case-sensitive and must equal the dropdown's program name, not the page title: the Yearn program is `Yearn Finance`, not `Yearn Finance Bug Bounty`, and not the Sherlock `Yearn`. If the form rejects the name, re-select the dropdown and copy its text; do not cycle through variants.

On Cantina, the program's findings list is auth-gated. The public bounty page shows only the count; `/bounties/<id>/findings` 404s; `GET /api/v0/repositories/<repoId>/findings` returns 401 `auth_token_missing`; the researcher code page `/code/<repoId>/findings` needs a logged-in session. The repo id sits in the program item's asset group (Superform `07301728-408a-4827-a9fe-4542e535cd37`). Search it before paying the per-report fee; a base-fork reproduction of the same mechanism is not a new root cause or materially greater impact. `GET https://api.cantina.xyz/api/v0/bounties` returns the public bounty JSON, including asset groups, without auth; findings still require the session. Parse `assetGroups[].assets`, `assetGroups[].outOfScope`, `assetGroups[].rewards`, `totalFindings`, and `joined`: `joined: restricted` plus the 401 means the private dedup list is unreadable, so record `submission_ready: false` rather than calling the search clean. When findings are inaccessible, do not call the dedup clean or mark the report ready: record `submission_ready: false`, give the operator the exact title and function search terms, and wait for their search result before the fee. If the real Chrome profile is locked by a running Chrome, use a fresh browser or `hermes browser close-profile` after approval.

Since the pay-to-submit rules, a fee is charged per report. Valid reports, duplicates of valid reports, and private known issues earn credits back; invalid, out-of-scope, self-duplicate, and public known issue reports do not. Submit only private/new root causes and never spend a fee on a public audit finding. Testing is local fork only; mainnet and public testnet probing violate the program rules. Reports must be English, asset-specific, and carry impact plus PoC; automated scanner dumps and severity or asset misrepresentation are prohibited. When the in-scope asset is a shared implementation rather than a live clone, select the implementation in the form and name the affected clone as an instance in the report; do not select the clone as the asset.

Generate the draft from the gate answers instead of retyping the finding. Put the
five pre-severity answers in the report itself; a missing or vague answer must lower
the severity by one level rather than being left as prose. A severity that survives
the gate stays unchanged. Use no em-dashes in any report or written summary.

A report is only ready when it names the victim and asset with units, gives one
runnable PoC command, lists the artifact paths and hashes, states the honest limit
of the proof, and names the exact remediation. Copy program IDs and hashes from the
artifact files, never from memory.

### Submission kit shape

Leave four artifacts beside the PoC: `REPORT.md` (technical evidence and gate
answers), `SUBMISSION.md` (title, severity, asset, summary, impact, one-command
PoC, assumptions, dedupe), `HUMAN-VERIFICATION.md` (scope, code, PoC, privileged
assumption, severity, dedupe, platform mechanics), and `manifest.sha256` covering
the report, draft, checklist, result JSON, test source and logs.

For an email submission, use `REPORT.md`, `EMAIL.md`, `README.md`, `EVIDENCE/`
(raw responses, test source, exact output) and a root `SHA256SUMS`. Rewrite
absolute local paths to `EVIDENCE/...` inside the packaged report, and regenerate
the manifest after every edit before handing it off. Re-run
`sha256sum -c` from the directory the paths are relative to after every edit. State
`submission_ready: false` in the result JSON while any gating unknown remains;
the checklist must name that unknown instead of burying it in prose. When the operator asks for a total, separate
reports, finding IDs, and clean-versus-conditional: a combined report with two root
causes is two IDs, and a High/Medium conditional is not a clean payout. Lead with
the clean High candidates, then the conditional ones. When two candidates produce
the same impact through different root causes, submit one primary and keep the
other as a fallback. Do not submit both at once: a triager may group them by
impact and dedup, and the weaker candidate spends a fee. Lead with the candidate
that removes the strongest privileged precondition.

When asked to draft before a live PoC exists, mark every unfilled field with
`[TOFILL]` and keep the draft out of any send kit. State in the Indonesian summary
that it is not submittable. A draft with placeholders is a work artifact, not a
report, and the gate has not passed.

### Gate 0 implementation (Foundry)

Run the negative control as a deterministic, reversible script: copy each target source file to a scratch backup, assert the patch anchor occurs exactly once, replace it with the fix, run `forge test --match-path <suite> --match-test <test>`, require `Suite result: FAILED`, restore every file in a `finally` block, then confirm the source is byte-clean (`git diff --stat` on those files) and re-run the suite green. A failing PoC plus a clean restore is the evidence; neither alone is enough.

For a fork PoC that calls deployed mainnet bytecode, patching the local source is a vacuous negative control: the deployed contract never sees the edit, so the suite stays green and appears to confirm the bug. Gate the fix behind an env flag in the test and use `vm.mockCall` or `vm.etch` on the deployed contract address for the exact function selector, then rerun the same suite with the flag set and require the exploit tests to fail. Remove the flag and require green again. Why: the negative control has to change the code the PoC actually executes, not a source copy that the fork ignores.

When a liquidation PoC asserts the seized collateral, read the liquidator's
token balance, not the protocol's internal collateral mapping. A `liquidate()`
that transfers the collateral directly to `msg.sender` leaves
`collateralBalances[liquidator]` at zero, so a mapping assertion fails after a
successful seizure and reads as a broken exploit. Assert the token balance
delta and the borrower's reduced internal balance, and keep the healthy-rate
control in the same suite so the failure is attributable to the rate, not the
harness.

Before trusting a fork PoC, probe the deployed preconditions with `cast call`, and recover any indexed mapping key from event logs when the key cannot be guessed: compute the event topic, scan `cast logs` in bounded block ranges, and match `keccak256(candidate)` against the indexed topic.

Public RPC enumeration has three hard edges. A log query caps results (about 10k matches on a busy contract), so scan in block windows small enough to return under the cap and read an "exceeds limit" error as "shrink the window", not as no results. Event topics are 32-byte words, so slice the last 40 hex characters before passing an indexed address topic to `cast call` as an `address`; the padded value fails with `invalid string length`. An endpoint that answers head calls may not serve historical state (`missing trie node`), so fork at head when the target object still exists there and reserve archive endpoints for pinned historical blocks. WHY: each edge reports a plausible empty or malformed result, and a scan that silently returned nothing reads as a negative population count. When the RPC has no `debug_traceCall`, reproduce the revert in a Foundry `createSelectFork` test with `try/catch` and log the revert bytes, then bisect external calls until the failing one is named. WHY: a local harness can pass while the deployed instance reverts on an unregistered key or a zero address, and a bare `execution reverted` names no cause.

A getter name you guessed that reverts is not evidence the value is absent. Fetch the verified ABI and match the exact function before recording a limit as zero or a view as missing. Blockscout v2 serves it without a key at `/api/v2/smart-contracts/{address}`; the explorer or Sourcify v2 is the fallback. A market can expose `getWithdrawalLimit(address)` while `withdrawLimit(address)` reverts, and the revert belongs to the guessed selector, not the state. WHY: a false zero reads as a closed finding and can bury a real limit or a real gap.

For a cross-contract encoding claim, fetch the deployed source from Sourcify v2 (`/server/v2/contract/{chainId}/{address}?fields=all`) or the explorer `module=contract&action=getsourcecode` and compare the exact struct fields and hashing lines. A payload struct with an extra field that the destination does not declare is a liveness failure when the destination hashes `keccak256(supplied data)`; it is not arbitrary calldata execution. WHY: a public mirror is a release snapshot, and a struct that exists only in the caller cannot prove what the deployed receiver executes.

Compute every signature and other cheatcode-derived argument before `vm.prank(...)`. A one-shot Foundry prank is consumed by the first cheatcode call made while arguments are evaluated, so `vm.prank(relayer); target.call(fn, sign(...))` can execute from the test contract and revert with `Unauthorized`; bind the signature to a variable first, then prank immediately before the call. Why: argument evaluation order makes an apparently correct impersonation fail on the final call and wastes a debug cycle.

When the trigger state no longer exists on current mainnet, fork at the historical block where it was real, such as the target Lender's deployment block with zero debt, instead of synthesizing storage with `deal` or `vm.store`. Read the on-chain parameters at that block and derive the time step from the deployed constant rather than assuming values from a report. If a long time warp makes an unrelated oracle staleness guard block the path, mock only the feed's `latestRoundData` to keep the real price with a fresh timestamp, disclose that setup in the report, and keep the negative control able to fail on it.

When a handed-over report claims confirmed findings but its PoC files are no longer on disk, do not treat the reported numbers as reproduced. Rebuild the smallest deterministic proof from the exact deployed source: create a standalone Foundry project, copy the vulnerable source byte-for-byte, copy its few library dependencies from an existing local checkout instead of initializing submodules, copy an existing forge-std, pin the compiler in foundry.toml, and assert the primitive in a top-level test. State which part was actually executed and keep every end-impact figure that needs a fork or live state as `[TOFILL]`. A deterministic primitive test proves the mechanism only, not the claimed loss.

Aim the fix at the exact line that produces the PoC's revert, not a neighbouring branch. Read the PoC's `expectRevert` and the hook's branch order first. Why: with several independent `if` branches, editing a sibling leaves the fatal branch intact and the negative control passes vacuously, which reads like confirmation when it proves nothing.

If the trigger lives in a third-party protocol state, mark the negative control N/A explicitly instead of silently skipping it.

**Treat a failing suite you did not author as a calibration question before a defect claim.** When every other test passes and the failures are fixed-overhead bounds, for example a gas allowance compared with measured harness cost, copy the test to a scratch file, relax only that bound, and rerun. If the whole suite then passes, report a test-calibration issue, restore the original file byte-for-byte, and do not promote it to a finding. WHY: harness call overhead belongs to the test setup, not to the contract, and a red suite copied into a report becomes a false positive.

Confirm the PoC appears in the harness test list before trusting a filtered run. A test compiled as an inner item is silently filtered out, so a green `0 passed` run proves nothing. Put a new PoC in its own top-level module declared in the crate root rather than appending it to an existing private module.

Never turn a source-level reading of framework internals into a state-outcome claim. The absence of `with_transaction` in an executive or dispatch function is not proof that a failed call leaves partial state. Build the harness, observe the state after the failed call with a public getter, and run a single-item positive control first to prove the setup succeeds. Retract the candidate when the observed outcome contradicts the source inference; record the original signal and the disproving observation in the trace.

A comment that asserts an invariant (`underflow cannot happen because of the check above`) is intent, not the guard. The named check may bound a different quantity than the comment claims, or an earlier check may revert first, so manipulate exactly the state the comment calls impossible and run the path. A revert or rejection means the guard is real: find the line that fired, kill the finding, and correct every artifact that repeated the comment as fact. An arithmetic primitive such as `saturating_sub` is not a finding on its own either; it only matters if a reachable path reaches it with the values the test set. Why: a comment plus a defensive primitive reads like a silent-clamp bug until the reachable path is executed, and a report built on that reading dies at the first triager test.

## 6. Pre-severity gate before claiming High or Critical

**Read the program's top-level severity definitions first.** Use the saved
program item JSON (on Cantina: `instructions` plus every `outOfScope: true`
asset group), not the page summary. Quote the Critical and High definitions
verbatim. A named Critical impact bullet does not override the top-level scale
qualifier. A single vault or instance, including one created through a
permissionless factory, is a "bounded subset of user funds" and defaults to
High. It becomes Critical only when the top-level definition is met
(direct/irrecoverable loss, protocol-wide or at-scale impact, multiple
instances, material TVL share, or unbounded users) and the program's
final-severity factors support it; a named bullet alone is not enough.
Check the `curator ... vault configuration decisions` exclusion separately:
attacker-creatable proves reachability, not eligibility, when a curator chose
the triggering asset or parameter. Detail: `references/scope-class-and-submission-order.md` §6.

Write one line for each question against the **severity claim**, not the
generic "is this a bug" claim:

1. Is the full chain to attacker-attainable impact validated, or only one
   primitive in the middle?
2. What does the attacker walk away with, in one concrete sentence with units?
3. Have I personally reproduced the full chain end to end at least twice, once
   for discovery and once for the report PoC?
4. Is there an inheritance gate, signature check, audience check, timelock, or
   other validation still gating the chain? If yes, the chain is not Critical.
5. Has the program rejected this severity class before? Read the scope.

If any answer is not concrete, downgrade. Critical means impact demonstrated, not impact inferable.

**Before arguing a severity upgrade, test the strongest variant on the live deployment.** A variant that is code-valid but reverts on the deployed dependency (a deprecated CCTP minter, a disabled registry, a zero cap) is code-path evidence only. Check the live support, registry, or minter at the current block, save the revert as a negative artifact, and report the ceiling instead of re-running the same PoC louder.

**A doc that calls a component untrusted but grants it a bootstrap write does not settle the trust boundary.** Quote both sentences, treat the bootstrap-window variant as conditional, and do not cite the "untrusted" sentence alone as an admission of Critical. Resolve it with a runtime proof on the real deployment or grade the window as a hardening note.

**Class findings are graded on executed members, not on a scan count.** When one defect affects many instances (positions, accounts, markets), a scan that counts them is a lead: attribute every non-conforming member to a named cause first (benign drift, retired instance, unreadable state) and quote totals only for the attributed class. Prove at least two members across the range (the extreme and a marginal one) plus a COMPLEMENT control that differs only in the trigger condition and must reach the bug's assertion from the other side; one execution is an anecdote, and a control that fails earlier than the victim means the two runs are not comparable. Do not enter a control violation in the same run as the claim without running them separately. Same root cause with a new impact is an ADDENDUM to the filed report, not a new submission: lead with the new impact, name the shared root cause, and expect dedup unless the platform splits impacts.

**A precondition the attacker cannot cause caps a pure market-move chain, not a guard bypass.**
When the only defect is that an external price move loses money and no protocol
guard was bypassed, grade Medium: the program can fairly call the result intended
behaviour. When the defect is that a protocol guard whose purpose is to prevent
that loss event fails, the bypass is the bug; grade High by expected risk, state
the external trigger, and do not claim Critical unless the top-level definition is
met. Prefer a variant where the attacker controls the trigger, but do not demote a
guard bypass merely because the loss event is external. Why: a triager's "market
move" rebuttal applies to PnL-only chains, while a cooldown, cap, or liquidation
guard that fails is the protocol's own mitigation.

**Latent but attacker-creatable is not a non-finding, but it is not a Critical either.** When the missing condition is
an instance that an in-scope permissionless factory can create, the attacker
controls the trigger; absence of current TVL lowers likelihood, not reachability.
Grade the code class, disclose the liveness fact, and do not let "no live
instance" downgrade a permanent freeze to a non-finding. The instance is still a
bounded subset: High unless the top-level Critical definition is met, and check
the curator vault-configuration exclusion separately. See Q7.

Keep ELIGIBILITY separate from SEVERITY when the program's rules explicitly say an
attacker-reachable state "need not have occurred previously on mainnet". That clause
stops a reviewer from rejecting a rare-precondition PoC as artificial; it does not
lift the severity ceiling above. Report the state as reproducible under controlled
clock, name the natural precondition as unobserved, then still apply the
attacker-control rule above to the rating.

## 8. Retraction discipline

If a claimed finding stops reproducing, never silently drop it. Append a
retraction entry to the trace with the original signal, the disproving
observation, why it looked like a bug, and the date. When a corrected setup later
reverses the retraction, or when a gate kills an item after a draft and its send
instructions were already prepared, rewrite every draft, addendum body, send kit,
appendix, report spec and checksum manifest that carried the old claim in the same
pass; stale kit text is what the operator actually sends, and a stale retraction
in one artifact undermines the whole submission. A factual correction follows
the same rule as a retraction: rebuild every derived artifact, including a PDF
summary generated from its own spec, and run a claim check on the extracted text
(retired claim absent, new claim present). A corrected Markdown does not correct
a PDF built from an older spec; a manifest proves integrity, not wording. A self-retraction reads as
self-validation; a triager retraction reads as submitted noise. Concrete
false-positive shapes and the template are in
`references/false-positive-atlas.md`.

**An explicit intended-behaviour ruling is terminal for that finding.** A `duplicate` ruling that names a deployment-topology or design precondition is the same class of terminal verdict: the trigger condition is ruled out for the deployed configuration, so stop and do not re-litigate it with a tighter PoC. The ruling binds that finding only, not the whole target: after a reply, re-read the live program terms and diff the submitted commit to repo HEAD, because a new active contract set or an extended window opens different surfaces. Do not spend the reply re-arguing closed root causes, and do not stop the engagement on the reply alone.
When the
platform says the behaviour is by design, stop: record the verdict with the exact
reason in `bounty-target-verdicts`, pause any status-watch cron for that
submission, and record the negative in the local coverage file. Do NOT argue back
with source comments that appear to contradict the ruling, a tighter PoC, or a
net-profit proof: once the owner has ruled, those artifacts do not change the
call. Why: follow-ups after an intended-behaviour decision consume time and signal
noise; the owner's classification is the ground truth for that program.

When a retraction touches an already prepared send kit, move the stale files into a `_retired/` directory beside the live kit instead of deleting them, rewrite the submit guide so it names only surviving findings, update every sha256 manifest entry whose path or content changed, and re-verify with `sha256sum -c` before telling the operator the kit is ready. WHY: the operator submits from the guide, so a retracted draft still sitting in the active bundle becomes a submitted duplicate even when the report body was corrected.

Run `sha256sum -c` from the directory the manifest paths are relative to, not from the folder holding the manifest. Read the first path entry first: entries starting with `findings/...` mean the manifest lives one level above that folder, and running it in place reports every file as missing although the artifacts are intact. When generating the manifest on Windows, write it with LF (`open(..., newline='\n')`) or use `sha256sum` directly; Python `Path.write_text` defaults to CRLF, and `sha256sum -c` treats the `\r` as part of the filename, so every entry fails with "No such file or directory". Recompute an entry after an intentional post-verdict edit to the coverage ledger; that mismatch is expected drift, not a corrupted kit, but refreshing it keeps the manifest trustworthy.

When asked to re-check a closed finding, verify the platform state rather than trusting the local ledger: fetch the submission and `list_status_history`, quote the triager's note verbatim, then list cron jobs to confirm no status watcher for it is still scheduled. Report the terminal verdict and stop; a clean PoC and a net-profit proof do not reopen a behaviour the owner called intended.

## Auditing a handed-over audit report

When the request is to audit an existing report instead of finding a fresh bug,
treat the report as a claim set and keep descriptive accuracy separate from its
submission advice. Load `references/handed-over-report-audit.md` for the full
checklist. Always: verify every count against the authoritative engagement
files, never against the report's own summary; test every recommended finding
against the authoritative known and trust statements by exact id and level,
not against the rebuttal written inside the report; inventory the delivered
bundle for cited PoCs, drafts and logs and label pass counts unverified when
the artifacts are absent; and check payout-mechanics gates the report omits.
Emit claim, verdict, exact evidence, corrected wording. WHY: a report can be
numerically accurate and still recommend submissions its own decisive
statements would dismiss.
