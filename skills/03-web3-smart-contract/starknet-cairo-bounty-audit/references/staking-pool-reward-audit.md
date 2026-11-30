# Staking and delegation pool reward audit

Applies to pinned Starknet staking packages with a pool contract, a staking
contract, and an L1 reward supplier. The goal is to prove or kill a
loss-of-funds or permanent-freeze finding, not to enumerate design notes.

## Procedure

1. Pin the scope tag and read the protocol docs for the latency constant `K`.
   In the pinned version, a balance change made in epoch `N` becomes effective
   at `N+K`. Do not infer `K` from a later branch; the pinned docs define it.
2. Read the trace implementation before analyzing checkpoints. `Trace.insert`
   updates the last entry when the key is equal, and appends only for a larger
   key. Two writes in one epoch are one checkpoint, not two duplicate entries.
3. Separate the three timelines: the epoch a change is submitted, the epoch it
   becomes effective, and the epoch whose reward is being claimed. Most false
   positives come from mixing these.
4. Walk every path that changes a member's balance: enter, add, partial exit
   intent, full exit action, switch to another pool, and staker removal. For
   each, confirm both the staking delegated-balance trace and the pool member
   balance trace schedule the same epoch.
5. Read `find_sigma` and `calculate_rewards` against the checkpoint index
   semantics. The checkpoint index points into the cumulative reward-per-unit
   trace at the time the balance changed. Rewards for the current epoch are
   normally paid on the next claim, not on the claim in the same epoch.
6. Check staker removal separately. The staking contract transfers the
   delegated balance to the pool and marks the pool's staker removed. A member
   intent created after removal has no staking intent; the action must return
   without a second transfer and the pool must pay from its own balance.
7. For the L1 side, check the bridge transfer helpers before calling a
   permissionless token enrollment an insolvency: exact before/after balance
   checks reject fee-on-transfer tokens. Check the proxy's own `initialize`
   guard before treating an external-initializer delegatecall as public.
8. Run the pinned test suite, then add a focused test only if the suspected
   path has a victim and a payable impact. A source-level panic with no
   eligible reward is not a finding.

## Pool reward model

- The cumulative trace stores sigma per epoch, where sigma is the running sum
  of `pool_rewards / pool_balance`.
- A member checkpoint stores the effective epoch, the balance, and the index of
  the first reward entry at or after the change.
- Rewards are `balance * (sigma_at_next_checkpoint - sigma_at_previous)` scaled
  by the configured base value.
- A balance change is effective next epoch only when `K=1`. The member does not
  earn the epoch in which they entered, and still earns the epoch in which they
  signalled an exit.

## Pitfalls

- A new staker's own balance trace may contain only one entry, at the next
  epoch. `balance_at_curr_epoch` falls back to `penultimate()` and panics if the
  latest entry is in the future. This blocks attestation in the join epoch, but
  the staker is not yet eligible for that epoch's rewards. Do not call it
  temporary freezing of yield without a path that blocks an already-earned
  claim. Before drafting, grep the test tree for the panic constant: the pinned
  suite can expect the panic immediately after stake and then attest
  successfully after one epoch, which makes the join-epoch failure intended
  behavior; an open upstream issue calling it High is not evidence.
- An unbounded loop over a member's own balance trace is not third-party
  griefing. Only the member or their reward address can grow that trace. A
  later bounded-loop change is hardening unless another actor can grow a
  victim's trace.
- A later commit that changes `K` is protocol evolution, not proof that the
  pinned `K` is exploitable. Check the pinned docs and the deployed
  configuration.
- StarkGate-style token enrollment is permissionless. That alone is not a
  bridge insolvency: the transfer helper must be checked for exact balance
  delta. A helper that requires the exact delta rejects fee-on-transfer tokens.
- `ProxySupport` external initializers run through the proxy. The proxy's own
  `initialize` entry point usually reverts and only the governor-gated upgrade
  path can delegate into the EIC. Slither's controlled-delegatecall result is
  a false positive in that deployment.
- Same-key repeated reward updates update the last trace entry. Do not build a
  duplicate-epoch or duplicate-checkpoint hypothesis until the trace insert
  semantics are read.
- Public audit findings and acknowledged issues in the linked audit are prior
  art. A commission or migration issue already described there is a dedup, not
  a new root cause.
- Report prose for this user: no em dashes. Use commas, colons, or a new
  sentence.
