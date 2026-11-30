# Vault fee and HWM accounting

Use this when an ERC4626-style vault or tranche has a performance fee, a high-water mark, a profit share, or a global share supply. The highest-value bug class is charging existing profit to a depositor who entered after that profit was earned.

## Core invariant

A deposit or mint at the current PPS must not pay a fee on PPS growth that happened before the deposit. The entry is PPS-neutral only under this invariant:

```text
convertToAssets(balanceOf(newDepositor)) >= deposit
```

immediately after the next legitimate fee skim. Test it for every `performanceFeeBps` and every `PPS > HWM`, not only for the happy path.

## Failure pattern

A global HWM fee often computes:

```solidity
profit = (currentPPS - vaultHwmPps) * totalSupply / PRECISION;
fee = profit * performanceFeeBps / 10_000;
newPPS = currentPPS - fee * PRECISION / totalSupply;
```

If deposits and mints do not move the HWM or record a flow snapshot, a user who deposits after the gain is included in `totalSupply` when the next skim runs. The skim charges that user for profit they never earned. The approximate loss for deposit `D`, fee `f`, PPS `P`, and HWM `H` is:

```text
loss = D * f * (P - H) / (P * 10_000)
```

The fee recipient and treasury receive the overcharge, and the loss is already reflected in the PPS, so there is no rescue.

## How to test

1. Unit harness with a mock PPS source: deposit Alice at PPS 1.0, raise PPS to 1.1, deposit Bob, call skim; assert Bob's `convertToAssets` falls below his deposit. Repeat through `mint`, and at the maximum fee and a 2x PPS move for the worst case.
2. Live fork: use the real vault, strategy, aggregator, and asset. Move real asset from a live holder with `vm.prank(holder)` rather than `deal` when the token is a proxy or has unusual storage. Deposit a fresh EOA after an unskimmed gain, call the real manager skim, and compare `convertToAssets(balanceOf(victim))` before and after. Assert the asset delta, not just a revert.
3. If no live vault has a material unskimmed gap with a nonzero performance fee, create the gap in a unit harness with a mock aggregator. A fork may stage a valid oracle update by impersonating the active oracle, but label that as staging, never as a permissionless exploit; read the program's PoC clause first.

For a live fork, read the strategy's `lastUpdateTimestamp`, `minUpdateInterval`, `maxStaleness`, HWM, PPS, `totalSupply`, and free asset balance before writing the test. Warp past the interval, keep the new timestamp monotonic, and ensure the strategy's free balance covers the fee. `vm.warp(block.timestamp + step)` inside a loop with external calls can stop advancing time; use an absolute local counter.

## Role and eligibility check

Skim is usually manager-gated even when every victim is an ordinary depositor. Trace the trigger before calling the finding permissionless. Record the manager precondition in the report and park the finding when the operator requires a strictly unprivileged trigger. A manager-only routine call that realizes an accounting error is manager-triggered, not permissionless. If the program excludes trusted-role compromise but the accounting error occurs on an honest manager's normal skim, state that distinction explicitly; do not hide the trigger. If the exclusion names curator allocation, risk, or vault-configuration decisions, a routine fee-accounting skim is not that class: the defect is in the formula, and an honest manager triggers it. Quote the exclusion text and separate the accounting error from the manager's choice.

## Known-issue check

Before reporting, search the audit corpus and the project's known-issue file for:

- rounding or ceiling overcharge of a skim (usually dust, not principal);
- the opposite direction, where a depositor front-runs a PPS increase to capture yield;
- HWM reset on fee-config change;
- pre-skim redemption that avoids the fee.

These are different root causes. A finding is only new when it is a material late-deposit overcharge, not a one-unit rounding difference.

## Fix patterns

- Skim before accepting a deposit or mint while `PPS > HWM`.
- Track the supply at the HWM and charge only shares that were outstanding when the gain accrued.
- Use a per-depositor entry HWM.
- Add the regression invariant above to the project's own test suite.
