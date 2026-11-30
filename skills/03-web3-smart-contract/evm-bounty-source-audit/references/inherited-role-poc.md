# Inherited-role fork PoC

Use when a new governance layer attaches to an existing market or proxy and the attach path leaves a privileged role with the old operator. The finding is not that the role exists; it is that the new owner never chose the holder, so the holder is a non-trusted actor against the new trust boundary.

## 1. Read the live role graph

- Read `manager()`, `operator()`, `immutabilityDeadline()`, and the economic getters (`expRate()`, `redeemFeeBps()`, `targetFreeDebtRatioStartBps()`, `targetFreeDebtRatioEndBps()`, `maxBorrowDeltaBps()`).
- Confirm the operator is the new DAO's router and the manager is the incumbent, not the DAO.
- Confirm the immutability deadline is in the future, so the economic setters are still live.

## 2. Prove the incumbent can still move the economics

```solidity
function test_liveManagerCanChangeEconomicsAfterAttach() public {
    vm.createSelectFork(RPC);
    assertEq(market.manager(), incumbent);
    assertEq(market.operator(), daoRouter);
    assertGt(market.immutabilityDeadline(), block.timestamp);

    uint64 oldExpRate = market.expRate();
    uint16 oldFee = market.redeemFeeBps();

    vm.prank(incumbent);
    market.setHalfLife(uint64(12 hours));
    vm.prank(incumbent);
    market.setRedeemFeeBps(uint16(500));

    assertGt(market.expRate(), oldExpRate);
    assertEq(market.redeemFeeBps(), 500);
}
```

- Compute each argument before `vm.prank`; a prank is consumed by the first cheatcode call made while arguments are evaluated.
- Use the boundary value the setter accepts, not an out-of-range value that reverts. The boundary is the harm the design permits. For a Monolith-style `Lender`: `halfLife` 12 hours, `redeemFeeBps` 500, `targetFreeDebtRatio` 500 / 9500, `maxBorrowDeltaBps` 50 or 200.
- If the contract exposes `expRate` rather than `halfLife`, quote the derived half-life or the rate change, not a made-up getter.

## 3. Prove the no-deadline power

```solidity
vm.warp(market.immutabilityDeadline() + 1);
vm.prank(incumbent);
market.setManager(address(0xBEEF));
assertEq(market.manager(), address(0xBEEF));
```

Run this as a separate test. The economic setters have a deadline; `setManager` often does not. The durable part of the finding is the role the incumbent can hand on after the market is otherwise immutable.

## 4. Pair with the unit test

Grep the attach test for `assertEq(market.manager(), oldManager)` or the equivalent. That test is the code-level evidence that the attach path preserves the incumbent; it is not the finding. The fork test is the live impact. Put both in the PoC text.

## Report shape and scope argument

- Call the role permissioned, not admin. The scope argument is the program's non-trusted-actor exception: the new DAO did not grant the role, so the admin trust assumption does not attach to the new owner.
- State the DAO's displacement path and its cost: which function changes the manager, who owns it, and how long a passed proposal takes. The incumbent acts in the next block.
- State the worst permitted values and their effect: the current values, the boundary values, and the multiplier between them.
- Disclose any internal audit that already grades the same mechanism. If the report is not in the program's previous-audits table, say so; let the committee rule on the known-issue point.

## Pitfalls

- The setter may enforce a range. A value outside it reverts and proves nothing. Read the require bounds first.
- `vm.prank` is consumed by the first cheatcode call. Bind the signature or computed argument first, then prank immediately before the setter.
- The manager may be a contract or multisig. `vm.prank` on its address works for a direct `msg.sender` check; a role hash check reads the same address.
- Do not call the incumbent "admin" or "trusted operator" in the report. That framing hands the triager the admin-exclusion ruling.
