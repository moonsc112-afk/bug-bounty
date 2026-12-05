---
name: finding-validation-gate
description: "Use before submitting a bounty finding: validate and score."
version: 1.3.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [bug-bounty, triage, validation, poc, severity, reporting]
    related_skills: [defi-bounty-predive, evm-bounty-source-audit, bounty-target-verdicts, grounded-citations]
---

# Finding validation gate

> **Single gate owner on this host.** This is the operator-adapted gate (loss-of-funds programs, Solidity/Anchor PoCs, and web2 HTTP PoCs). Load this file for every candidate finding. `triage-validation` is now reference-only: open it only for the extended CVSS 3.1 tables, anti-pattern list, and retraction templates. Never run its gate list as a second gate. If any file disagrees about who owns validation, this file wins because it carries the operator's corrections.

## When to Use

Load this the moment a candidate finding appears, before drafting any report,
and again before changing a severity label to High or Critical. Run it on smart
contract findings (Foundry/Anchor PoCs) and on web2 findings (HTTP PoCs).
A failed gate kills **that finding only**, not the engagement: move to the next
test class. Do not use it to re-open a target parked in `bounty-target-verdicts`;
search that register by surface keyword (builder, module, contract, function), not
only by protocol name, and surface an existing verdict to the operator before redoing
the pass. A recorded negative re-derived by hand costs a session and adds no evidence.

Adapted from the `triage-validation` skill in
`elementalsouls/Claude-BugHunter` (CC BY 4.0), rewritten for Solidity/Anchor
work and the operator rule that only loss of funds is paid.

## Ground rule for this operator

Most programs in scope pay only demonstrable loss of funds and require a PoC
plus KYC. Prefer a concrete asset amount and reproduce it when the setup allows.
Do NOT treat "no realized cash shortfall measured yet" as an automatic kill: when
the program scope says an in-scope vulnerability "causes or worsens the impact",
a permissionless bypass of the only guard against a documented loss scenario is
a valid chain. The operator corrected an over-conservative standard: preventive
control bypass matters. Build the chain as acknowledged loss + named guard + PoC
showing the guard fails, keep any missing measurement in honest bounds, and never
inflate severity beyond what that chain proves. A DoS with a working workaround
and no bypassed guard stays Medium, not High.

## 1. The 7-question gate

Ask in order. One wrong answer stops this finding. If the gate kills it but you
still believe it, gather more evidence and re-run; never bypass the gate.

**Q1. Can an attacker exploit this right now, step by step?**

Fill the template before doing anything else:

```
1. Setup:   what the attacker needs (key, account, position, token amount)
2. PoC:     the single command that runs it (forge test --match-test X / anchor test)
3. Result:  exact state change (balance delta, minted amount, corrupted field)
4. Impact:  concrete asset loss, in token units and USD
5. Cost:    capital required, gas/fees, and any precondition
```

If you cannot write step 2 as a real runnable command, kill it. Code reading
alone is not a reproduction. A mocked unit or command test that stubs the API
proves the code path, not the deployed behavior; keep it as code-path evidence
and do not use it to claim the server accepts the action.

**Q2. Is the impact on the program's accepted impact list?**

Open the program's full instructions and every out-of-scope group, not the
summary card. Quote the top-level Critical and High definitions and the named
impact class. A named Critical impact bullet does not override the top-level
definition: a single vault or instance is a "bounded subset of user funds" and
defaults to High. Claim Critical only when the top-level definition is met (its
direct/irrecoverable-loss clause or its protocol-wide/at-scale element) and the
program's final-severity factors support it; the bullet alone is not enough. For this operator, confirm the path to a
payable severity: direct economic loss, not centralization risk, not governance
design, not informational. If it maps to an exclusion, kill it.

**Governance-parameter findings.** A quorum, threshold, or voting-period value
that lets a holder pass a proposal is a Gov configuration choice. When the
program lists Gov as trusted and excludes admin input or call validation and
design decisions, grade this Low at best and normally informational. The
resulting mint is authorized by governance, not unauthorized minting, so do not
claim the Critical minting bullet. Check whether the parameter is updatable by
the guardian or timelock and disclose that in the report. WHY: the attacker
uses the protocol's own governance path, so the triager reads a Critical claim
as a misread of the trust model.

**Borrower-side and penalty findings.** When the only victim is the borrower and the trigger is a designed penalty (forced replenishment, liquidation incentive, deficit accrual), the candidate sits between Low and rejected. Check the program's `User input validation to prevent user mistakes` and `Design decisions` exclusions by name, quote the severity table's Medium clause ("extensive constraints") against the real precondition, and give the operator a probability/value table (likely Low amount, possible Medium, rejection chance) instead of one number. Submit cheap when the report is already written, but do not spend more days on it. Why: a real griefing path with a designed-penalty trigger reads as intended behaviour unless the report rebuts those two exclusions explicitly.

**Q3. Is the root cause in an in-scope asset?**

Before calling a shared-implementation finding live or latent, enumerate the deployed population, not one vault. Pull every clone from the factory's deployment events (Blockscout v2 logs with `next_page_params`), then read every vault queue and every strategy's `apiVersion`, `totalSupply`, and `totalAssets`. A 3.1.0 implementation can be used by strategies in older vaults, and a strategy can live outside any Yearn vault. Record the version/supply table as the artifact. A single instance is a sample, and a live dust-supply clone changes the severity verdict. Recipe: `references/live-instance-enumeration.md`.

When a public struct getter returns an approval, position, or account record, decode the full tuple from the verified source. A Vyper `public(HashMap[uint256, Approval])` getter includes every field in declaration order; if the first field is `bytes32` (ipfs, id, hash) and the ABI omits it, every later field shifts and the decoded team/token/amount are wrong. Cross-check the decoded entity against an independent registry (`is_team(team)`) and the period's revenue before claiming accounting or bonus impact. Why: a shifted tuple can manufacture a real-looking approval for a non-team and turn a Low accounting note into a false Medium.

Check the deployed address or program ID against the scope list, confirm the
version matches the pinned code, and confirm it is production code rather than
a dependency or a third-party service the protocol merely uses. Out of scope
means kill. When a candidate arrives from a subagent or a handed-over report,
re-open the program page and the file-level exclusion list yourself before
accepting it: a valid PoC on a finished program or an excluded file is a
portfolio sample, not a submission. Also check the instance the PoC actually harms, not only where the
faulty code lives: a root cause in an in-scope contract has no payable path while
the demonstrated victim or vehicle is an out-of-scope deployment. Reproduce the
chain on a listed instance before drafting.

**Q4. Does it need an authority an attacker cannot realistically get?**

"Admin can drain" is centralization risk on almost every program. Kill it.
"A non-admin can trigger what only admin should be able to do" is valid.

**Written no-custody exception.** A sequencer/admin-only finding survives Q4 only when the protocol's own docs or terms promise that role cannot move user funds ("non-custodial", "holds no custody", "the user's private key is the only key") and the code path contradicts that promise. Quote both, and frame the trigger as a bug in the off-chain component, not malice. Platform policy may still downgrade privileged actions; disclose that clause. Without a written promise, treat it as centralization risk and kill it.

**Inherited roles on an attach path.** When a new governance layer attaches to
an existing market or proxy, check whether the attach function replaces every
privileged role the old operator held. A manager the new DAO did not choose is
not the DAO's trusted admin; when the program's in-scope rule excludes
permissioned functions "unless a non-trusted actor can trigger them, or their
behavior causes material harm outside the intended trust boundary", the
inherited manager can be that exception. Prove the incumbent can still call the
economic setters, the DAO's displacement path needs a passed proposal, and any
no-deadline `setManager` survives the immutability deadline. WHY: the role is
permissioned, but the new owner never granted it, so the admin trust assumption
does not attach to the new owner.

The same applies to a solver, sequencer, keeper, accountant, or oracle updater role: if
the exploit assumes that role is hostile, check the exclusion list first. A
caller-supplied aggregate computed off-chain by that role is the same class:
when the poisoned value is a keeper-supplied denominator, timestamp or
snapshot and no on-chain path fixes it, the finding is keeper-trust QA, not an
unprivileged exploit. Require an unprivileged path that determines the value,
or grade it informational. A vault accountant that can move the reported unit price inside a programmed tolerance band is the same class even when the per-cycle extraction is large: live programs commonly list untrusted guardian, accountant or solver and unsanctioned collusion of roles as out of scope, so a colluding-depositor PoC that needs the accountant's signature is dead on arrival. Read those clauses on the live program page before building the fork PoC and quote the exact exclusion.

When the program names a specific impact class and also excludes a role, the
 named class controls only if the code path is an enforcement gap, not a role's
 discretionary decision. Quote the class and disclose the role precondition.
Detail: `references/scope-class-and-submission-order.md`.

A relayer, router, or off-chain signer is a privileged gate even when the on-chain function is `onlyRelayer` and the attacker signs a valid message. Impersonating an allowed relayer in a fork proves only that the deployed function is unsafe if that relayer submits the crafted call. Before calling the chain permissionless, read the product API docs for attestation or policy fields and check whether an unauthenticated user can make the relayer submit the exact parameters. If the API returns an attestation signature and the production policy is unverified, mark the candidate `blocked_relayer_policy`, set `submission_ready: false`, and keep it out of the send kit. Why: a clean on-chain PoC plus a hostile-relayer assumption is a trusted-role claim, and the operator pays for permissionless loss of funds.

A pre-approved standing offer, allowance, or previously granted role object is still a privileged precondition. Before calling a chain permissionless, enumerate every entry point that can increase the victim's exposure; if all require an allocator/curator call, a sub-ratifier approval, an allowance, or a pending offer, label it "privileged precondition" and grade accordingly. A third-party seller taking a standing offer does not make the path permissionless when the offer exists only because a privileged actor approved it earlier.

**A missing guard in an internal function is not reachable until you map the boundary parser.** Grep every RPC, CLI, gRPC and front-end caller for a shared normalization/validation function before promoting the gap. When every entry point calls a parser that rejects the unsafe value before the internal function runs, the gap is defense-in-depth, not an exploit; a local PoC against the internal function proves only that the function is unsafe if called directly. State the boundary, the parser check and the unreachable call path, and do not submit the internal-only gap. WHY: the exploit requires a caller that can reach the function with the unsafe value, and a parser at the trust boundary removes that caller.

**A verifier panic is not a submission until the malformed input is reachable.** A `should_panic` unit test that calls `verify_*` with hand-built mismatched proofs, iterators or witnesses proves only that the function lacks an error path when called directly. Trace both sides of the mismatch to their production builder before grading a node-halt or availability claim. If the witness tree and completeness proof, or any equivalent pair, are derived from the same block by the same local extractor, and an outside actor cannot shorten one of them, the trigger is a dishonest DA/sequencer or corrupt local data. Grade that under the operator-dishonesty and centralization exclusions, not as an unprivileged High network shutdown. WHY: a clean unit PoC shows a missing error path, while the program pays a reachable impact and a trusted data producer is a trust assumption.

**Revocation is not a role precondition.** When the candidate is parked because
the attacker was a manager, keeper, or other privileged actor, check whether the
protocol has already revoked that role before the value-moving step. A stored
proposal or authorization created while the role was held, then executed after
removal by any address, is an enforcement gap: the role is gone, the authority
was not. Test the removal path, the execute path, and any global freeze; if
removal or freeze fails to clear or bind the path, request High with the
Critical ceiling and disclose the historical role. Why: a triager reads
"secondary manager" as a trusted curator and closes it, while a PoC showing the
role was revoked and the protocol's own revocation or freeze failed is a
different claim.

**Q5. Is this already known or accepted behavior?**

Search in order: the program's `SECURITY.md` and known-issues file, disclosed
reports for the same contract and bug class, GitHub issues on the target repo,
and the changelog. Search public audit-contest archives (Sherlock, Cantina,
Code4rena) for the same codebase as well; a contest report is prior art even
when the protocol's own audit bundle omits it. Also web-search the exact bug
class with the target name and open public gists/writeups; a published PoC for
the same mechanism is prior art and likely a duplicate even if yours is
independent.

**Public CVE regression.** When a public CVE covers the same class, read its
affected and fixed versions. If the current build still reproduces the root
cause, file it as a regression or variant and name the CVE, not as clean novelty.
If one mitigation would fix both, expect a duplicate ruling; state duplicate
confidence as a percentage and differentiate the execution vector or impact. A
current-version regression is worth submitting only when the old CVE's fix
demonstrably missed this path.

## 2. The layer-ordering trap (web2)

A validation error does not prove authentication was passed. Many stacks run a
schema filter or WAF before auth middleware, so a malformed body trips the
parser first. Re-send with the simplest well-formed body. If a well-formed
`{}` returns 401 while `{` returned a validation 400, you were talking to a
parser, not to business logic. Error text about input shape or character class
means parser. Error text naming a domain field that persists with a valid body
is a real signal. Edge blocks are not origin responses.

## 4. Never submit without a chain

Smart contract side: centralization or admin-malice claims; rounding dust with
no aggregatable gain; revert-only griefing with no loss; gas griefing; a bug
in a dependency that is out of scope; theoretical overflow at impossible
magnitudes; a finding that needs the victim to sign something unreasonable;
"missing check" with no reachable state that reaches it.

For Sherlock Audit Engine, check the engagement's 5.1 payout gate before a batch of Low submissions: an account needs at least 2 Accepted issues and an Issues Ratio of 20 percent or more. A batch of borderline-known Lows that all get Dismissed leaves the ratio at 0/n and freezes rewards. Treat statement verdicts (decisive, leans accepted) as a submission-risk calculation, not only as a dedup check.

Before building a PoC around an external call that can revert, read the caller for
`try/catch` that refunds or otherwise returns the user's asset. If the failure is
converted into a refund, the user keeps their funds and the candidate has no loss
of funds; kill it before spending time on the harness. Why: a caught `assert` Panic
is a revert like any other, so a mismatch that looks like a broken accounting path
can be the designed refund branch.

Web2 side: missing security headers, CSP, HSTS, SPF/DKIM/DMARC; banner or
version disclosure without a working exploit; self-XSS; logout CSRF;
clickjacking on a non-sensitive page; open redirect alone; GraphQL
introspection alone; CORS wildcard without credentialed exfil; SSRF DNS
callback only; host header injection without reset poisoning; rate limiting on
non-critical forms; internal IP in an error message; mixed content; weak
ciphers; missing cookie flags alone; autocomplete on password fields.

**A consensus-client unit test is not an equivocation PoC.** A test that pins an unsafe commit or restart ordering proves the state that triggers the bug, not a network-level safety violation. Separate the cases: a single node restart is a liveness stall and, at most, a double proposal if that node is the round-0 proposer; a second conflicting commit needs 2/3 of the validator set to hit the same fault. State that precondition in the impact sentence, grade the finding conditional, and do not present the unit test as an end-to-end double-sign. An app-side harness that calls the real proposal builder after the restart cleanup can capture two different signed proposals at the same height and round. That proves the application supplies the conflicting value, not that the engine signs and commits it. Use it to close the app-side gap, keep High conditional, and reserve Critical for a network-level double-sign plus a realistic deterministic EL fault.

**A synthetic batch does not prove the scheduler co-batches the actors.** When the finding depends on two independent nodes landing in the same batch (penalty attribution to `nodes[0]`, ordering, first-in-batch), a hand-built batch proves only the handler. Run the real scheduler with both actors, read the resulting batches, and keep a negative control that shows the malformed author self-penalizing. If the scheduler emits one batch per writer, the victim is never charged; grade the finding conditional and do not call it a remote exploit. WHY: a cooperative batch is an assumption the deployed scheduler has not made, and a green stub proves the branch, not the trigger.

## 5. Conditionally valid: build the chain first

| Primitive alone | Chain needed | Valid result |
|---|---|---|
| Open redirect | OAuth redirect_uri abuse, auth code theft | ATO, Critical |
| CORS wildcard | Credentialed request exfiltrating user PII | High |
| SSRF DNS only | Internal service access returning data | Medium |
| Self-XSS | CSRF delivering it to a victim | Medium |
| Subdomain takeover | OAuth redirect_uri registered there | Critical |
| Rounding dust | Repeated calls aggregating to a payable loss | Severity by proven amount |
| Revert griefing | Locks funds permanently or blocks withdrawals | High/Critical by loss |
| Oracle staleness | Stale price drives an actual bad liquidation | High/Critical by loss |
| Guard bypass | Documented loss scenario + the guard named as mitigation + PoC showing the guard does not fire | High by expected risk; state the missing measurement in honest bounds |
| Revoked-role stale authorization | Role removed before execution, permissionless execute, removal or global freeze fails to clear/bind the path | High, Critical ceiling |
| Latent bug behind permissionless factory | Create the instance through the live factory, show permanent freeze or theft | High for a bounded subset; Critical only when the top-level definition (including direct/irrecoverable loss, not only protocol-wide scale) and final-severity factors support it. A named impact bullet alone is not enough. Disclose no live TVL and any curator-config exclusion |

Prove the chain end to end before reporting. Never report A and B as one
finding when they are separate bugs with separate payouts.

## 5a. Composition and derivative sweep (before a negative or duplicate close)

A low, medium, or duplicate finding can be the missing precondition for another. Before closing an engagement, build a node table: every candidate finding, every known issue, every audit-acknowledged issue, each with its root cause, trigger, impact, precondition, and scope status. Then test every pair that could interact.

For each pair ask: does one remove the other's guard, change its precondition, or amplify its impact? If yes, write the composed sequence and run it end to end. Do not infer the composition from source alone.

A composed chain is payable only when at least one root cause is in scope and unacknowledged, and the composed impact is new. If every root cause is known, acknowledged, or duplicate, the chain is known or duplicate; do not resubmit it under a new title.

Classify every derivative explicitly and record it in the negative ledger:
- **Self-inflicted:** the caller controls both sides of the check (for example, supplies both the strategy list and the minimums). Not a finding.
- **Griefing:** state is forced or blocked but no asset is lost. Not a High.
- **Third-party root:** the trigger or price source lives outside the paid code. Not payable under the program's dependency exclusion.
- **User error:** the loss needs a victim to send funds to the wrong address or omit their own guard. Not a finding.

Do not reopen a terminal duplicate because a low or medium now composes with it. Reopen only when a new in-scope root cause independently triggers a payable impact.

## 5b. Reopening a blocked hypothesis

Record every candidate with four fields: the claim plus the exact evidence location (request, response, source line, transaction), the evidence for and against it, the next distinct test with the signal that would settle it, and a status of `open`, `blocked`, `rejected`, or `confirmed`. A `blocked` path reopens only when new evidence changes its mechanism or one of its assumptions. A different payload string, a longer variant, or another encoding of the same request is not new evidence.

Name the mechanism before retrying: what has to be true for the guard to fire, then which of those facts the new observation contradicts. A test that failed because the exploit never reached the sink and a test that failed because the sink no longer exists carry the same status and opposite futures, and only the mechanism separates them.

The same rule applies on-chain. A reverted fork run does not reopen a candidate when the revert came from the harness: missing role, wrong block, unregistered key, or state the fork never seeded. Diff the revert against the intended path first, and reopen only when the deployed code proves a different precondition than the one the register recorded. Mechanic 4 of `exploit-completion` owns the per-attempt version of this test, including the receipt re-read and the deployed code-hash check.

WHY: the common failure is an agent attached to its first plausible idea, re-running it with fresh strings while the underlying assumption is already dead. The register plus the mechanism test turns that loop into a recorded negative the next hunt can trust instead of a path that gets retried every session.

## 7. Kill fast

- Cannot fill Q1 in five minutes: move on.
- More than two preconditions required simultaneously: kill.
- No tangible asset on the impact line: kill.
- Admin-malice assumption: kill immediately.
- A bug whose entry point already grants an equal or worse primitive: kill. WHY: when anyone who can reach the input can already spoof the data or take the account, extra memory growth or a crashed consumer is not a payable delta.
- No live instance of the affected variant **and no permissionless way to create one**, or the only caller is a holder/governor/privileged role **that still holds the role at execution**: kill as a severity-labelled finding and keep it as an engineering/ops note. Why: programs commonly exclude non-production code and privileged access, so even a clean PoC has no payable path.
- **Exception, permissionless factory:** when an in-scope factory lets any address create the affected object, the missing live instance is a liveness fact, not a scope bar. Build a PoC through the live factory, enumerate existing instances to state the absence of current TVL, and rate the impact by the program's class. The instance is reachable, not automatically Critical: a single vault is a bounded subset under the High definition unless the top-level Critical definition is met on its facts, and a curator-chosen asset can still trigger the curator-config exclusion. Why: "no live vault" parked a 0-decimal permanent-freeze finding that a permissionless `createVault` made reachable; the correct outcome was High, not Critical.
- Documented behavior: kill immediately.
- Thirty minutes on Q6 with no reproducible PoC: kill.

## 7a. Parked findings become watchdogs

When the mechanism is proven but a live configuration flag closes the impact path, park the finding with a deterministic watchdog instead of dropping it. Watch the exact gate the exploit depends on, not the symptom: the market or reserve field that would enable the disabled path, plus the population that would make it profitable (positions inside the liquidation buffer, maturities inside the expiry window).

- Ship it as a no-agent cron with a state file: the first run seeds the baseline and prints one summary line, later runs alert only on a transition (0 -> enabled, a new item entering the window) and stay silent otherwise. A per-tick "still enabled" line trains the operator to ignore the alert, which is worse than no watcher.
- The baseline scan is also a pre-submit verification pass: diff its output against the report's claims. A global negative such as "every market has `open_window = 0`" is exactly the claim a live census refutes, and the correction belongs in the report before it is filed.
- Decode the configuration from the project's own census script and RPC file instead of guessing offsets, so the watcher reads the same fields the report cites.
- Reopen the finding when the gate opens: the report and PoC are already written, so the remaining work is a fresh census and one run.


**Q6. Can you prove impact beyond "technically possible"?**

Assert on the thing that matters: `assertEq(vault.balanceOf(attacker), X)`,
the stolen token balance, or the corrupted accounting total. A revert that
"should" be exploitable, a primitive confirmed in the middle of a chain, and
a status-code-only difference are all downgrades, not Criticals.

**Convert raw token units before writing the USD impact.** A 6-decimal stablecoin's 8,666,550 raw units is 8.66655 USDC, not 8.66 million. Read `decimals()` or the token's known precision, state the raw and decimal amounts together, and re-run the balance delta with the conversion. WHY: a raw-unit figure in the impact sentence overstates the payout by orders of magnitude, and the triager will catch it before reading the code.

For findings whose loss requires moving a market price, compute the cost of the
cheapest source move and the cap on extractable payout (liquidation bonus,
borrow capacity, redeemable collateral) before calling the impact funds at risk.
If the move costs materially more than the maximum payout, report a mechanism bug
with discretionary or informational exposure, never a loss-of-funds claim. State
both figures and the depth assumption in the report. Why: a valid oracle bypass
can still be unprofitable, and programs pay the extractable loss, not the
existence of a theoretical price path.

**A reentrancy that only corrupts state is not loss of funds.** A reentrant call that changes a return value, a temp-storage accumulator, or an accounting field after the victim already received the requested output is an accounting defect or a DoS. To pass Q6, assert a victim asset delta with a route the victim trusted, not a pool or token the caller supplied. A malicious pool in the caller's own route is self-inflicted and can keep the input anyway; shared temp-storage corruption with unchanged output does not become a payout. WHY: a missing reentrancy guard is a mitigation, not an impact, and a clean reentrancy PoC against an attacker-controlled pool has no victim.

Follow a redirected fee or role exemption to its FINAL destination before calling it attacker profit. If the exempt caller is a protocol contract and the
minted or transferred value ends up only in protocol-owned receivers (fee vault,
yield reserve, buyback), the bypass merely changes which protocol account is
paid; kill the finding. Why: a permissionless forwarder can make the exemption
fire without handing the caller any asset, so the technically real fee skip has
no victim.

**Count production usage before calling a caller-supplied parameter live.** When
the impact depends on a value the attacker chooses (a fee field, a limit, a
flag, a duration), scan the protocol's own emitted events over a recent block
window and count how many real transactions carry that value in the exploitable
range. If none do, the path is latent: say so in the impact sentence and grade
at the code-correctness class at most, however clean the PoC. Then follow the
value: when the attacker-chosen amount is paid to a third party (a sequencer,
relayer, or fee sink) rather than to the attacker, the result is value
destruction with no attacker profit, and programs pay loss of funds, not
griefing. Why: a green fork PoC proves the encoding, not that the deployed
system ever takes that branch, and "the attacker burns the pool's money to a
third party" reads to a triager as a non-payable grievance. Sample recipe:
bounded `eth_getLogs` windows with the event topic from `cast keccak`, decode
dynamic event data by offset, filter on the field that identifies the target
sub-system (an account index, chain id, or builder address), and report the
count plus the value distribution. Keep the sample size in the report; a
46-of-46 population is evidence, a single crafted request is not.

**The external service's own validation rule can kill the field.** When the payload field is consumed by a counterparty you do not control (a sequencer, relayer, bridge, or fee API), read that service's documented error table and query its live quote or policy endpoint for the exact account and destination the contract uses before calling the value attacker-chosen. A sequencer that rejects `fee != quote` makes an attacker-set fee unreachable, however clean the fork PoC, and the quote can be account-dependent, so a random account is not a sample. Recipe: `references/external-premise-verification.md`.

**A refill or re-arm claim needs both clamps.** When the candidate says a per-order cap, budget, or quota can be refilled, read the restore path and find the clamp against what was originally consumed. A restore bounded by both the outstanding amount and the originally budgeted amount only returns the counter to its prior value, so it cannot inflate capacity; the finding is the reset, not a free budget. Require real tokens to be pulled in and show the cap exceeding its original value. WHY: a `credit()` path that pulls real balance and restores `min(received, outstanding)` and `min(restored, budgeted)` is economically neutral, and a re-arm claim built on it reads to a triager as a non-loss.

**Re-verifying a draft you did not write.** Before sending an existing submission draft, re-run its PoC at the head, hash `eth_getCode` for every contract the PoC touches at the draft's pinned block versus the head to prove no upgrade, then run the external-premise check above. A green head run alone re-validates encoding, not impact. If any link fails, close the lane, correct the earlier verdict in every artifact, and record the exact rule that kills it plus the reopen condition in `bounty-target-verdicts`.

**Eligibility precedes freezing.** When the only affected user is acting in an
epoch where their balance has not yet taken effect, a panic or failed attest or
claim is not temporary freezing of unclaimed yield. Compute the first eligible
epoch and require a path that blocks a claim for an epoch already earned. WHY:
self-inflicted join-epoch failures look like High freeze but have no victim.

**A gross token delta is not profit.** In share-price, yield-index, or
reward-distribution findings, instrument every stream the attacker's capital
generates and forfeits on exit, not just the token redeemed. A deposit that
captures prior yield also accrues the vault's secondary reward token (DBR,
emissions, points) while it is present; when the attacker redeems before that
accrual is distributed, the accrual stays with the remaining holders. Measure
the accrual before and after the attack, value it at the protocol's own
realized rate (revenue per reward token, not only the marginal auction price),
and compare it with the gross gain. State the break-even price. If the offset
equals or exceeds the gain, the PoC proves a transfer, not a net loss: report
it as informational or kill it. Why: a gross DOLA or ETH delta that ignores the
reward token left behind reads as theft when the attacker's net position is a
wash or a loss. The full measurement recipe, including the effective
reward-budget cap and the three valuation bases, is in
`references/yield-dilution-economics.md`.

**A PoC that calls `deal` to fund the payout asset is a solvent harness, not realized impact.** When the test gives the attacker or the payout pool the token it later receives, read the live balance of that pool and the live claim/allowance capacity before calling the loss real. If the live balance is zero or below the claimed payout, mark the finding latent and keep the harness payout out of the impact sentence. Why: the harness can be made infinitely solvent, so a green `deal`-funded claim proves the accounting path, not that the deployed system can pay it.

**A getter overstatement is not a loss.** When the PoC asserts a public view's amount, also assert the actual transfer or balance delta. A final-tranche or scheduled-amount getter that reports the live balance can overstate its share without moving the money; trace the transfer before grading Medium. WHY: a view defect reads as a payout-sized loss until the actual transfer shows the scheduled amount.

**A pass-through router's own balance is not the protocol TVL.** When the vulnerable contract only routes tokens to a custody contract, enumerate the balance the vulnerable call can actually move. A reserve that holds 8.67 USDC while GatewayWallet holds the depositor balances is a Medium by reachable balance, not a Critical by headline TVL. Test the custody withdrawal path and the live minter before inflating severity.

**A permanent-freeze claim needs a recovery-path matrix.** Before accepting that a latch, pending flag, or in-flight nonce freezes funds forever, enumerate every role and function that can retry, re-arm, or clear it, and run each recovery to completion. A `pendingWithdrawalAmount` left set after a NACK with the channel idle is a temporary liveness state when a privileged `triggerClaim` can open a new nonce and settle on the next attempt. A public PoC that stops at the NACK proves the stuck state, not permanence. If any retry clears the latch, grade operational liveness, not permanent freeze. WHY: a clean harness that ends on the error state reads as Critical, while a successful retry kills the impact and the report.

**A permissionless action over abandoned state is not loss of funds.** When the trigger is "anyone can close, settle, expire, or liquidate" an object the owner stopped maintaining (a stale allocation, an expired listing, an unfunded position), prove first that the object still carries value. The condition that makes it closable is often the same condition that stopped it accruing, so the call can succeed on every candidate while moving zero tokens. Measure the asset with balance deltas on a live fork across every party: protocol, victim, attacker, and any reclaim or sink address; a view that only materialises at settlement reads zero for every open object and is not evidence either way. Then run the two-arm control: repeat the identical call from the victim's own address on a fresh fork. If the deltas and the recipient match the attacker arm, the attacker changed only timing and there is no incremental harm, however clean the permissionless PoC. Also probe the victim's alternative path first (collect, claim, settle, withdraw). When that path returns zero or reverts before the forced action, the value was already forfeited by the same staleness or expiry that made the object closable, so the attacker removed no recovery option. Kill it when the delta is zero, when both arms produce the same result, or when the value flows to a protocol reclaim address rather than the caller. WHY: permissionlessness proves reachability, not a victim with something to lose, and a force-close of an abandoned object is cleanup that the owner already stopped defending.

**Q7. Is this a known-invalid class?**

Check the never-submit list below. If it appears there with no working chain,
kill it.


## Reference index

| Topic | File |
|---|---|
| HackerOne scope pass and duplicate scoring | [references/duplicate-and-scope-checks.md](references/duplicate-and-scope-checks.md) |
| Evidence anchors (calibration examples) | [references/evidence-anchors.md](references/evidence-anchors.md) |
| Four pre-submission gates, pre-severity gate, retraction, handed-over report audit | [references/pre-submission-gates.md](references/pre-submission-gates.md) |

## Related skills

`defi-bounty-predive` (target economics and class hit-list),
`evm-bounty-source-audit` (finding and PoC workflow),
`bounty-target-verdicts` (record the negative in the register),
`grounded-citations` (scope and known-issue sourcing),
`report-draft-triage` (review pass on the assembled draft; the drafting
discipline rules live there and apply before the gate, not only after it).
