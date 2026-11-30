# Cross-chain settlement failure harness

Use when a repo has a two-deployment end-to-end base (hub on one centrifuge id, spoke on another) and settlement callbacks travel through an adapter and `Gateway`. The goal is to prove three things, not to find a bug by inspection:

1. A failure in the middle of a multi-leg settlement is atomic.
2. The failed message is recorded and retryable by anyone.
3. A failed message does not block a sibling message in the same batch.

A related case, a settlement starved of gas, uses the same shape.

## Base setup

- Extend the repo's two-deployment flow base, for example `EndToEndFlows` in `test/integration/EndToEnd.t.sol`. Call the base `_configurePool(false)` for cross-chain, then `_configurePrices(...)`, then deploy the vault through the repo's helper so the spoke registry, router, order book and fee manager are wired exactly as production.
- If `setUp` fails with `vm.getCode: no matching artifact found`, build the extra profile the deployer reads (`FOUNDRY_PROFILE=ir forge build --skip test --skip script`) before running the suite. See the parent skill.
- Drive the happy path once (deposit, claim, redeem) before injecting failures. A harness that cannot settle a clean request proves nothing about a failed one.

## Failure injection and retry

Inject the failure with a selector scoped to one leg:

```solidity
vm.mockCallRevert(
    address(vault),
    abi.encodeWithSelector(IVaultDepositCallbacks.issueShares.selector),
    bytes("injected settlement failure")
);
```

Then fulfill through the repo's normal manager path. The outer fulfill transaction SUCCEEDS because `Gateway.handle` wraps `processor.handle` in `excessivelySafeCall` and records a `FailMessage`. Do not assert that the outer call reverts.

Assert all of these:

- `gateway.failedMessages(remoteId, keccak256(message)) == 1`.
- The vault's pending request is unchanged.
- No claimable amount opened.
- The escrow balance is unchanged, proving the earlier legs rolled back.
- The hub order was consumed, so a second fulfill is not the recovery path; a retry is.

Recover with a stranger address:

```solidity
vm.clearMockedCalls();
vm.prank(address(0xBEEF));
gateway.retry(remoteId, message);
```

Assert the failure count is zero, the pending request is cleared, and the claim opens.

## Capturing the exact message

`LocalAdapter.lastReceivedPayload()` stores the payload after the 2-byte session prefix is stripped, which is exactly what `Gateway.handle` and `gateway.retry` use.

- Single-message settlement: `keccak256(lastReceivedPayload())` is the message hash.
- Batched settlement: `lastReceivedPayload()` is the WHOLE batch. `keccak256(batch)` is not a message hash and `gateway.retry` will reject it. Slice each message out by its own length:

```solidity
bytes memory batch = poolAdapterHToS.lastReceivedPayload();
uint16 firstLength = s.gateway.processor().messageLength(batch);
bytes memory failedMessage = batch.slice(firstLength, batch.length - firstLength);
```

Order the batch so the message under test is LAST, otherwise `lastReceivedPayload` points at a sibling and the failure assertion reads zero. For a two-message batch, the first slice is the first message and the remainder is the second.

## Batch isolation

Two vaults, two orders, one `FeeRequestManager.multicall`:

```solidity
bytes[] memory calls = new bytes[](2);
calls[0] = abi.encodeCall(FeeRequestManager.fulfill, (poolId, scId, assetId, goodId, true, amount, extraGas, refund));
calls[1] = abi.encodeCall(FeeRequestManager.fulfill, (poolId, scId, assetId, badId, true, amount, extraGas, refund));
vm.prank(fundManager);
feeRequestManager.multicall{value: gas * 2}(calls);
```

Give the bad vault a settlement observer that reverts, and the good vault a zero observer. Put the bad one last. Assert the good vault's claim opened, the bad vault's pending is intact, and the sliced second message has one recorded failure. Then unblock the observer and retry the bad message.

## Gas starvation

Use a settlement observer with a toggle that burns gas and then reverts:

```solidity
function onSettle(address, uint256, bool, Settlement calldata) external view {
    if (blockSettlement) revert("blocked");
    if (burn) {
        uint256 i;
        while (gasleft() > 2000) { unchecked { i++; } }
        revert("burned");
    }
}
```

A burn that RETURNS instead of reverting can leave enough gas for the outer call and look successful. Burn, then revert. Assert the failure is recorded, reset the toggle, and retry from a stranger.

## Multi-adapter cases

Treat this as a messaging-core test, not a vault test. Start from the repo's own adapter failover suite rather than the two-deployment end-to-end base: `Hub.setAdapters` sends the remote update over the OLD session, and the destination rejects a fresh second session against its current set in the end-to-end harness. A reverting adapter vetoes the whole outbound fan-out by design; a silent adapter only loses one delivery. Neither is a vault finding.

## Dedup before writing the result

Search the engagement's statements file for every keyword of the observed failure: `settlement callback`, `revert`, `insufficient liquidity`, `instant`, `cash`, `retry`, `gas`. Quote the statement id and level.

Typical decisive-known blockers in a vault that reserves payout at settlement time:

- Payout reservation counts the holding total, which includes pending deposit cash. A new deposit can be consumed before the redeem settlement reserves it.
- Cash for an async redemption counts as available balance until the settlement callback reserves it, so instant redeemers can take it first.
- A settlement hook that reverts stops that action by design.
- A message that runs short of gas fails on the spoke and is retried with more gas.

These make the failure a known liveness delay, not a payable finding. Record the verdict as verified negative and keep the harness as the evidence.

## Pitfalls

- `Gateway.handle` catches processor reverts. The fulfill transaction succeeds even when the settlement fails; asserting an outer revert gives a false red.
- The hub order is consumed on the failed settlement. Retry the message, do not fulfill again.
- `lastReceivedPayload` is the last send, not the failed message. In a batch it is the entire batch.
- A selector-only `vm.mockCallRevert` matches any arguments. If the same selector appears on another leg, scope the mock or the wrong leg fails.
- A gas-burning observer must revert after burning; returning can leave the callback with enough gas to succeed.
- `vm.prank` is one-shot. Wrap two consecutive calls in `startPrank`/`stopPrank`.
- The `ir` profile artifact is a build prerequisite, not a target defect. State it as a limitation when the bundle lacks it.

## Live deployment checks (repo vs deployed)

A repo mirror can be ahead of, or behind, the deployed contracts. Before treating a mismatch as a finding, read the deployed source and compare the exact structs and digest helpers.

1. Verified source, Sourcify v2:

```bash
curl -s "https://sourcify.dev/server/v2/contract/$CHAIN_ID/$ADDR?fields=all" -o src.json
# check creationMatch/runtimeMatch == "match"; sources[path].content is the source
```

2. If Sourcify has no record, use the explorer's legacy Blockscout API and scan `AdditionalSources`:

```bash
curl -s "https://<explorer>/api?module=contract&action=getsourcecode&address=$ADDR"
```

3. Compare the deployed struct and hash helper against the repo builder. A builder that commits to `dataHash` and a deployed depository that hashes `keccak256(suppliedData)` are incompatible: the extra struct field shifts ABI decoding, so routed calls revert or fail signature verification. That is a liveness bug, not arbitrary-calldata execution. Do not file it as fund loss without a value-moving path.

## Dynamic mapping keys from indexed event topics

When a registry is keyed by a dynamic type (`mapping(string => mapping(bytes => address))`), probing the getter with the wrong byte width returns zero and looks like "not registered".

- For an event declared as `PayloadBuilderSet(string indexed chainId, bytes indexed depository, address builder)`, `topic1 == keccak256(bytes(chainId))` and `topic2 == keccak256(depository)`.
- Fetch logs from the deployment block (binary-search `eth_getCode` to find it if the explorer has no API), then brute candidate encodings against `topic2`: big-endian and little-endian for lengths 1 to 32, plus ASCII. Compare `keccak256(candidate)` in Python or with `cast keccak`.
- The registry key may be a width the SDK never shows you, for example a 16-byte big-endian account index while the local test used the 8-byte `abi.encodePacked(uint64)` form. Once found, verify with the getter: `cast call $REGISTRY "payloadBuilders(string,bytes)(address)" "$CHAIN" $KEY`.

## Permissionless entrypoint probes on a fork

Reading a `whenNotPaused` guard is not proof that a live call succeeds. Probe the deployed entrypoint:

```solidity
vm.createSelectFork(RPC, BLOCK);
vm.prank(ATTACKER);
try target.entrypoint(params) returns (bytes32 h) { console.logBytes32(h); }
catch (bytes memory b) { console.logBytes(b); }
```

- Empty revert bytes usually mean a high-level call to an address with no code, not a logic revert. Example: a hub `_burn` calls `IERC20View(erc20Views[id]).emitTransferEvent(...)`; if the token was never minted, `erc20Views[id] == 0` and the burn reverts with no data. Mint or pick a token with supply before concluding the path is blocked.
- Decode the payload in the same test (`abi.decode(payload, (uint8, TransferStruct))`) and log every field the report will cite: amount, fee, source account, destination, asset id. Also log the fee the builder reports versus the fee the payload actually carries; the mismatch is the finding, not the decode.
- If the on-chain call succeeds but an off-chain signer must sign the stored hash, add a second test with the smallest non-zero principal a normal user could hold. A signer policy that rejects zero does not close the bug, and the dust variant keeps the finding alive against that policy.

## Packed-key derivation: constrain before claiming a collision

`abi.encodePacked(string chainId, bytes currency)` is ambiguous in general: `("ab", "c")` and `("a", "bc")` produce the same bytes. Before calling it a finding, enumerate the reachable universe:

- Live chain slugs come from the program API or the registry, not from the fuzzer.
- Currency length is fixed per VM (20 EVM, 32 Solana/Bitcoin/TON, 16 for some app-chain VMs, 4 or 20 for others).
- A collision needs one slug to be a prefix of another with a length delta equal to the currency-length delta. Check the actual list for such pairs; if none exist, the packed encoding is a code smell, not a payable bug.
- The same test applies to `generateAddress(string, bytes)` used for spender or fee-payer aliases. Whitelisted chain ids and enforced account lengths usually close it; state the constraint explicitly in the report.
