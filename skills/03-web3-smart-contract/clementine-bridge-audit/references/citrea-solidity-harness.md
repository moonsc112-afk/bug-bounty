# Citrea EVM contract harness

Use when auditing Citrea system contracts or Citrea EVM tokens and gauges (xCTR, GaugeVotes, vaults).

## Source acquisition

- Explorer API: `https://explorer-api.mainnet.citrea.xyz/api/v2/smart-contracts/<address>` returns verified source, ABI, and additional files. Decode as UTF-8 with replacement; raw JSON can contain control characters that break a terminal JSON parse.
- Read `is_partially_verified` and `is_changed_bytecode` before trusting the source. Partial verification means the source may not match deployed bytecode; do not build a PoC on it without a bytecode or storage comparison.
- For proxies, read the implementation address from the proxy and fetch source for the implementation. The proxy itself is only a small delegate contract.

## Live deployment pin

For Citrea mainnet (chain id 4114, `https://rpc.mainnet.citrea.xyz`), the Bridge proxy is `0x3100000000000000000000000000000000000002` and the EIP-1967 implementation is `0x3200000000000000000000000000000000000002`, with admin `0x31ffffffffffffffffffffffffffffffffffffff`. Read the implementation slot `0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc` with `cast storage`; do not assume the proxy address holds the implementation.

Compile the package with its pinned `foundry.toml` (Bridge.sol uses via-ir and solc 0.8.30, `bytecode_hash = "none"`, `cbor_metadata = false`) and compare `forge inspect Bridge deployedBytecode` with `cast code <impl>` byte for byte. Exact equality is expected under those settings; a mismatch means wrong compiler settings, wrong commit, or a different implementation. Record the runtime size and keccak256, then read live getters (`operator`, `depositAmount`, `failedDepositVault`, `optimisticWithdrawAmountSats`, `getWithdrawalCount`) so the report cites the deployed configuration, not the repo defaults.

## Foundry harness

- Use the solc version pinned in the package `foundry.toml`; do not impose a global version. Read `evm_version` and optimizer runs from the same file. In the system-contract package the pinned compiler can be older than the newest release and still be correct.
- OpenZeppelin version mismatch is common: `openzeppelin-contracts` 4.9.6 contains `ERC1967Proxy.sol` and `ERC20/ERC20.sol`, while `openzeppelin-contracts-upgradeable` 5.0.2 only ships proxy utilities. Do not remap upgradeable to a path that does not exist; vendor the exact OZ files or use the 4.9.6 tree for proxy and ERC20 imports.
- A token with `ERC4626`-style accounting and a gauge should be tested with both unit cases and invariants. For xCTR the init tuple is `(CTR, gaugeVotes, owner, WEEK=7 days, MIN_EXIT=15 days, MAX_EXIT=90 days, 0, 5000, 5000)`; GaugeVotes setters are one-shot.
- Run the invariant suite with explicit runs and depth in `foundry.toml` when CLI flags are not accepted. A 256-run, depth-128 campaign gives 32768 calls; a green result closes only the properties actually encoded, not the whole contract.

## Predeploy bridge characterization tests

Use this recipe when testing system contracts that live at fixed predeploy addresses.

- Locate `foundry.toml` from the contract package directory, not the repository root. In this tree it sits several levels below the root, so a shallow `find` from the root returns nothing and looks like a missing Foundry setup. Run `forge test --match-path test/<file>.t.sol -vv` from the directory containing `foundry.toml`.
- To exercise a predeploy, `vm.etch` the target address with a harness deployment, `vm.store` the `Ownable` owner slot before calling any owner-only setter, and call `initialize` as the system caller. For the OZ v5 `Ownable` layout used here the owner slot is `0x9016d09d72d40fdae2fd8ceac6b6234c7706214fd39c1cd1e609a0528c199300`; confirm it against the OZ version before reusing. Initialize with the real deposit script bytes; a short placeholder prefix reverts with the script-length guard.
- Fund the actor again before every `vm.expectRevert` on a payable call. After the first successful call the actor balance is zero, so the second call reverts `OutOfFunds` before reaching the intended require.
- Use `abi.encodeWithSignature("EnforcedPause()")` for OpenZeppelin custom pause errors; a string expectation for the legacy message does not match.
- Record the exact command, commit, pass count, and the layer not covered. A test that proves value left the user and the UTXO key is consumed is a characterization result, not proof that no off-chain recovery path exists.

## Bridge.deposit witness fuzzing

- `deposit` computes the wtxId from the whole transaction, so mutating the witness normally fails inclusion before reaching the parser. To isolate witness parsing, recompute the wtxId, call `setBlockInfo(blockHash, wtxId, 0)` as `SYSTEM_CALLER`, and pass an empty proof. The zero-depth block makes `verifyInclusion` accept the exact wtxId and lets the signature and parser checks run.
- Constrain fuzz mutations to the signature item and the deposit-script item. The third witness item is the control block; `verifySigInTx` reads only its leaf-version byte, so a mutation there can pass and create a false positive.
- `testDepositAcceptsMutatedWitnessScriptItem` is a useful characterization test for that gap, but it is not a finding by itself. A real exploit also needs a valid Bitcoin block containing the mutated transaction, which consensus rejects; pair it with a regtest control-block PoC.
- `forge test --match-test` accepts a regex; quote the alternation. Full `BridgeTest` is fast enough locally (65 tests in about 0.2 seconds after compilation) and catches regressions that a filtered run misses.

## FeeVault and WCBTC9 recipient fuzzing

- `FeeVault` is abstract. Add fuzz and recipient tests to `test/FeeVault.t.sol`; the `BaseFeeVaultTest`, `L1FeeVaultTest`, and `PriorityFeeVaultTest` subclasses inherit them, so one edit runs across all three predeploys.
- Fuzz the amount/minWithdraw threshold and assert both branches: below minimum reverts and preserves the vault balance; at or above minimum pays the recipient and empties the vault.
- A reverting recipient makes `withdraw` revert with `Transfer failed` and preserves the balance. A recipient that reenters once with `minWithdraw = 0` receives only the first full amount; the reentrant call sees a zero balance.
- WCBTC9 sits at `0x3100000000000000000000000000000000000006` and uses `transfer` with a 2300-gas stipend. A receiver that tries to reenter hits `ReentrancySentryOOG`, the outer withdraw reverts, and the WCBTC balance is preserved. Use a mainnet-fork test for the deployed bytecode, then remove it if it depends on a live RPC.
- When funding a receiver contract for `doDeposit{value:...}`, `vm.deal(address(receiver), x)` does not spend the receiver's balance; the caller pays `msg.value`. Deal to the test contract instead, or assert the receiver's pre-existing balance separately.

## Pitfalls

- `forge lint` `reentrancy-events` warnings are lint output, not proof of an exploit. Confirm a state change and an external call order before claiming reentrancy.
- Slither against a Foundry repo can fail with `'clean' is not a Forge command` or a missing `out/build-info` file. Treat that as tooling failure, not a contract result, and fall back to manual review plus Foundry tests.
- A full `forge test` on system contracts can exceed the 300-second cell cap. Launch it detached with a log and done marker; see the `docker-agentic-offload` skill.
