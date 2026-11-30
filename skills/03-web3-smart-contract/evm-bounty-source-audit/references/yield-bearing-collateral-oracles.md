# Yield-bearing collateral oracles

Use when a lending market accepts an ERC4626, staked, or yield-vesting token as collateral and the oracle reads `convertToAssets` or a wrapper around it. The price is only as honest as the vault's accounting and the adapter's direction.

## Map the chain before judging the price

Write the exact call path, for example:

`TroveManager.price_oracle` -> Flex adapter -> Morpho oracle -> cap feed -> ERC4626 feed -> `collateral.convertToAssets(1e18)`

For each hop record: decimals, scaling, staleness source, whether the answer is capped, and whether the hop is upgradeable or re-initializable. A standard adapter with the right scale is not where the bug is; the accounting behind the final `convertToAssets` usually is.

## Direction of the cap

A wrapper that returns `min(raw, cap)` is an upper bound on the raw answer. It can never report above raw, so it cannot overvalue collateral relative to raw. A cap above the current raw is not an overvaluation: the oracle still returns raw. Only a raw value above the realizable value can overvalue the collateral.

Therefore the profitable direction to test first is a raw value that is above what holders can actually redeem. Check whether `totalAssets` includes locked, queued, or illiquid assets, and whether a withdrawal or loss can move it.

## Donation and inflation

Donating the underlying asset raises `balanceOf(vault)` but may not raise `totalAssets` at all:
- If `totalAssets` is a stored value updated only by `report` or `notify`, the donation is invisible until that call. The attacker bears the donation and cannot borrow against it.
- If `totalAssets = storedTotal - lockedProfit`, a donation is locked as profit and vests over time. At the notify instant the oracle is unchanged; it rises only as the profit unlocks.
- An OZ-style virtual-share offset (`+1` assets, `+10**offset` shares) makes the classic first-depositor inflation unprofitable at small scale.

On Morpho Blue, `supplyCollateral` is permissionless and accepts the borrower as `onBehalf`, so a third party can credit collateral to a manager-owned borrow position and inflate `totalCollateralQuoted`. Before filing that as an inflation attack, verify the vault's virtual-share offset is derived from the relevant asset decimals and run the repo's own donation-absorption test. If the offset absorbs the donated collateral and the test passes, record a verified negative instead of a lead.

A donation that pushes raw above a cap makes the oracle report the cap, which is lower than raw. That is undervaluation, not overvaluation.

For a wrapper whose `totalAssets` is a composition (for example `escrow.balance() + balanceOf(wrapper) - lockedRevenue`), reproduce the composition in a fork test and assert `totalAssets` equals it and `previewRedeem(1e18)` equals `totalAssets * 1e18 / totalSupply` before judging the feed. Then test each lever separately: a direct donation raises `balanceOf(wrapper)` and moves the feed; a revenue-lock path that adds the asset and locks the same amount leaves net assets flat; the staked-token rate (`exchangeRateStored` versus `exchangeRateCurrent`) and the escrow's `stakedAmount * rate` must be monotonic and not pushable down.

Do not call a donation a finding until the profit inequality closes. If the attacker owns fraction `f` of the wrapper supply and donates `D`, the collateral value rises by `f*D` and the borrow capacity by `LTV*f*D`, at cost `D - f*D`. Net = `LTV*f*D - (1-f)*D`; break-even requires `f > 1/(1+LTV)`, and at `f = 1` the net is zero because the donation is real collateral. An unprofitable donation is a griefing vector at most, not a theft.

## Vesting and un-notified yield

`notify` is often permissionless and optional. Before the next notify, `storedTotal` excludes yield that is already sitting in the vault balance, so `convertToAssets` underreports. This is a downward deviation: a borrower can look less collateralized than the true balance suggests.

Check whether an attacker can suppress notify or time it to keep the oracle low. If notify is permissionless and any keeper can call it, suppression is not reliable. Also check that calling notify cannot lower `totalAssets`: at the instant of notify the unvested diff is subtracted, so the value should equal the old stored total, not drop below it.

## Re-initialization and upgradeability

- Call `initialize` on the proxy and require `InvalidInitialization`. A one-shot initializer that is still open lets an attacker set the base feed, the cap, or the initial price.
- Read the ERC1967 implementation slot. A UUPS vault is upgradeable by its access role; treat that as third-party admin risk unless the paid code controls it.
- Confirm `initialPrice`, `initialTimestamp`, and `annualYieldCap` have no setter.

## Auction liveness

A zero starting-price buffer plus a high minimum-price floor is a liveness risk, not a price-manipulation win: if the market trades below the floor, the auction cannot clear and the Lender cannot free funds. If the program excludes expected auction outcomes or the zero-buffer issue is already acknowledged, do not re-report it as High.

## Feed staleness and liveness

A third-party feed that reverts on stale data freezes every entrypoint that reads the oracle: borrow, liquidate, redeem, and health checks. Test it by mocking `updatedAt` past the feed's heartbeat and confirming the revert, then record the exact stale window and the frozen entrypoints.

Classify it by root cause. A natural relayer outage is third-party/operational, not an attacker trigger, and is usually excluded when the program excludes third-party oracle data. It becomes a candidate only when the paid adapter was supposed to add a fallback, the paid code chooses the feed, or an attacker can actually cause the staleness. Do not report a feed outage as a High without a non-privileged trigger.

## Test set

1. Read `get_price()` and compare with `convertToAssets(1e18) * quote` at several blocks.
2. Donate 1, 5, 20, and 50 percent of TVL; re-read the oracle and the redeemable value.
3. Warp across the cap period; confirm `min(raw, cap)` and whether the cap can bind below a healthy borrower's CR.
4. Mock the base feed to return 0, negative, stale, and huge values; check adapter and market reverts.
5. Seed the market, open at MCR, and attempt an overborrow/default. Measure the Lender loss, not the attacker's gross token delta.
6. Run the negative control with the oracle fixed at the honest price.
7. For a composed `totalAssets`, assert the composition and test a donation against borrow capacity, not only the feed price.

A finding is payable only when the root cause is in the paid code. If the defect is in the vault, the cap engine, or the Morpho oracle, record it as a third-party negative even when the Flex adapter relays it.