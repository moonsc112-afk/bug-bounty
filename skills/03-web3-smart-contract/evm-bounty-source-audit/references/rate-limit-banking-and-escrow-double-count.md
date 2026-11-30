# Rate-limit banking and async-escrow double count

Use when a strategy adapter has an asynchronous exit or redemption queue, or when a vault caps `totalAssets` growth with a per-second `maxRate`. The two patterns below compound: an escrow double count creates the inflation, and a banked rate cap lets it be realized despite the cap.

## 1. Async-escrow double count

Look for an adapter value function shaped like:

```solidity
function _totalValue() internal view returns (uint256) {
    return _positionBalance() + _exitEscrowMTokens();
}
```

`_exitEscrowMTokens()` usually returns the request amount for both `Pending` and `Canceled` statuses, and 0 only for `Processed`. After the venue rejects or cancels the request and returns the escrowed token to the adapter, `_positionBalance()` already includes the returned tokens while the status is still `Canceled`. The same tokens are counted twice.

Audit steps:

1. Enumerate every adapter `_totalValue()` component and the status machine of each async request.
2. For each status (`Pending`, `Processed`, `Canceled`), decide whether the escrow is in the wallet, still at the venue, or already returned. Check the code, not the comment.
3. Find every writer that can clear the slot: keeper/owner-only `clearExit`, a permissionless settle, and `_settleReturnedExit` calls inside `requestExit`, `_allocate`, `_deallocate`. Note when `_deallocate` skips the settle because idle balance already covers the withdrawal.
4. Confirm a view path cannot settle: `totalValue()`, `realAssets()`, and vault `totalAssets()` are views, so the window persists until a state-changing call or a privileged clear.
5. Test: after the escrow returns, assert `realAssets > fairValue`; after the keeper clear, assert the fair value returns. Then test a vault redeem inside the window, not only the inflated view.

Impact: the inflated PPS pays an early redeemer more than their share; the excess is socialized to the remaining holders. The loss is bounded by the escrowed amount and the redeemer's share, not by the whole TVL.

## 2. Banked `maxRate`

A vault often limits growth with:

```solidity
uint256 elapsed = block.timestamp - lastUpdate;
uint256 maxTotalAssets = _totalAssets + (_totalAssets * elapsed).mulDivDown(maxRate, WAD);
newTotalAssets = MathLib.min(realAssets, maxTotalAssets);
```

The cap is a function of time since the last accrual, not since the suspicious event. A quiet vault banks headroom. When the escrow double count appears, the next `accrueInterest` can realise the full amount even though the event happened one block earlier.

Critical detail: a keeper `clearExit` usually does not call `accrueInterest`, so the keeper clear does not reset `lastUpdate` or reduce the bank. The attacker can front-run `clearExit`, call `accrueInterest`, and redeem atomically.

Preconditions to test:

- The attacker holds shares before the quiet period. A fresh deposit calls `accrueInterest` and resets the bank, so the attacker must be an existing holder or acquire shares by transfer or secondary market.
- The venue cancellation and return are external events. The attacker only needs to monitor them.
- The quiet period is measured from the last vault accrual, not from the request. `requestExit`, `rejectRequest`, and the escrow transfer do not accrue the vault.

PoC sequence:

1. Holder deposits at the fair PPS.
2. Warp `D` days, keeping the strategy NAV fresh (respect `maxNavStaleness`).
3. Keeper requests exit; venue rejects; escrow returns.
4. Warp further if needed; call `vault.accrueInterest()` explicitly.
5. `vm.prank(holder); vault.redeem(shares, holder, holder)`.
6. Keeper `clearExit`; read the remaining holder's `previewRedeem` and compare with the original deposit.

Convert `maxRate` to APR with `maxRate * 31_536_000 / 1e18`; it is a per-second WAD rate. Compare the banked cap with the escrow amount and the vault TVL to decide whether the High threshold is reachable.

## 3. Vault view gotchas

- `totalAssets()` can return a stored `_totalAssets` rather than a fresh sum. Many VaultV2 variants return stored values once `firstTotalAssets != 0`; call `accrueInterest()` explicitly before reading a PPS after a warp. A view call before accrual can show the old, fair number and make the PoC fail for the wrong reason.
- `firstTotalAssets == 0` switches the vault into a different branch. Do not assume the same branch on a fork; read the getter.
- When testing an ERC4626-style `redeem(shares, receiver, onBehalf)` from the test contract, `vm.prank(onBehalf)` is required. Without it the vault subtracts from `allowance[onBehalf][msg.sender]`; a zero allowance underflows with panic `0x11`, which looks like a vault bug rather than a missing prank.
- A test mock named `MockMYTVault` may simply be a subclass of the real `VaultV2`. Check the inheritance before dismissing a mock-only pass; if it is a subclass, the pricing and redeem path are real, but the fork block and storage still matter.

## 4. Severity and disclosure

- Before rating a strategy finding, prove the adapter is attached to a live vault. Enumerate `adaptersLength()` and `adapters(i)`, then call a strategy-only getter such as `pendingExitId()` or `pendingExitMTokens()`. Also look for a `broadcast/Deploy<Strategy>.s.sol/<chain>/run-latest.json`. No adapter and no broadcast means code-only, not a live loss; state it separately from the live bound.
- A team test that documents the double-count window and relies on a keeper clear is not the same finding as an economic exploit. The test often asserts only `realAssets` inflation and a successful `clearExit`; it does not test a vault redeem, a front-run, or the banked cap. Say this explicitly in the dedup section.
- Check public audits and the live known-issues list for the same root cause. An audit that predates the adapter or the escrow feature does not cover it, even when it covers the surrounding vault.
- A mock-only pass is evidence for review, not for submission. Clone the real `VaultV2` artifact or deploy the pinned implementation and rerun the same sequence.
