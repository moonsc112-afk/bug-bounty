# Design-invariant and timing patterns

Five bug classes that come from a written promise, a cap, or a role handover rather than from
memory safety or classic access control. Load this when the protocol docs use "always", "never",
"at worst", when a limit is measured against a reported number, or when a privileged actor can be
replaced while its objects are still pending. Each entry gives the signal, the sweep, the test
shape, and the instance that produced the rule.

## 1. Two-interval promise failure

**Signal.** Two independent time constants (cooldown, dispute window, slash interval, execution
grace, challenge period) plus prose or NatSpec claiming one action always fits before the other.
The claim is usually true only for the earliest possible request, not for the whole window.

**Sweep.** List every time constant and the function that reads it. For each documented guarantee,
write the inequality it needs (`request_time + cooldown <= next_slash_at`), then solve for the
request window. Compare that window with what the UI offers and with any single-slot pending state.

**Test shape.** Build three actors: request at `deadline - 1`, at `deadline`, at `deadline + 1`.
Add a fourth that withdraws a part first and requests the rest after part one matures. Warp between
steps, assert the final balance, and assert which actor can still trigger the second event.

**Instance (Autonomo L-01).** `ProviderBond`: cooldown 14 days, `SLASH_INTERVAL` 30 days.
`requestWithdraw` sets `withdrawReadyAt = now + cooldown` and replaces any earlier request, while
`withdraw` reverts `SlashOpen` if a slash was proposed before maturity. A request made after day 16
matures after `nextSlashAt`, so the slash proposed at `nextSlashAt` blocks the exit and runs first.
The dashboard only offers "Withdraw" after the pending part matured, which forces the two-step path
into the losing window. Impact was a second capped slash (20 percent, 50 percent at the cap).
Fix shape: `readyAt = min(readyAt, nextSlashAt)` when the request is inside the interval.

**Reviewer note.** The team corrected the reachability claim: the contract was already deployed with
the proposed settings. Always date the deployment and read `totalBonded`/`nextSlashId` style counters
before rating exposure.

## 2. Shared recipient as a global freeze point

**Signal.** The payout path sends a protocol-owned share (burn, treasury, reserve, fee vault) before
paying the user, and the token can freeze, blacklist, or pause a holder. One blocked protocol address
then stops every user's withdrawal.

**Sweep.** For each token transfer to a protocol address, check what happens when it reverts: does the
user still get paid, is the share parked, or does the whole call revert? Cross-check the token's
freeze/blacklist surface (USDG `isFrozen`, USDC `isBlacklisted`, Solana freeze authority, pause
roles). A shared CREATE2 splitter address makes the blast radius protocol-wide.

**Test shape.** Mock token with a blocklist setter, block the protocol recipient, call the user's
`flush`/`claim`, and assert the user's balance delta. A passing test that pays the user with the
share parked is the fix; a revert is the finding.

**Instance (Autonomo L-02).** `BurnSplitterV2` and `BaseSplitter` send 5 percent to `BuybackBurner`
(USDG) or the reserve Safe (USDC). An issuer freeze on that one address reverts `flush` and holds
every creator's revenue, not just the fee. Severity was Low because it needs issuer action against
the protocol's own address, but the blast radius is the whole creator set.

**Fix shape.** `tryTransfer` the protocol share; on failure park it at the factory and let anyone
forward it later; always pay the user last or independently.

## 3. Privilege rotation without invalidating in-flight objects

**Signal.** `setSlasher`, `setOracle`, `setOperator`, `setRelayer`: a setter swaps an address while
objects created by the previous actor (slashes, orders, attestations, jobs) stay executable. If any
flow pays that actor (refund, bounty, fee), the old key keeps earning or keeps power.

**Sweep.** For every role setter, list the objects that reference the role and their lifecycle
states (pending, executable, expired). Then read the execute path: does it compare against the
current role or only against stored state?

**Test shape.** Propose as old actor, rotate, execute as the new actor or as anyone, and assert the
old object reverts. Then rotate back and check the object is still void. Also test a mass void
function if the contract ships one.

**Instance (Autonomo I-02).** `ProviderBond.setSlasher` only swapped the address. Slashes opened by
the replaced slasher stayed live, so a stolen key could still execute them and collect the refund
share (10 percent at the proposed settings) of every bond. Fix: `slasherEpoch` plus `epochOf[id]`,
void all open slashes in `setSlasher`, revert `StaleSlash` on execution.

## 4. Cap measured against a self-reported number

**Signal.** A limit or worst-case claim is compared with a total that the privileged caller states,
or with `max(reported, on-chain)`, or with a running counter the keeper increments. The cap is then
a policy, not an invariant.

**Sweep.** For every cap, name the value it compares against and who can move that value. If the
mover is a keeper, relayer, or backend, the worst case is whatever that actor reports. Check whether
the number is monotonic, whether it can be inflated without funds, and what the maximum extractable
value is at the cap.

**Test shape.** Set the reported total above the real one, call the capped action, and measure the
attacker's profit and the protocol's loss. Compare that with the documented worst case. Quote both
in the report.

**Instance (Autonomo I-03).** `MirrorBurnPot` caps the burn float against the running total of Base
payments that the keeper states, and the app used `max(DB, on-chain)`. A stolen keeper key could
release the whole float into a Uniswap v4 buyback and sandwich it. Fork table: 1,000 USDG float gave
the keeper +0.016 ETH and cut burned AUT from 2.23M to 1.73M; 5,000 USDG gave +1.52 ETH and cut
9.63M to 2.30M. Informational only because the live float was 2.05 USDG.

**Fix shape.** Rate-limit the total itself (`maxRate` per second plus `maxBurst`), not the claimed
delta, and keep the float small.

## 5. Single pending slot against a multi-step UI

**Signal.** A mapping stores one pending request per user and a new request overwrites it, while the
UI only reveals the next step after the previous one completes. Each new step starts its own clock,
so the multi-step route is always slower than the single-step route the contract was designed for.

**Sweep.** Read the request function for overwrite semantics, then read the UI component that gates
the buttons. Model the fastest possible two-step route and compare it with any deadline enforced
elsewhere (see pattern 1).

**Test shape.** Partial request, warp to maturity, withdraw, request the rest, warp to the external
deadline, and assert the user is not blocked or slashed. Then repeat with a single full request and
diff the two outcomes.

**Instance (Autonomo L-01, second half).** `ProviderBond` kept one request, and `bond-steps.tsx`
only showed "Take your bond out" while nothing was pending and "Withdraw" only after maturity, so a
partial withdrawal on day 10 forced the remainder to day 24 and maturity on day 38, past the day 30
second-slash point.

## Sweep output

Run the five patterns as a matrix: one row per contract and pattern, no blank cells. Statuses:

- `terbukti`: a runnable test or fork run shows the impact; name the test or command.
- `closed`: the mechanism exists but a guard or fix is in place; name the guard or the test that proves it.
- `na`: the mechanism is absent; give the one-clause reason.
- `hipotesis`: the code reads vulnerable but no test exists yet; attach the exact test plan.

Rules that keep the matrix honest:

- A `terbukti` with no runnable path downgrades to `hipotesis`; a `closed` with no named guard is a guess.
- Read deployment state before rating a row (counters, balances, float) and date the reading.
- Sweep in this order: time constants, shared recipients, role setters, caps, pending slots. Grep each
  category, then read the functions it names; do not fill the matrix from memory of the protocol.
- The matrix is the coverage ledger, not the report. Findings go to the report with a test, the matrix
  keeps the dead rows so a later session does not re-derive them.

## Reporting these classes

- Reuse `templates/pairwise-version-fix-regression.t.sol` for the regression shape: the same
  scenario runs against the pre-fix contract and the fixed one, and the pair is only accepted when
  the old build still shows the loss and the new build preserves the balance.
- Before quoting an audit's PoC table, check that the cited file exists in the published repo. Audits often cite a fork test while the repo ships only a no-fork mock with the same scenario; reproduce the invariant it asserts (usually the fixed outcome) and label every number as quoted or reproduced, because the original per-scenario losses may not be rerunnable from the shipped file.
- Quantify in tokens and in percent, with a table of scenarios (early, late, two-step), not just a
  severity label.
- Separate "needs a trusted actor to misbehave" from "anyone can trigger". The first caps severity
  at Low or Informational in most programs.
- Check the live state before rating exposure: deployed address, counters at zero, float size. An
  acknowledged risk on an empty contract is not a live loss.
- Search the project's own audit bundle for the same root cause before calling a finding new. These
  classes are common in post-audit code because they live in prose and UI, not in modifiers.
