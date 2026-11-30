# Harness on verified deployed source

Use when repo HEAD is not what runs, or when there is no checkout. The harness
proves behavior of the deployed code, not of the repo.

## Acquire the source

```bash
# impl address from the proxy slot
cast storage <proxy> 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc --rpc-url <rpc>
# verified source bound to that impl
curl -s '<blockscout>/api/v2/smart-contracts/<impl>' > impl.json
```

Fields that matter: `source_code`, `additional_sources` (list of
`{file_path, source_code}`), `compiler_settings`, `compiler_version`,
`optimization_runs`, `file_path`.

Before trusting the source, recompile it with the same compiler and settings and
compare `evm.deployedBytecode.object` against `eth_getCode`. Mask the OZ UUPS
`__self` immutable: the impl address appears about five times in live bytecode
and as zeros in a fresh compile, so `live.replace(addr, "0"*40) == compiled` is
the expected proof.

## Project layout

```toml
[profile.default]
src = "src"
test = "test"
libs = ["lib"]
solc = "0.8.15"              # exact pragma of the live source
optimizer = true
optimizer_runs = 115         # from compiler_settings
allow_paths = ["../<repo>"]  # remappings that live outside the project
remappings = [
  "@openzeppelin/=../<repo>/node_modules/@openzeppelin/",
  "forge-std/=lib/forge-std/src/"
]
```

Copy the live file to `src/<dir>/<Name>.sol` keeping its import layout, and copy
only the interfaces it imports. Interfaces in an actively developed repo often
pin `pragma solidity 0.8.22;`; relax those copies to `^0.8.0` or the 0.8.15
build fails with `No compiler version exists that matches the version
requirement`. Never touch the pragma of the contract under test.

## Mocks

The pool often uses the LST token itself as the share-conversion source:
`IStakingPool(address(lst)).getStakeByShares(...)`. So the token mock needs both
ERC20 and the conversion functions.

```solidity
contract MockLST is MockERC20 {
    uint256 public totalStaked;
    uint256 public totalShares;

    function setRate(uint256 staked, uint256 shares) external {
        totalStaked = staked; totalShares = shares;
    }
    function getSharesByStake(uint256 a) public view returns (uint256) {
        if (totalStaked == 0) return a;
        return a * totalShares / totalStaked;
    }
    function getStakeByShares(uint256 a) public view returns (uint256) {
        if (totalShares == 0) return a;
        return a * totalStaked / totalShares;
    }
}
```

A priority-pool mock only needs `canWithdraw(address,uint256)` returning a
large number; the interface type is not required at compile time because the DUT
calls the selector on an address.

Deploy the implementation behind a proxy when it calls `_disableInitializers()`:

```solidity
WithdrawalPool impl = new WithdrawalPool();
bytes memory data = abi.encodeWithSelector(
    WithdrawalPool.initialize.selector, token, lst, priorityPool, 1, uint64(0)
);
WithdrawalPool pool = WithdrawalPool(address(new ERC1967Proxy(address(impl), data)));
```

## Invariant modeling rules

These three mistakes produce red campaigns that are harness artifacts, not bugs.

1. Moving the share rate without rebasing. If a handler calls
   `setRate(staked, shares)`, the pool's LST balance must grow with the rate; in
   production stLINK rebases. Without that, `stakeValue(shares) <= lstBalance`
   fails the moment the rate moves up.
2. Mixing the two backings. Queued shares are backed by LST held in the pool;
   finalized `partiallyWithdrawableAmount` is backed by the underlying token.
   Compare token balance to credits only, and LST balance to queued shares only.
3. Summing the wrong id range. Credits persist after `indexOfNextWithdrawal`
   advances past a consumed entry, so sum credits over every id. Shares belong
   only to ids at or after the index.

Skeleton properties:

```solidity
function invariant_queuedClaimsAreBacked() public view {
    (uint256 shares,,) = _active();
    assertLe(lst.getStakeByShares(shares), lst.balanceOf(address(pool)) + 1);
}
function invariant_tokenCoversCredits() public view {
    (, uint256 credit,) = _active();
    assertGe(token.balanceOf(address(pool)) + 1, credit);
}
function invariant_strandedValueIsDust() public view {
    (uint256 shares,,) = _active();
    uint256 excess = lst.balanceOf(address(pool)) - lst.getStakeByShares(shares);
    assertLe(excess, lst.getStakeByShares(100) * (handler.finalizes() + 1));
}
```

`_active()` reads `getWithdrawals(ids)` for `1..lastId`, adds
`partiallyWithdrawableAmount` for every id, and `sharesRemaining` only when
`id >= indexOfNextWithdrawal`.

## Deterministic repro for a rounding bug

Bound the loss before writing prose. If the code deletes a remainder below a
constant `K` share units, the worst case is `K * stakePerShare` wei, evaluated
at the live rate read from `totalStaked/totalShares`. At a rate near 1.25 and
`K = 100` that is under 126 wei, which is informational, not payable.

Choose numbers so the partial branch actually runs: with `sharesToWithdraw`
floored, a deposit only 200 wei short of the queued amount can still consume the
whole entry when the share price is large. Print both the deleted share claim
and the stranded token/LST balance; they are different quantities.

## Verify

```bash
forge test -vv
# require: every test PASS, and the invariant line prints runs/calls with 0 reverts
```

A campaign at 64 runs and about 2000 calls is enough to prove the properties on a
small state machine and finishes in seconds. Keep one 256-run campaign as
standing evidence if the invariant is central to the report.
