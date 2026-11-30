# Invariant checklist for DeFi audits

Distilled from a verified DVDF v4 PoC ladder. Each entry is a property to test, the path that usually breaks it, a Foundry proof shape, and the false positive that should stop a report. A failed property is a lead, not a finding: assert an asset delta, not only a revert.

| # | Surface | Invariant | Training pattern |
|---|---|---|---|
| 1 | ERC4626 / vault | A direct donation cannot give the donor a positive net position or mint zero shares to the victim | Unstoppable |
| 2 | Arbitrary external call | Every call target and payload is authorized for the caller, not only the target | Truster |
| 3 | Flash-loan accounting | Repayment is measured in the borrowed asset, not in a credited internal balance | Side Entrance |
| 4 | Trusted forwarder / meta-tx | `_msgSender()` is authenticated end to end; appended calldata is not identity | Naive Receiver |
| 5 | Merkle / bitmap claim | Each leaf is marked before or atomically with payment; duplicate claims cannot double-pay | The Rewarder |
| 6 | Spot and TWAP oracle | Price cannot be moved by a same-block trade or a short-window TWAP in a thin pool | Puppet, V2, V3 |
| 7 | Governance voting | Voting power is snapshotted before the proposal, not read at queue or execute time | Selfie |
| 8 | Timelock execution | Operation state is validated before the first external call; no self-admin, no delay 0 | Climber |
| 9 | Oracle reporter keys | Fewer than all reporters cannot move the median; key material is not in public artifacts | Compromised |
| 10 | Selector / calldata | Permission selector comes from the decoded action data, not a fixed calldata offset | ABI Smuggling |
| 11 | Initializer / setup delegatecall | The whole initializer is validated, not only its selector, and post-setup allowance, owner and module state match the invariant | Backdoor |

## 1. ERC4626 donation

Invariant: `totalAssets()` and `totalSupply()` move together under normal deposit and withdraw, and a direct token transfer cannot improve the donor's redemption value.

Break pattern: attacker transfers tokens directly to the vault before the victim deposits, pushing the share price so the victim gets zero shares. Test both orderings, donor first and victim first.

Foundry proof: deploy the real vault, donate `D`, deposit `A` as the victim, then compute the attacker's withdrawable assets minus `D + A`. With OZ 5.x virtual offsets the attacker can end up with about half the vault, so assert the net PnL, not zero shares alone. Zero victim shares without attacker profit is griefing.

False positive: OZ 5.x `_decimalsOffset` or a seeded supply floor can make the attack unprofitable. A revert on the victim deposit is not a loss.

## 2. Arbitrary external call

Invariant: the caller may invoke only the selector and target pair it is authorized for, and user-supplied data cannot make the contract approve or transfer its own assets.

Break pattern: `target.functionCall(data)` where `data` is user-controlled and the target is a token the contract holds. A zero-value flash loan plus `approve(attacker, max)` plus `transferFrom` drains the pool.

Foundry proof: call the entry point with `data = abi.encodeWithSignature("approve(address,uint256)", attacker, type(uint256).max)`, then call `transferFrom(pool, attacker, balance)`. Assert the attacker balance.

False positive: a selector allowlist plus a full-calldata hash plus a target allowlist closes it. A target-only allowlist does not.

## 3. Flash-loan accounting

Invariant: a loan is repaid only with the loan asset, and a deposit or internal credit made during the callback cannot satisfy the repayment check.

Break pattern: `flashLoan` records `balanceBefore`, transfers the loan, calls `onFlashLoan`, then checks `address(this).balance >= balanceBefore`. The callback deposits the borrowed amount back, which increases the balance, and the attacker keeps the credit. A later `withdraw` takes the pool.

Foundry proof: borrow the whole pool, in the callback call `deposit()` with the borrowed amount, then call `withdraw()` as the attacker. Assert the pool balance is zero and the attacker holds the funds.

False positive: repayment measured as a `balanceOf` delta in the loan asset is safe. A credited internal balance is not the same asset.

## 4. Trusted forwarder and meta-transactions

Invariant: `_msgSender()` returns an address authenticated by a signature over the full request, and appending a claimed sender to calldata does not change identity.

Break pattern: a forwarder builds `payload = abi.encodePacked(request.data, request.from)` and a `multicall` delegatecalls each payload. A function that trusts the last 20 bytes as the sender sees the appended address, so the attacker can make the forwarder call `withdraw` on behalf of the victim.

Foundry proof: build a `Request`, sign the EIP-712 digest with the victim key, call `execute`, then call `multicall` with `withdraw` calldata ending in the victim address. Assert the victim's balance is drained and the attacker nonce stays within the challenge limit.

False positive: `_msgSender()` that recovers the signer from the request hash and rejects appended bytes is safe. Appending alone is the bug.

## 5. Merkle and bitmap claims

Invariant: each leaf is marked claimed before or atomically with the transfer, so a duplicate claim in the same transaction cannot pay twice.

Break pattern: the claim loop transfers first and sets the bitmap after the loop. Calling `claim` N times in one transaction pays N times, and the bitmap write at the end marks only one claim.

Foundry proof: loop the same claim in a single transaction, then assert `totalPaid > entitlement` and the bitmap has one bit set. If the bitmap is set per claim, the second call must revert.

False positive: a per-leaf nullifier written before the transfer, or a cumulative-claim accumulator, is safe. A bitmap set after the loop is not.

## 6. Spot and TWAP oracle

Invariant: the price used for collateral, borrow capacity or liquidation cannot be moved enough within one transaction to make the attack profitable.

Break pattern: pricing from `getReserves`, `slot0`, or `balanceOf(pair)` in the same block. Dump the collateral token into the pool, crash the price, borrow the maximum, then repay the flash loan. A short TWAP in a thin pool is the same attack with a delay: dump, `skip` the window, borrow.

Foundry proof: record the pool reserves and the borrow quote before the dump, dump the token, and assert the new borrow capacity. For a TWAP, `skip()` the exact window and assert the manipulated quote is still accepted. Compare the manipulation cost with the extracted value.

False positive: a Chainlink feed with staleness and confidence checks plus a deep TWAP fallback is safe. A 10-minute TWAP in a pool with less than the borrow size is not.

## 7. Governance snapshot

Invariant: voting power is read from a snapshot taken before the proposal, not from the current balance at queue or execute time.

Break pattern: `queueAction` calls `getVotes(msg.sender)` live. Flash-loan the governance token, delegate to the attacker, queue an emergency action, repay the loan, wait out the delay, and execute. The delay only postpones execution; it does not cancel the queued action.

Foundry proof: flash-loan the whole supply, `delegate`, `queueAction(target, value, data)`, approve repayment, `skip(delay)`, `executeAction(id)`. Assert the target action ran and the token moved.

False positive: `getPastVotes` at a block before the proposal, or a snapshot checkpoint, is safe. A live `getVotes` read is not.

## 8. Timelock execution order

Invariant: the operation state is validated before the first external call, the timelock has no admin role over itself that can be used in the same batch, and the delay cannot become zero.

Break pattern: `execute` loops through `target.functionCallWithValue` first and checks `getOperationState(id)` after the loop. A single batch can grant the attacker the proposer role, call `updateDelay(0)`, upgrade a UUPS proxy to an attacker implementation, and self-schedule. The post-loop check then sees a ready operation. The attacker implementation must implement `proxiableUUID()`; inherit `UUPSUpgradeable` and override `_authorizeUpgrade` with an empty body.

Foundry proof: build a four-call batch: `grantRole(PROPOSER_ROLE, attacker)`, `updateDelay(0)`, `upgradeToAndCall(pwned, sweepAll)`, and `attacker.scheduleSelf()` that rebuilds the same arrays and calls `schedule`. Assert the sweep moved the vault balance and the operation is marked executed.

False positive: a state check before the loop, no self-admin role, a minimum delay greater than zero, and an upgrade path that goes through the timelock are safe.

## 9. Oracle reporter keys

Invariant: fewer than all reporters cannot move the median in the attacker's favor, and key material is not present in public artifacts.

Break pattern: a 3-reporter median with two leaked keys. When both controlled prices are below the fixed one, the median is the higher of the two; when both are above, it is the lower. A hex dump in a README can contain base64 of the keys; decode hex, then base64, then derive the addresses with `vm.addr`.

Foundry proof: assert the derived addresses match the reporter set, post a low price with both keys, buy the asset, post a high price above the current balance, sell, send the proceeds to the recovery address, and restore the reported price so the final median check passes.

False positive: a threshold signature, an all-reporter consensus, or a time-weighted update is safe. Two of three is not a threshold.

## 10. Selector and calldata offset

Invariant: the selector used for authorization is the selector that is actually executed, and both come from the same decoded bytes.

Break pattern: `calldataload(4 + 32 * 3)` reads a fixed calldata offset, while the dynamic `bytes` argument is decoded from a caller-controlled offset. Shift the offset to `0x80`, put the allowed selector at byte 100, and put the privileged selector at byte 164. The permission check passes on the decoy and `functionCall` executes the real call.

Foundry proof: build the raw calldata with `abi.encodePacked`: `execute` selector, target, offset `0x80`, 32 bytes of padding, the allowed selector, 28 bytes of padding, a length word, then `sweepFunds(recovery, token)`. Call the vault with `.call` and assert the token balance moved to recovery.

False positive: `bytes4(actionData)` after decoding, or a permission hash over the full calldata, is safe. A fixed-offset selector read is not.

## 11. Initializer delegatecall

Invariant: a factory or registry validates the entire initializer, not only the 4-byte selector, and the wallet's post-setup allowance, owner and module state are what the registry assumes.

Break pattern: `Safe.setup` accepts `to` and `data` and delegatecalls `to` after setting owners. A malicious module calls `token.approve(attacker, max)` in the wallet's context. The registry checks only the selector, threshold, owner count, beneficiary and fallback manager, then pays the wallet; the attacker pulls the payout with `transferFrom`.

Foundry proof: deploy the malicious module in `setUp`. A contract under construction has no code, and `setupModules` requires `isContract(to)`, so a module created inside the attacker constructor reverts `GS002`. For each beneficiary, call `createProxyWithCallback` with `to=module`, `data=approveTokens(token, attacker)`, then `transferFrom(proxy, attacker, 10e18)`. Run the loop from the attacker constructor so `vm.getNonce(player)` stays 1. Assert the recovery balance is the full 40e18 and every beneficiary's wallet is registered.

False positive: setup that rejects a nonzero `to`, validates the full initializer, or checks allowance and modules after setup is safe. A selector-only check is not.

## How to use

1. Pick the rows that match the target surface. Do not run all eleven on a token with no vault or governance.
2. For each row, write the invariant as a Foundry assertion and a negative control that should fail when the guard is removed.
3. Quote the `[PASS]` line and the trace delta in the report. A green test with no asset movement proves access, not loss.
4. Record each row as verified negative, open, or confirmed. Do not promote a row because an adjacent condition passed.
