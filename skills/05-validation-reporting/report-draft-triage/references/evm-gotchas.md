# EVM and Solidity class gotchas

Reference for `report-draft-triage`. Built for loss-of-funds programs: the test
for every class is a victim, an asset, and a delta. For each class: **minimum
proof** (what the PoC must show), **common N/A** (patterns that get closed as
known, intended or informational), **overclaim traps** (claims that need extra
evidence or a different severity).

Apply only the section matching the claimed class. `finding-validation-gate` still
owns whether the finding is real, in scope, deduped and payable.

---

## Reentrancy

**Minimum proof**
- A victim contract or pool the attacker does not control, reached through a
  callback the attacker can trigger (a token hook, a receiver, a flash-loan
  callback, a cross-contract call).
- The reentered call changes state the outer call already read, and the victim's
  asset delta is asserted after the transaction, in token units.
- For read-only reentrancy: a second protocol that reads the first protocol's
  mid-transaction price or share value and takes an action on it, with the second
  protocol's loss asserted.

**Common N/A**
- The attacker supplies the pool, token or router it reenters. That is
  self-inflicted and usually keeps the input anyway.
- State corruption with unchanged output: a return value or a temp-storage
  accumulator that no victim loses from.
- The entry point already carries a guard, or the callback path is gated to a
  trusted token the protocol never accepts.
- The function is `nonReentrant` on the outer call but the inner path is a
  separate entry point with no shared state.

**Overclaim traps**
- "Drain the protocol" from a PoC on a pool seeded by `deal` or on a fork where
  the attacker funded the liquidity.
- "All users at risk" when only one isolated market is reachable. Name the TVL
  actually reachable.
- A read-only reentrancy rated Critical with no second protocol and no loss.

---

## Access control

**Minimum proof**
- A non-privileged address performs the privileged action on a deployed, in-scope
  instance.
- The role or owner is read before and after, and the resulting state change or
  asset movement is asserted.
- For `tx.origin` auth: a victim contract call that the attacker can route
  through, with the privileged action executed from the victim's context.

**Common N/A**
- The function is permissionless by design.
- The privileged actor is a trusted role and the program excludes admin input or
  admin malice.
- The function only affects the caller's own state.
- The missing check is in an internal function that every external entry point
  reaches through a validating wrapper. Map the boundary parser before claiming
  reach.

**Overclaim traps**
- "Anyone can mint" when the mint cap is zero, the token is not the paid asset,
  or the attacker gains nothing.
- "Admin takeover" without the ownership transfer call in the PoC.
- A role that was revoked before execution is not the same claim as a live
  privileged role. If the authority was removed and a stored authorization still
  executes, say revoked-role, not admin.

---

## Initialization and upgradeability

**Minimum proof**
- An uninitialized proxy or implementation called by the attacker, the owner or
  admin slot changed, and a follow-on privileged action executed in the same run
  (upgrade, drain, parameter change).
- For a storage collision: an observable corrupted field or a reinitialized
  state, not a layout diagram.

**Common N/A**
- The initializer was called in the deployment transaction.
- `_disableInitializers()` in the implementation constructor.
- The proxy admin is a trusted multisig and the program excludes admin risk.
- A callable `initialize()` that reverts because the version is already set.

**Overclaim traps**
- "Protocol takeover" from a callable initializer with no privileged follow-up
  shown.
- Storage collision asserted from source inspection when the deployed layout is
  different from the repo's main branch.

---

## Oracle manipulation

**Minimum proof**
- A manipulated price causes a concrete over-borrow, a mispriced mint or a
  profitable liquidation, with the attacker's asset delta asserted.
- The cost of moving the price is computed against the extractable amount:
  flash-loan fee, pool fee, slippage, gas.
- For a stale feed: the round's `updatedAt` and heartbeat window are quoted, and
  the stale value is shown driving the priced action.

**Common N/A**
- A TWAP whose window is longer than the attacker's capital can sustain.
- A deviation guard or a second oracle bounding the move.
- A Chainlink feed inside its heartbeat.
- Profit negative after fees: report a mechanism note, never loss of funds.
- A stale round on a feed the protocol does not read for that asset.

**Overclaim traps**
- "Can drain the protocol" when the move costs more than the cap. Quote both
  figures and the depth assumption.
- A price manipulation on a market with no borrowers and no TVL, rated High with
  no reachable victim.
- "Oracle failure" when the real defect is a missing sequencer-uptime check on an
  L2, and no loss is demonstrated.

---

## Flash loan and economic extraction

**Minimum proof**
- The full cycle in one transaction or block: borrow, move state, extract, repay.
- Net attacker profit asserted in the paid asset after repayment and fees.
- The victim named: which pool, vault, or user set absorbs the loss.

**Common N/A**
- Profit that depends on the attacker's own capital rather than the borrowed
  amount.
- A protocol fee that exceeds the edge.
- Paper value loss to LPs with no realized withdrawal and no accounting break.
- A sandwich or ordering profit that the program classifies as MEV.

**Overclaim traps**
- Gross token delta without accounting for the borrowed principal, the flash fee
  and the exit slippage.
- "Infinite money" from a loop that is bounded by the pool's actual liquidity.
- Mixing a gross gain with a net-loss offset from a reward token the attacker
  forfeits on exit.

---

## Share accounting, ERC-4626 and rounding

**Minimum proof**
- A concrete victim: the first depositor, a later depositor, or the vault itself.
- The attacker's net position after withdrawing their own deposit, in the paid
  asset.
- The rounding direction named at the exact line, and the repeated-call path if
  the gain is dust per call.

**Common N/A**
- Virtual shares or a decimals offset deployed (OpenZeppelin v5 `_decimalsOffset`,
  dead shares, a minimum first deposit).
- Dust below any aggregatable threshold.
- The loss is a redistribution among LPs with no external victim and no
  protocol loss.

**Overclaim traps**
- "Infinite shares" from a one-wei rounding with no path to aggregate it.
- A PoC that funds the vault with `deal` and calls the payout real. Check the
  live balance and the live claim capacity before claiming loss.
- "First depositor attack" on a vault that already has supply and is not
  re-creatable.

---

## Signatures: replay, malleability, permit

**Minimum proof**
- A signature accepted twice, on another chain, or by another verifying contract,
  with the second acceptance shown and the state change asserted.
- For permit: the front-run consumes the nonce and changes the victim's
  allowance, with the victim's loss or blocked action shown.
- For `ecrecover`: a forged or replayed authorization that passes the contract's
  own checks.

**Common N/A**
- The nonce is consumed and the second use reverts.
- The domain separator includes `chainId` and `verifyingContract`.
- `s` is normalized and `v` constrained, so malleability yields the same signer.
- The signature is off-chain only and no contract consumes it.

**Overclaim traps**
- "Replay across chains" where the token is not deployed on the second chain.
- "Signature forgery" from malleability that recovers the same address. That is
  a non-finding.
- A permit front-run reported as theft when the attacker only paid gas and the
  victim's allowance was unchanged in amount.

---

## Token integration

**Minimum proof**
- A token the protocol actually supports whose behavior breaks the accounting:
  received balance smaller than the recorded amount, a rebase changing
  `totalAssets`, no return value, or a hook that reenters.
- The corrupted accounting and the victim's asset delta asserted.
- The token marked supported in the program's own list, docs or adapter code.

**Common N/A**
- The token is not in the supported list.
- The adapter uses `balanceOf` deltas, which absorbs fee-on-transfer.
- The program excludes non-standard tokens by name.
- Reentrancy through a hook on a token the protocol cannot hold.

**Overclaim traps**
- "All tokens break the vault" from one fee-on-transfer token.
- "Reentrancy" from an ERC777 hook on a path where the recipient is a trusted
  contract.
- Decimals assumed rather than read. A 6-decimal token in an 18-decimal path is
  a real bug only when the delta is asserted.

---

## Liquidation and bad debt

**Minimum proof**
- A position that cannot be liquidated, or is liquidated at a loss to the
  protocol, with the shortfall asserted in the paid asset.
- Or a self-liquidation that extracts the bonus without reducing the protocol's
  risk, with the net delta shown.
- The oracle and the health factor at the exact block.

**Common N/A**
- A designed incentive or a liquidation bonus the docs describe.
- Bad debt from a market move the protocol accepts as a risk.
- A liquidation that is profitable only with an attacker-supplied oracle or a
  manipulated price, which belongs in the oracle section.
- A revert-only griefing of the liquidation path with no loss.

**Overclaim traps**
- "Protocol insolvent" from one undercollateralized position with no realized
  shortfall.
- "Liquidation DoS" when a fallback path or a different liquidator exists.
- Counting paper bad debt as loss of funds when the position can still be
  closed at a profit later.

---

## Cross-chain messages and bridges

**Minimum proof**
- A message accepted on the destination without a matching valid source event,
  with the minted or released amount asserted.
- Or a replay of a consumed message id succeeding, shown against the check that
  should have stopped it.
- The source contract, chain id and message id validation each named.

**Common N/A**
- The relayer or validator set is trusted and the program excludes it.
- The destination verifies source contract, chain id and message id.
- A mock bridge in a unit test with no deployed counterpart.
- The replay needs the trusted relayer to submit a message it would never submit.

**Overclaim traps**
- "Infinite mint" from a local harness that bypasses the real verifier.
- "Bridge drained" without the destination's actual custody balance.
- A message-validation gap on a paused or unconfigured route, rated High with no
  reachable funds.

**Destination-side composition (opaque hookData).**
- Minimum proof: a valid attestation authorizes a small transfer, and the
  destination contract executes caller-supplied calldata that moves its own
  funds. The PoC must run against the live destination bytecode, assert the
  destination custody delta, and assert the recipient in the emitted message.
  If the attestation issuer is mocked, state that the issuance path is
  documented, not executed, and verify the issuer's published request schema
  and backend check list separately.
- Common N/A: the destination contract binds the forwarding selector and every
  argument to attested fields; a mock that stubs the issuer proves only the
  destination sink.
- Overclaim trap: treating a mocked attestation as proof that the issuer signs
  arbitrary hookData. The issuer's schema and validation list are the evidence
  for that step.

---

## Governance and timelocks

**Minimum proof**
- An unprivileged actor passes a proposal or executes a queued action outside the
  intended window, with the state change and the asset effect asserted.
- For flash-loan voting: the borrowed supply, the snapshot block, and the vote
  delta, plus the attacker's cost.

**Common N/A**
- The program excludes governance capture or admin design decisions.
- A quorum or voting period that is a parameter choice.
- A timelock delay respected and a guardian able to cancel.
- A mint that passed governance. That is authorized minting, not unauthorized.

**Overclaim traps**
- "Governance takeover" from a snapshot the attacker cannot reach in time.
- "Unauthorized mint" when the proposal executed on-chain.
- "Anyone can pass a proposal" when the attacker needs a token balance it cannot
  borrow atomically.

---

## DoS and griefing

**Minimum proof**
- A state no actor can recover, or a claim or withdrawal that reverts for a
  victim, with the victim's asset locked and the attacker's cost stated.
- The recovery paths enumerated and each shown blocked, not assumed absent.

**Common N/A**
- A workaround path exists (a different claim function, an emergency exit).
- A bounded loop the attacker cannot grow.
- A temporary revert with a retry path.
- Gas griefing with no loss.
- The program excludes DoS without loss of funds.

**Overclaim traps**
- "Permanent freeze" from a revert that clears on the next block.
- "All withdrawals blocked" from one function while another path stays open.
- A griefing cost paid to a third party rather than a victim, which is value
  destruction, not attacker profit.

---

## Selfdestruct, CREATE2 and forced balance

**Minimum proof**
- Code removal is possible only inside the creating transaction after EIP-6780
  (Dencun). Show the same-transaction create and destroy, then the redeploy or
  the broken invariant.
- For a forced balance: the accounting reads `address(this).balance` and the
  force-fed amount changes a price, a share value or an eligibility check, with
  the effect asserted.

**Common N/A**
- `selfdestruct` after Dencun on an existing contract, which no longer removes
  code.
- Accounting that uses tracked balances or `totalAssets()` rather than the raw
  balance.
- A force-feed with no consumer of the raw balance.

**Overclaim traps**
- "Destroy the contract" from a post-Dencun call that only sends balance.
- "CREATE2 redeploy" with no code removal in the same transaction.
- A force-feed rated High with no price or eligibility effect.

---

## Unchecked return values and ignored calls

**Minimum proof**
- A token the protocol supports whose `transfer` or `transferFrom` returns false, and the caller credits the balance anyway, with the victim's position asserted after the call.
- For a low-level call: the boolean ignored, the call failing in the trace, and the caller writing state as if it succeeded.
- For a swallowed `try/catch`: the caught branch leaving accounting half updated, with the resulting delta.

**Common N/A**
- `SafeERC20` wraps the call and reverts on false.
- The token reverts instead of returning false, so the whole transaction unwinds and nothing is credited.
- The return value is checked with `require`, and the failure path is atomic.
- The call target is a trusted immutable contract that cannot return false.

**Overclaim traps**
- "Any token drains the vault" from one non-standard token the program does not list as supported.
- A failed transfer that reverts the outer transaction, which is safe, reported as a loss.
- An ignored return value on a path where no balance is credited, rated High.

---

## Allowance and approval handling

**Minimum proof**
- A concrete two-transaction sequence where the victim's approval is spent twice, left live after a transfer, or front-run, with the victim's token delta asserted across both transactions.
- For `permit`: the signature, its deadline and nonce, and the state after the attacker consumes it before the intended call.
- The allowance read before and after, in the exact units.

**Common N/A**
- The protocol pulls an exact amount and resets to zero, or uses `increaseAllowance` / `decreaseAllowance`.
- `permit` binds `chainId`, `verifyingContract`, a deadline and a nonce, and the nonce is consumed.
- The approval is to a contract the user chose, and the program excludes user approvals.
- The race needs the victim to approve twice, which is user behavior, not a protocol defect.

**Overclaim traps**
- "Steal all approvals" with no victim signature and no executed transfer.
- A front-run of `approve` reported as theft when the attacker only changed the allowance value.
- An infinite approval the user granted reported as a protocol bug.

---

## Reward and index accounting

**Minimum proof**
- Two accounts and a token delta: a second claim paid twice, a share accruing more than its weight, or a checkpoint that skips an update so a transferred position keeps earning.
- The index, debt or checkpoint quoted before and after each action, at the exact block.
- For insolvency: the emission rate times elapsed time against the balance actually held, with the shortfall asserted when a later claimer is paid.

**Common N/A**
- The index updates on every balance-changing path, and the per-user debt model (Synthetix-style) is used.
- Rounding favors the protocol and the dust is below an aggregatable threshold.
- The reward is minted on demand, so a "shortfall" is a parameter choice rather than a loss.
- Emission is capped or ends at a set time.

**Overclaim traps**
- "Infinite rewards" from a rounding gain that cannot be repeated or is capped by the emission rate.
- A paper insolvency with no claimant left unpaid, when rewards are minted.
- A double claim that needs a second position the program limits to one per address, and the limit is enforced.

---

## Usually not payable (state the exclusion first)

- MEV, sandwiching, front-running of a public transaction with no signed victim
  intent, unless the program explicitly pays MEV.
- Centralization: admin can drain, owner can pause, upgrade authority is a hot
  wallet. Unless a non-trusted actor can trigger the privileged effect.
- A known issue from the program's audit bundle, a disclosed report or the
  changelog. Dedup is by root cause, not by trigger.
- A bug in a dependency or a forked library the program does not maintain, when
  the program excludes dependencies.
- Rounding dust, gas optimization, event or comment inaccuracies, missing
  zero-address checks with no reachable harm, and test or mock code.
- A theoretical overflow at magnitudes the total supply cannot reach.
- A finding that requires the victim to sign an unreasonable payload or send
  funds to an attacker-chosen address. That is user error, not a protocol bug.
