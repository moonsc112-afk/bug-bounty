# Morpho Vault V2 Midnight adapter harness notes

Use with `foundry-audit-harness` when auditing `vault-v2` Midnight adapters.

## Setup order

1. Deploy Midnight from creation bytecode with `vm.getCode("Midnight.sol:Midnight")`, then enable lltv and liquidation cursor and set the fee setter.
2. Build the adapter factory with `enterGateFactory` enabled before creating the adapter. Changing it after creation is not a setup shortcut.
3. Create `WhitelistEnterSubGate`, set both credit and debt whitelisters from the handler address, then create an `IKRCompatibleEnterGate` wrapper through the factory and call `addAdmitterFactory(adapterFactory)` from `gate.roleSetter()` (the handler when constructed there).
4. Whitelist the adapter on the credit side and the taker on the debt side for gated buys.
5. For force deallocations, set `midnight.setIsAuthorized(address(adapter), true, address(taker))`. The adapter calls `midnight.take` with the taker as buyer, so the taker must authorize the adapter. Also call `parentVault.setBalanceOf(taker, 1)` or the adapter reverts `TakerHasNoShares`, and approve the loan token from the taker to the adapter for `assets + settlementFee`.
6. Allocate assets to an `AdapterMock` through `parentVault.allocate` before cross-funded buys, then pass `abi.encode(address(fundingAdapter), bytes(""))` as callback data and assert `fundingAdapter.realAssets()` falls by `buyerAssets`.

## Batch extension checklist

When adding another four-combination batch on top of an existing handler:

1. Extend the previous handler instead of copying it. Its constructor already deploys the earlier adapters, gates, and vault allocations; reuse `_configure`, `_buy`, `_activeId`, and the base action set.
2. Give every new ghost and state variable a unique batch prefix before compiling. Inherited `public` names collide as attempted overrides.
3. Use an action-kind tag in `uint8`; values must be 0 through 255. Number each batch from 201 so a tag such as 301 fails `Invalid implicit conversion from int_const 301 to uint8`.
4. Add the new adapter to the `realAssets` array and raise its fixed length. A missing adapter silently drops valuation coverage; a wrong length fails compilation.
5. Raise the excluded-selector array length and append every new action. The array length is checked at runtime, and a missed selector either slows the 256-run campaign or makes the action run unguarded.
6. For a new gate variant, change only the admitter mapping on a fresh gate created through `gateFactory`, then reuse the gated adapter. `addAdmitterFactory` accepts `address(0)`, the adapter factory, and a foreign factory independently.
7. For N simultaneous adapter locks, add one callback contract per adapter and chain sell callbacks inner to outer. Each `onBuy` probe runs while its own sell is locked; the innermost callback probes all N. Gas grows with depth (nine locks was about 25M gas).
8. For N markets with stale credit plus loss, direct-repay each market, set both oracle prices to zero and liquidate each, restore prices, then submit and execute `forceRemove` for each. Assert every `lossFactor > 0`, every withdrawable is nonzero before and unchanged after, allocation drops by the sum of stored `netCredit`, and vault balance is unchanged.
9. Keep one teeth test per batch action and one 256-run campaign for the base action set. Confirm the campaign log prints its own `runs: 256`, call count, revert count, and `Suite result: ok`.

## Action recipes

- forceDeallocate: use `parentVault.forceDeallocate(adapter, abi.encode(market, taker), assets, taker)`. Track realAssets before and after, and assert the drop is at most `assets + dust`.
- forceRemove: call `submit(abi.encodeCall(forceRemove, (id)))` then execute it. Record removed ids; assert `forceRemoved == true`, `netCredit == 0`, and absence from `marketIds`.
- forceSellable: submit and call `setForceSellable(id)`. Set `shortfallAllowance` to zero first so a discounted sale only passes because the flag is set. Record `netRate` before the sale and assert it is unchanged after.
- gate: after a gated buy, remove the adapter's credit-side whitelist so any later credit increase requires a transient admit. After a gated force deallocate, assert `canIncreaseCredit(taker) == false` and `canIncreaseCredit(adapter) == false`.
- loss: when `lossFactor(id) > 0`, `realAssets` uses current net credit from `midnight.updatePositionView(dummyMarket, id, adapter)` rather than stored `marketData.netCredit`. In the mock, decrement expected book assets by the amortized value change, not by nominal loss.
- liquidation: set both oracle prices low, call `midnight.liquidate`, then restore prices before further actions.
- RCF partial repay: enable `lltv < WAD` on Midnight, create the market with `rcfThreshold = 0`, drop both oracle prices to `0.4 * ORACLE_PRICE_SCALE`, try a full-debt repay and expect `RecoveryCloseFactorConditionsViolated`, then halve the repay until liquidation succeeds. Assert the denied call leaves debt and withdrawable unchanged and the allowed call raises withdrawable by exactly the repaid units.
- nested funding during a sale: an outer sell locks only the seller's market id. A nested buy on a different maturity market funded by a different adapter should succeed and reduce that adapter's allocation by `buyerAssets`; self-funding from the locked market should revert `SellInProgress`. Catch the nested result inside `SaleCallback.onBuy` with the expected selector rather than expecting the outer call to revert.
- multiple losses before forceRemove: after the first loss, restore prices and buy again in the same market to create new debt, then realize the second loss. Assert the allocation drop equals stored `netCredit` before removal, not the current net credit after losses, and that vault balance is unchanged.

## RCF threshold zero with bad debt

When bad debt is realized, `_position.debt` is reduced by the bad-debt amount before the RCF check. For a single collateral, the remaining debt equals the collateral value divided by `maxLif`, so `maxRepaid` equals the remaining debt. Any valid `repaidUnits` therefore satisfies the first disjunct and is accepted regardless of `rcfThreshold`. A threshold of zero cannot force a RecoveryCloseFactor rejection in the bad-debt path; assert acceptance through `maxRepaid` instead, and keep the RCF-boundary tests in the no-bad-debt path.

## Deferred-action windows

Every timelocked action (`forceRemove`, `setForceSellable`, `setSkimRecipient`, timelock changes) creates a window between submission and execution. Audit what the adapter still permits in that window, not just what changes at execution.

`onBuy` checks `forceRemoved` but has no pending-removal state. A market with a submitted `forceRemove` therefore still accepts purchases until the timelock expires, and the eventual `forceRemove` writes off the entire stored net credit, including credit bought in the window. A seller can be paid by the vault for credit that is then written off. The same shape exists for a pending `setForceSellable`, which is already covered by the public Cantina draft; `forceRemove` is a separate action with the same root cause, so check duplicate policy before submitting.

When testing, submit the timelock, buy more credit through an approved maker offer or allocator take, warp past execution, and assert that the seller's balance rose while the late credit and allocation went to zero. Assert the buy is still allowed after submission; that is the missing guard, not the writeoff itself.

A stronger variant does not need an allocator action at exploit time. Ratify a standing maker buy offer before the `forceRemove` submission, then let a third party take that pre-ratified offer after submission and before execution. The seller receives the purchase price, and the later `forceRemove` writes the purchased credit off. The remaining trust condition is the prior offer approval, so state that precondition explicitly; still check duplicate policy because the root cause is shared with the pending `setForceSellable` case.

For a real `VaultV2` reproduction, create a test that inherits `MidnightAdapterTest`, call `setUpRealVault()`, use `buyOnRealVault`, and set the `forceRemove` timelock with `submitTimelock(forceRemove.selector, 1 days)` before submitting the action. A late offer built with `makeBuyOffer` still carries the pre-`setUpRealVault` maker in `storedOffer`: overwrite `offer.maker`, `offer.callback`, and `offer.ratifier` with the current adapter, give it a unique group, and set an expiry beyond the timelock. Ratify it before the submission when testing the third-party variant, then take it with `takeWithAccrual` after warping. Isolate the candidate with `--match-test`; the inherited base contributes its whole suite under `--match-path`.

## Mutation targets

- The `netCredit` discount line in `realAssets` catches missing amortization, but only when the handler creates non-zero rates with a discounted buy.
- The `forceSellable` assignment catches flag omission with `invariant_forceSellable` and a zero force-sell counter.
- Restore with `git checkout -- src/...`, then compare the worktree SHA-256 before and after. On Windows, `git show HEAD:file` may differ because of CRLF conversion; use `git --no-pager diff HEAD --ignore-submodules -- <file>` to confirm no source drift.
