# Foundry PoC recipes

Reusable patterns from building Foundry PoCs against deployed contracts and challenge fixtures. Pair with `references/toolchain-windows.md` for setup.

## Fork pinning
- A head-only `createSelectFork(url)` is not a reproducible PoC. A fixed tick, price, or size fits the head at authoring time and reverts after the head moves. Pass the block, record it in the report, and check that the test log's block number matches the claimed block.
- Pinned historical state usually requires an archive RPC. Probe a historical `eth_getCode`/`balance` at the block before relying on the endpoint. If it cannot serve the state, switch to an archive RPC or rebuild at the current head with a dynamic tick, size, and price. Do not call a head-only green run verified.

## Reentrancy PoC with real signed orders
1. Fork with `vm.createSelectFork(vm.envString("RPC_URL"), vm.envUint("FORK_BLOCK"))` and call the **deployed** contract when it is already initialized and configured. A fresh deployment skips EIP-712 domain and fee setup.
2. Fund actors with `deal(token, actor, amount)` and approve the spender with `vm.prank(actor)`. A helper contract used as the caller must approve from its own function.
3. Sign with `vm.sign(pk, router.hashOrder(order))` when `hashOrder()` already returns the typed digest. Signature is `abi.encodePacked(r, s, v)`.
4. Put the nested call in a callback helper: store the nested calldata, and in `limitRouterCallback` call the router with `(bool ok, ) = address(router).call(nested)`. Record balances before and after to prove ordering.
5. Confirm the negative controls: replaying the same signed order after status mutation should be a no-op, and a second fill must still collect payment. If both hold, reentrancy alone is not a finding.
6. Check `payer == order.receiver` style skips before claiming free assets. If the skip requires the maker or integrator to choose that receiver, the program's out-of-scope rules likely cover it.

## Arbitrary external-call sink PoC
- Trace who funds the intermediate contract immediately before the call (`_transferIn` into the swap helper). Reproduce that transfer, then set the attacker-controlled external router and calldata.
- Assert three things: attacker received the tokens, intermediary balance is zero, and any approval granted during the call persists. Report the precondition (who supplies the calldata) in the same breath as the impact.

## Challenge-style PoCs with tx-count constraints
- `vm.getNonce(player)` advances for every external call made under `startPrank`. When a challenge asserts a single player transaction, two direct calls such as `approve` then `swap` already fail it. Put the whole sequence in one external `attack()` on the test contract and call `this.attack()` once; the target calls become nested inside one player transaction.
- To pull the player's tokens without a separate approval transaction, sign an EIP-2612 permit in the test and pass `(v,r,s)` into the helper: `digest = keccak256("\x19\x01" || token.DOMAIN_SEPARATOR() || keccak256(abi.encode(PERMIT_TYPEHASH, owner, spender, value, token.nonces(owner), deadline)))`. The helper calls `permit` then `transferFrom`.
- Do not assume `new Helper()` under `vm.startPrank(player)` increments the player's nonce; assert `vm.getNonce(player)` in the test before relying on it. When the count must be exactly one, the test contract itself as the attacker via `this.attack()` is the reliable shape.
- Uniswap v1's `tokenToEthSwapInput` rejects `min_eth == 0` with `InvalidJump`; pass at least 1 wei. A zero minimum reads as a broken swap path rather than a challenge setup error.

## DVDF v4 challenge recipes
- Run each challenge file in its own command: `forge test --match-path test/<name>/<Name>.t.sol -vv`. `--match-path` cannot be passed twice; a combined command fails with `the argument '--match-path <GLOB>' cannot be used multiple times`. Loop over the files for a full sweep.
- Pin every `lib/` submodule to the parent's gitlink (`git ls-tree HEAD lib/`) before building. A recursive clone that lands on newer submodule commits removes imported files and surfaces as a pile of `Source ... not found` errors. This is the same first step as `foundry-audit-harness`; do it before writing any challenge code.
- Capture report numbers with `-vvvv` plus a grep on the challenge's events and getters (`TokenBought`, `TokenSold`, `UpdatedPrice`, `Transfer`, `getMedianPrice`). `--match-test` narrows one function when the file also has `test_assertInitialState`.
- Selfie, flash-loan governance: `_hasEnoughVotes` reads `getVotes` at `queueAction` time, not a past snapshot. Flash-borrow the pool, delegate to the attacker, queue `emergencyExit(recovery)`, repay, `skip(2 days)`, `executeAction`. The delay only postpones execution; it is not a mitigation. Audit check: `getVotes` versus `getPastVotes` at proposal or queue time.
- Climber, execute-before-validation: `execute` loops over the targets before checking `getOperationState`. One batch can `grantRole(PROPOSER_ROLE, attacker)`, `updateDelay(0)`, upgrade the UUPS vault, and self-schedule so the post-loop state check passes. Do not encode the schedule calldata recursively inside the batch. Put a `scheduleSelf()` function on the attacker contract; it rebuilds the same `targets/values/data` arrays and calls `timelock.schedule(...)`, so the outer `execute` and inner `schedule` hash identical arrays.
- UUPS payload: the malicious implementation should inherit `UUPSUpgradeable` with an empty `_authorizeUpgrade`. `upgradeToAndCall` calls `proxiableUUID()` on the new implementation; a plain contract reverts `ERC1967InvalidImplementation`. Pass a `sweepAll(token, recovery)` call as the upgrade data and the delegatecall moves the proxy's whole balance in the upgrade transaction.
- Compromised, reporter key decode: the README hex dump is hex of an ASCII base64 string, not the key. Decode hex -> ASCII -> base64 -> `0x...` key, then confirm with `cast wallet address --private-key <key>` against the reporter list. Two of three reporters move a median in both directions: with two controlled prices and one fixed, the median is the max of the two when both are below the fixed value, and the min when both are above it. Buy at 1 wei, sell at the exchange's full balance, restore the price afterward.
- `safeMint` to a helper contract needs `onERC721Received`; without it the mint reverts `ERC721InvalidReceiver`. Implement `IERC721Receiver` on the attacker or mint to an EOA.

## Compiler and literal traps
- Run `forge test --match-contract <Name> -vv` and read the final `Suite result` line, not the compiler warnings or a piped tail's exit code.
- Use `cast --to-checksum-address` on every address literal that fails Solidity's checksum check; do not hand-edit letter case.
- Cast a non-payable address to `address payable` when the target contract has a payable fallback.

## Proving a fee or authorization gap against live config
- When a finding depends on a missing fee charge or missing authorization, prove it on a pinned fork of the deployed contracts before drafting: call the view builder, decode the payload it produces, then call the state-changing entry point from a zero-balance EOA with no signature. Record the request hash and each decoded field. Why: the payload built by the view call is what the contract stores and signs, so decoding it exposes the exact mismatch without broadcasting anything.
- A high-level Solidity call to an address with no code reverts with empty data. Wrap suspicious calls in `try/catch (bytes memory)` and read the relevant mapping and supply getters on the fork before assuming a role or arithmetic revert. For an ERC-6909 hub, a burn of a token with no registered view contract reverts empty; use an existing token for the live proof.
- If a public nested mapping getter returns zero for the expected key, recover the real key from event logs: filter by the event signature topic plus the indexed argument, then hash candidate byte encodings and compare against the remaining indexed topic. Encodings such as a 16-byte big-endian index are common and not guessable from the getter alone.

## Vault epoch and queue live tests

Epoch-priced vault with queued withdrawals (Rysk physical vault class). Read the vault's own role model first, then drive one full epoch cycle with `vm.prank` on the real role holder.

1. Roles: `pool.authority()`, then `authority.governor()`, `authority.pricer(addr)`, `authority.guardian(addr)`. Membership-style boolean getters are normal; a reverting no-arg `pricer()` does not mean the role is unassigned. Probe the governor, operator, protocol and pool addresses. One address often holds governor, pricer and guardian.
2. State: `epoch()`, `isEpochLocked()`, `epochPriceSetTimestamp(epoch)`, `disputePeriod()`. If the current epoch is already locked and priced, warp to `setAt + disputePeriod + 1` and `executeEpochCalculation()` to close it before depositing.
3. Deposit: `depositSecondary(amount)` (or `depositPrimary` if the mode allows). The amount stays pending until the next execute. Fund the actor from an existing holder with `vm.prank(holder); token.transfer(actor, amount)`. On HyperEVM the wrapped-native `deposit()` can revert for contract callers on a fork; do not fabricate the balance, fund from a holder or assert the short-leg branch instead.
4. Lock, price, execute: `vm.prank(governor); lockUnlockEpoch(true)`, `setEpochPrices(dpP, dpS, wpP, wpS)` with all four nonzero, warp past the dispute period, `executeEpochCalculation()`. The minted shares sit on the pool, not the depositor.
5. Redeem: `vm.prank(user); pool.redeem()`, then read `balanceOf(user)`.
6. Withdraw: `initiateWithdraw(shares)` above `minSecondaryWithdraw`; the receipt epoch is the current epoch; `pendingWithdrawals` increases.
7. Process: lock, price, execute again. Then read `pendingWithdrawals()` and `epochWithdrawalsProcessed(receiptEpoch)`. A short leg leaves both unchanged and `completeWithdraw()` reverts; that is the both-legs-or-neither design, not a bug. Assert it as the roll-forward branch.

Pitfalls:
- `getEpochData(epoch)` returns zeros until the epoch executes; pricing lives in `epochPriceSetTimestamp(epoch)` plus the per-epoch price slots.
- A second `setEpochPrices` in the same epoch reverts as already set; advance the epoch or use the pending one.
- Do not force a payout by donating the missing asset unless the goal is to prove the funded branch; a real holder transfer is the honest setup.

## Aave V3 flash-loan callback PoC

For a callback that redeems collateral and repays the loan:
- Assert the pool's own asset balance is unchanged: `IERC20(asset).balanceOf(aavePool) == poolBefore`. Repayment goes to the aToken, not the pool.
- Assert the premium: `IERC20(asset).balanceOf(aToken) == aTokenBefore + premium`.
- Assert the executor ends with zero borrowed asset and the receiver's profit equals collateral out minus premium and swap cost.
- Do not assert `poolBefore - loan`; the loan liquidity comes from the aToken and the subtraction panics or flips on a correct callback.
