---
name: finding-validation-gate
description: "Use before submitting a bounty finding: validate and score."
version: 1.0.0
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

The same applies to a solver, sequencer, keeper, or oracle updater role: if
the exploit assumes that role is hostile, check the exclusion list first. A
caller-supplied aggregate computed off-chain by that role is the same class:
when the poisoned value is a keeper-supplied denominator, timestamp or
snapshot and no on-chain path fixes it, the finding is keeper-trust QA, not an
unprivileged exploit. Require an unprivileged path that determines the value,
or grade it informational.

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

When a report cites the owner's own review as its grading, search the local
engagement directory for that review before calling the citation unsupported.
An internal owner review may exist only as a working copy and appear in no
public repo; the citation stands when the owner is the author. Say the review
is not public, not that it does not exist, and quote the exact graded lines.
WHY: "absent from the public audit bundle" and "does not exist" are different
claims, and the first does not stop the owner from recognizing their own
grading.

**Search the platform's existing submissions, not only published audits.** Open
the program's findings or submissions list and search titles and descriptions
for the affected function, behavior, and impact. An earlier submission is prior
art even when no audit names it. A report can pass audit dedup and still
duplicate an existing submission. Do this before spending a submission fee.
Why: a triager compares against the program's own submissions first, and a
clean audit-only dedup table does not protect the fee. An acknowledged design
decision kills the finding. New code touching the same surface re-opens it;
check commit age, not listing age. When the program page links completed audit
reports, read each one for the exact mechanism claimed, including the composition
of two individually safe functions. If the link is a GitBook file block and the
PDF URL is not in the rendered page, search the exact report title plus
`filetype:pdf`, download it, run `pdftotext -layout`, and grep for the affected
function. A remediation status of `ACKNOWLEDGED` is prior art even when the
recommendation was not implemented. Treat a handed-over report's assertion that
nobody previously composed the mechanisms as a lead to verify, not as evidence of
novelty; an audit issue that already describes the same composition is terminal
prior art. Treat every status in a listed audit's finding table as a dedup bar:
`Acknowledged`, `Risk Accepted`, `Code Partially Corrected` and `Fixed` all make
the mechanism known, because the general eligibility clause bars previously
documented mechanisms even when the page's known-issues list is shorter. Dedup
is by root cause: a new trigger, a new victim, or a new impact on the same
branch is still the same finding unless the program's severity matrix explicitly
splits impacts. WHY: a variant that differs only in the trigger reads as novel
to the author and as a duplicate to the triager. A fix present only on a dev branch or in a newer deployment is not
proof of novelty when the original issue was acknowledged.

**An owner's own audit is a grading instruction.** When that audit grades two variants of the same root cause differently (for example, a full-exit variant LOW because a safe function is one call away, and a partial-exit variant MEDIUM because no atomic safe path exists), the audit has drawn the severity boundary. File against the variant it grades highest and quote the grading; if the lower variant is already filed, add the higher variant as a follow-up with its own PoC and the audit's grade, not as a second report, because the platform dedups by root cause. WHY: a triager reads the filed lower variant as the whole finding, while the owner's own split is the strongest evidence that the sibling variant is distinct.

Before calling a newer release unaudited, extract each listed PDF with `pdftotext -layout` and compare the audit's pinned commit or PR with the release source diff. The release's `VERSIONS` entry is often added in a later commit than the code it names; when the audited PR is the code that became the release, the surface is covered even though the report predates the version entry. Also compare the report's file list with the files actually changed: an unchanged component with an existing report is not a fresh surface. WHY: treating version timestamps as audit coverage invents novelty and spends the submission fee on a duplicate.

**Mitigation regressions are still dedup candidates.** When the candidate lives in code added to remediate an earlier audit finding, open that finding and its developer response before drafting. A new rounding error or over-correction in the same branch is a variant of the audited root cause, not a new root cause, unless the program's severity matrix explicitly splits the impact class. Quote the original finding and the response in the report, explain the difference (for example, attacker theft versus value destruction by the fix), and grade conservatively: a public audit makes the branch prior art, so the submission fee is not credited when the triager calls it a duplicate. Submit only when the new impact is independently payable under the matrix and the original finding or response did not describe the mechanism.

**A fixed audit finding with an incomplete fix is still a known-issue risk.** Re-run the post-fix source against the exact guard the original finding did not cover. A fix that corrects a returned value can leave the same post-swap charge outside a hard cap; report that residual defect only when it is a distinct guard bypass with a distinct impact, name the exact line the fix missed, and state plainly that the original finding is prior art. Expect a known-issue or variant ruling, disclose the overlap, and do not present the cap bypass as clean novelty. A public web and GitHub search is not a substitute for the private findings list when the program gates submissions.

For repo-hosted
targets, also check the
fix PR's merge state and the comments on any closed fix PR: an unmerged fix
with a maintainer rationale is an intended-behaviour ruling, not an unfixed
bug, and a fix merged only into a non-release branch is not present in the
shipped code. An open PR whose body names the exact behavior as fixed is a dated internal record under a previously-known-issue clause; price that root cause at zero even when a local PoC passes and hunt a different root cause. When a maintenance document says a gap is unpatched, re-read the
current source and run a targeted probe before repeating the claim; docs can
lag the code in both directions. WHY: a doc or a closed PR is a snapshot of an
argument, while the gate has to judge the code that is actually deployed.

Read the product documentation linked from the program page for the affected
feature, not just the bounty page and `SECURITY.md`. Source NatSpec counts as
product documentation: grep the affected action's comments and README for the
same mechanism and any stated mitigation (`recommended`, `avoid`, `must not`,
`cap`) before calling it new. A comment that tells operators to zero a cap or
block buys during a pending action is an accepted-risk statement, even when no
external audit names it. A sentence that names the
behaviour and calls it intended ("this is a feature, not a bug") plus an
explanation of the dilution or drain is an intended-behaviour ruling: quote it
in the report and either rebut that exact claim with the PoC or kill the
finding. Why: a design note in the product docs is still the owner's
classification, and a triager will find it even when the bounty page never
mentions the mechanism.

A documented configuration choice is not a code defect. When the protocol's own
docs say a parameter disables a guard, a PoC showing the consequence of that
value proves a config risk, not a bug. Kill it unless the docs promise the
guard is mandatory and the affected instance is in the covered production set.
Read the live config and listing of every affected instance before treating a
mechanism demo as a payable finding.

**The target's own tests can be the intended-behaviour ruling.** Before calling
a panic, revert, or failed claim a defect, grep the test tree for the exact
error constant, panic string, and entry point. A test that asserts that failure
and then succeeds after the eligibility condition changes encodes the owner's
intent; an open upstream issue or a code asymmetry does not override it. Why: a
test that expects `PENULTIMATE_NOT_EXIST` immediately after stake and passes
after one epoch advance is terminal evidence that the join-epoch failure is by
design, and a report built on it is a guaranteed rejection.

Before calling a non-zero stored field a defect, byte-verify the state flags and
array occupancy that the deployed program itself checks. A cleared active-debt
flag, an empty borrow-slot region, and a stale timestamp are the intended
post-repay state, so the resulting zero-value refresh and the later liquidation
rejection are expected behaviour. Derive the field offsets from the SDK IDL's
account type order: a source struct walk or a sentinel-byte pattern can land in
padding and manufacture a fake defect region. An unattributed aggregate is a
lead, never a victim count.

When public material is near but not the same mechanism, answer the objection in
the report. Name each adjacent item, the file and function it concerns, and the
precondition that differs from this finding. WHY: triagers group adjacent public
research on the same program with a new report, and an unstated distinction is
read as an undisclosed duplicate.

### Scoring a local findings corpus for duplicates

When dedup runs over a local findings directory, load
`references/dedup-corpus-scoring.md` for the scoring-index cleanup rules before
trusting any duplicate score.

**Q6. Can you prove impact beyond "technically possible"?**

Assert on the thing that matters: `assertEq(vault.balanceOf(attacker), X)`,
the stolen token balance, or the corrupted accounting total. A revert that
"should" be exploitable, a primitive confirmed in the middle of a chain, and
a status-code-only difference are all downgrades, not Criticals.

For findings whose loss requires moving a market price, compute the cost of the
cheapest source move and the cap on extractable payout (liquidation bonus,
borrow capacity, redeemable collateral) before calling the impact funds at risk.
If the move costs materially more than the maximum payout, report a mechanism bug
with discretionary or informational exposure, never a loss-of-funds claim. State
both figures and the depth assumption in the report. Why: a valid oracle bypass
can still be unprofitable, and programs pay the extractable loss, not the
existence of a theoretical price path.

**A reentrancy that only corrupts state is not loss of funds.** A reentrant call that changes a return value, a temp-storage accumulator, or an accounting field after the victim already received the requested output is an accounting defect or a DoS. To pass Q6, assert a victim asset delta with a route the victim trusted, not a pool or token the caller supplied. A malicious pool in the caller's own route is self-inflicted and can keep the input anyway; shared temp-storage corruption with unchanged output does not become a payout. WHY: a missing reentrancy guard is a mitigation, not an impact, and a clean reentrancy PoC against an attacker-controlled pool has no victim.

Follow a redirected fee or role exemption to its FINAL destination before calling it attacker profit.
calling it attacker profit. If the exempt caller is a protocol contract and the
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

**A permissionless action over abandoned state is not loss of funds.** When the trigger is "anyone can close, settle, expire, or liquidate" an object the owner stopped maintaining (a stale allocation, an expired listing, an unfunded position), prove first that the object still carries value. The condition that makes it closable is often the same condition that stopped it accruing, so the call can succeed on every candidate while moving zero tokens. Measure the asset with balance deltas on a live fork across every party: protocol, victim, attacker, and any reclaim or sink address; a view that only materialises at settlement reads zero for every open object and is not evidence either way. Then run the two-arm control: repeat the identical call from the victim's own address on a fresh fork. If the deltas and the recipient match the attacker arm, the attacker changed only timing and there is no incremental harm, however clean the permissionless PoC. Also probe the victim's alternative path first (collect, claim, settle, withdraw). When that path returns zero or reverts before the forced action, the value was already forfeited by the same staleness or expiry that made the object closable, so the attacker removed no recovery option. Kill it when the delta is zero, when both arms produce the same result, or when the value flows to a protocol reclaim address rather than the caller. WHY: permissionlessness proves reachability, not a victim with something to lose, and a force-close of an abandoned object is cleanup that the owner already stopped defending.

**Q7. Is this a known-invalid class?**

Check the never-submit list below. If it appears there with no working chain,
kill it.

## 2. The layer-ordering trap (web2)

A validation error does not prove authentication was passed. Many stacks run a
schema filter or WAF before auth middleware, so a malformed body trips the
parser first. Re-send with the simplest well-formed body. If a well-formed
`{}` returns 401 while `{` returned a validation 400, you were talking to a
parser, not to business logic. Error text about input shape or character class
means parser. Error text naming a domain field that persists with a valid body
is a real signal. Edge blocks are not origin responses.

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
versioned file and patch that, then cite its new hashes in the follow-up.

### Platform submission mechanics

Before filling a platform form, read the live rules and the program's exact internal name. On Immunefi the confirmation field is case-sensitive and must equal the dropdown's program name, not the page title: the Yearn program is `Yearn Finance`, not `Yearn Finance Bug Bounty`, and not the Sherlock `Yearn`. If the form rejects the name, re-select the dropdown and copy its text; do not cycle through variants.

On Cantina, the program's findings list is auth-gated. The public bounty page shows only the count; `/bounties/<id>/findings` 404s; `GET /api/v0/repositories/<repoId>/findings` returns 401 `auth_token_missing`; the researcher code page `/code/<repoId>/findings` needs a logged-in session. The repo id sits in the program item's asset group (Superform `07301728-408a-4827-a9fe-4542e535cd37`). Search it before paying the per-report fee; a base-fork reproduction of the same mechanism is not a new root cause or materially greater impact. `GET https://api.cantina.xyz/api/v0/bounties` returns the public bounty JSON, including asset groups, without auth; findings still require the session. When findings are inaccessible, do not call the dedup clean or mark the report ready: record `submission_ready: false`, give the operator the exact title and function search terms, and wait for their search result before the fee. If the real Chrome profile is locked by a running Chrome, use a fresh browser or `hermes browser close-profile` after approval.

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

If any answer is not concrete, downgrade. Critical means impact demonstrated,
not impact inferable.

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

## 8. Retraction discipline

If a claimed finding stops reproducing, never silently drop it. Append a
retraction entry to the trace with the original signal, the disproving
observation, why it looked like a bug, and the date. When a corrected setup later
reverses the retraction, or when a gate kills an item after a draft and its send
instructions were already prepared, rewrite every draft, addendum body, send kit,
appendix, report spec and checksum manifest that carried the old claim in the same
pass; stale kit text is what the operator actually sends, and a stale retraction
in one artifact undermines the whole submission. A self-retraction reads as
self-validation; a triager retraction reads as submitted noise. Concrete
false-positive shapes and the template are in
`references/false-positive-atlas.md`.

**An explicit intended-behaviour ruling is terminal for that finding.** A `duplicate` ruling that names a deployment-topology or design precondition is the same class of terminal verdict: the trigger condition is ruled out for the deployed configuration, so stop and do not re-litigate it with a tighter PoC. The ruling binds that finding only, not the whole target: after a reply, re-read the live program terms and diff the submitted commit to repo HEAD, because a new active contract set or an extended window opens different surfaces. Do not spend the reply re-arguing closed root causes, and do not stop the engagement on the reply alone.
When the
platform says the behaviour is by design, stop: record the verdict with the exact
reason in `bounty-target-verdicts`, pause any status-watch cron for that
submission, and record the negative in the local coverage file. Do NOT argue back
with source comments that appear to contradict the ruling, a tighter PoC, or a
net-profit proof — once the owner has ruled, those artifacts do not change the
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

## Related skills

`defi-bounty-predive` (target economics and class hit-list),
`evm-bounty-source-audit` (finding and PoC workflow),
`bounty-target-verdicts` (record the negative in the register),
`grounded-citations` (scope and known-issue sourcing).
