# Opyn Gamma fork: physical settlement accounting

Use when auditing a Gamma derivative (Opyn Gamma, Rysk V12, or a fork) whose physical settlement is split across ControllerLogic, MarginPool and MarginCalculator. The code is small but the accounting is stateful, and the audit targets are usually the seams between the three contracts, not the option math.

## Canonical balance model

`MarginPool.redemptionBalances[otoken]` holds three numbers: `collateralBalance` (collateral decimals), `receivingAssetBalance` (strike for calls, underlying for puts) and `otokenQuantity` (1e8).

Mint and burn do not apply a per-operation delta. They compute the canonical total before and after and add the difference:

- calls: `collateral = quantity * 10**collateralDecimals / 1e8` (one collateral unit per oToken)
- puts: `collateral = quantity * strikePrice * 10**collateralDecimals / 1e16` (strike per oToken)

This is deliberate anti-drift code. Reproduce it as the reference model before reading any distribution branch: split mints, combined mints and partial burns must all land on the same canonical total for the same quantity.

Key asymmetry to verify per fork: `handleRedeem` calls `updateRedemptionBalance` with `_otokenAmount = 0`, so redeeming does not lower `otokenQuantity`. `handleSettle` decrements it. If a fork changes either side, every pro-rata denominator below changes with it.

## Settle branches and order independence

For a physical vault (`typeVault == 2`), the writer receives `getExcessCollateral` (the overcollateralization) plus a share of the redemption pool:

1. `receivingAssetBalance == 0`: pay no strike, pay `collateralBalance * shortAmount / otokenQuantity`.
2. `strikePayout > receivingAssetBalance`: pay the whole receiving balance, derive `strikeCount` by converting it back into an oToken count, `contractsLeft = shortAmount - strikeCount`, pay `collateralBalance * contractsLeft / (otokenQuantity - strikeCount)`, then decrement quantity by `strikeCount + contractsLeft`.
3. otherwise: pay the full strike for `shortAmount` and decrement quantity by `shortAmount`.

The three branches are order independent only because branch 3 also decrements quantity. If an early writer takes strike for all his short amount while his collateral share stays in the pool, the later writer's denominator must already exclude those options. Test two writers and one redeemer in both settlement orders; if the fork drops the branch-3 decrement, the pool strands the difference and the first settler is overpaid in strike terms.

## Excess removal is one-shot

`_removeExcessCollateralFromRedemptionBalances` runs on the first redeem or settle:

- OTM (put `U >= K`, call `U <= K`): set `collateralBalance` to 0, so writers recover the full collateral through `getExcessCollateral`.
- ITM put: return, because `collateral == strike` and there is no excess.
- ITM call: only act while `collateralBalance == collateralQuantity` (the canonical one-per-oToken value). Subtract `qty - qty * U / C`, the collateral value above the delivery obligation.

The equality check is the idempotence guard. A fork that decrements `otokenQuantity` on redeem, or adjusts collateral before this function runs, makes a second call think the removal already happened and skips it, or removes the excess twice.

## Rounding directions and the guard-asset mismatch

Read the library before assigning a direction. In Gamma's `FixedPointInt256`, `toScaledUint(a, decimals, _roundDown)` rounds UP when `_roundDown` is false and DOWN when it is true. The parameter is the down-rounding flag, not the desired direction.

- `getExpiredPayoutRate` calls `toScaledUint(collateralDecimals, true)`: payout per oToken rounds DOWN. The pool books the canonical collateral at a floor, so the redeemer never takes more than reserved; the residual dust stays in the pool.
- `getStrikePaymentAmount` calls `toScaledUint(paymentDecimals, false)`: payment rounds UP. Any non-zero amount pays at least one unit of the payment asset, so splitting redemptions cannot exercise for free.

The C46 require still keys on collateral decimals while the payment is denominated in strike (calls) or underlying (puts). That mismatch is real but only produces a sub-unit overpayment by the exerciser, never a zero payment. Before building a free-exercise or last-redeemer finding, prove the direction with a deployed `eth_call` at the boundary (`amount = 1`): for a 6-decimal USDC-struck call, payment must be 1 micro-USDC, not 0. A floor assumed in the wrong direction turns this dust into a phantom finding. If a fork changes either call to the opposite flag, the pool-side dust becomes a real leak; that is the fork patch to test.

## Insolvency / C32 reachability before reporting a settle freeze

A physical vault that cannot settle because `getExcessCollateral` returns `isValidVault == false` (C32) is only a finding if an attacker can create the insolvency. Check the invariant first:

- mint books the canonical deposit (one collateral per call oToken, strike per put), not the actual balance;
- every `WithdrawCollateral` runs `_verifyFinalState`, so a vault cannot be left below its pre-expiry requirement;
- post-expiry the call obligation is capped at par by the peg-equivalent cap and the put obligation equals the strike, so `obligation <= deposit` for every price path.

A vault opened through the public flow therefore cannot become insolvent through price movement or depeg. The only remaining vector is a collateral token whose actual balance falls below the booked amount after deposit: fee-on-transfer, negative rebase, or an admin burn/blocklist. Enumerate the whitelisted collateral set and confirm each is standard or value-accruing; if one is rebasing or fee-on-transfer, that series is the candidate and the PoC must start from a real deposit of that token. Record C32 as a verified negative when the set is clean. Why: the liveness revert looks reportable in isolation, but a vault that cannot become insolvent has no attacker path, and the whitelist token mechanics are the only place the invariant can break.

## Product invariant: a physical call must be collateralised in the underlying

The canonical one-collateral-per-oToken booking assumes `collateral == underlying` for calls. A product with a different collateral (a WHYPE call collateralised in USDC, for example) books one cheap collateral unit per oToken while the ITM delivery is one WHYPE, so the vault is undercollateralised by construction and a redeem drains the difference from the pool. The factory and whitelist must reject it; test `createOtoken(underlying, strike, collateral != underlying, ..., isPut=false, isPhysicallySettled=true)` as a negative control and require `OtokenFactory: Unsupported Product`. If it is accepted, build the redeem PoC: the buyer's payout is `U/C` capped at one collateral unit, which is the whole pool deposit, while the writer's collateral is worth less than the underlying delivered. Record the rejection as the closed control; only an accepted product is a lead.

## Epoch vault layer (PhysicalLiquidityPool)

A physical vault wraps the Gamma engine with epochs, deposits, a withdrawal queue and share accounting. Drive it on a fork through its own state machine, not by calling the accounting module directly:

1. Read `epoch()`, `totalSupply()`, `depositMode()`, `pendingDeposits*`, `isEpochLocked()` and the secondary cap before seeding. A secondary-only vault accepts `depositSecondary`; primary deposits revert or are ignored.
2. `depositSecondary(amount)` while the epoch is open, then `lockUnlockEpoch(true)` as guardian, `setEpochPrices(dpS, dpP, wpS, wpP)` as pricer, `vm.warp` past the epoch duration (read the delay; the live Rysk vault uses 3601 seconds), then `executeEpochCalculation()`.
3. To exit: `initiateWithdraw(shares)` queues the request, then the NEXT epoch must lock, set withdrawal prices, execute, and only then `completeWithdraw()` pays. A same-epoch withdraw is not a bug; it is the queue.
4. For a secondary-only vault, set the primary withdrawal price to 0. A non-zero `wpP` makes the queue roll forever because the primary leg holds no assets; that is a pricer input, not a code defect. Test both values and record the roll as the knob's effect.
5. Close on deltas: deposit 1,000 USDC and assert the withdraw is 999.999999 USDC (1 wei floor) with share supply and `pendingWithdrawals` back to baseline. Never assert absolute balances; the vault already holds user funds.

The governor can be granted guardian and pricer on the fork via the Authority's `pushGuardian`/`pushPricer`; label the result harness evidence because it manufactures roles.

## Registry and whitelist surfaces

- `PhysicalOptionRegistry.setAddressBook` and `refreshGammaAddressesFromAddressBook` are governor-only, and the NatSpec already documents the collateral-stranding hazard of refreshing across a hard Controller rotation while series are active. That is an operational precondition for governance, not a permissionless finding.
- `Whitelist.blacklistCollateral` flips only `whitelistedCollateral`; `isWhitelistedProduct` reads `whitelistedProduct[productHash]`, so existing products survive a collateral blacklist and can still create oTokens. This is the acknowledged stale-whitelist issue (Gamma L-1) and is in the do-not-report list. It also requires a voluntary deposit of the blacklisted token, so it is not a forced loss.

## Audit checklist

1. Reconcile `collateralBalance`, `receivingAssetBalance` and `otokenQuantity` to the canonical mint total before reading settlement code.
2. Simulate one writer plus one redeemer, then two writers in both settlement orders, then partial exercise.
3. Confirm mint, burn, redeem and settle each move the fields they are supposed to move; redeem must not touch quantity, settle must decrement by shortAmount across all three branches.
4. Check excess removal is one-shot and its canonical-equality gate.
5. Confirm both rounding flags at the boundary: `getExpiredPayoutRate` rounds down, `getStrikePaymentAmount` rounds up. Compare the C46 asset (collateral decimals) with the payment asset (strike for calls, underlying for puts).
6. Check the zero-strike call path: strike payment is skipped, payout still pays, excess removal still runs.
7. Check the OTM put path zeroes the collateral balance so writers recover full collateral.
8. Close the ledger: redeemer payouts plus writer payouts equal total collateral deposited, receiving balance returns to zero, quantity returns to zero.

## Fork setup for an already expired series

Minting is blocked after expiry, while settlement needs finalized expiry prices, so a single historical fork block rarely gives both. On a latest-state fork the simpler route is to create the series locally: `OtokenFactory.createOtoken` is permissionless for a whitelisted product and only requires `expiry > now`. Mint through `Controller.operate`, then `vm.warp` forward; local storage survives the warp because the fork block does not change. The only missing input is the oracle price at the synthetic expiry, so mock `getExpiryPrice` and `isDisputePeriodOver` for that `(asset, expiry)` pair and label the result harness evidence, not a live PoC.

End-to-end recipe against a live deployment:

1. `Controller.operate` starts with `authorizedCallers[msg.sender]`. Prank the live operator and let the operator own the vault. Redeem burns the oTokens from `msg.sender`, so the operator must hold them.
2. `handleRedeem` pulls the strike payment from `_args.receiver`, not from the caller. Fund the receiver and approve the MarginPool, not the Controller: `MarginPool.transferToPool` uses `safeTransferFrom` with the pool as spender.
3. Warp twice: redeem inside `[expiry, expiry + redeemTimePeriod)`, then settle at or after `expiry + redeemTimePeriod`. Read the deployed `redeemTimePeriod()` first; one warp past the window makes redeem revert `C39`.
4. `canSettleAssets` checks `isDisputePeriodOver` as well as `getExpiryPrice`; mock both for the same pair. The ITM gate is strict: choose `underlyingPrice > strike` for a call and `< strike` for a put; equality pays zero.
5. Close the ledger on the fixture: partial redeem of `60000099` on a 2-oToken call at strike 65 and expiry price 66 pays 39.000065 payment asset and 0.60000099 collateral; the writer settles for the remaining 1.39999901 collateral plus the same 39.000065; pool balances return to baseline and `getRedemptionBalance` is `(0,0,0)`. Any deviation is the bug.

Role-gated surfaces are separate: `Controller.operate` is `authorizedCallers`-only (the Rysk operator is the caller), and MMarket is operator-only. A signature or trade finding there needs a user-signed entrypoint or it is out of scope.
