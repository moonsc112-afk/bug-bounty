# Known issues and leads

Program facts are read live from the HackenProof API. The audit facts below come from the two SRL reports in `audits/`.

## Program facts

- HackenProof program: `hyperbridge-protocol`.
- Rewards: Critical 7k-10k USD, High 3k-3.5k, Medium 500-700, Low 0.
- Scope: `polytope-labs/hyperbridge` and `polytope-labs/solidity-merkle-trees`.
- Submission fee: $5 per report, deducted from the HackenProof balance. Top up via Dashboard > Payments. The fee is refunded as balance cashback when the report is valid or a duplicate. Low pays $0. DoS/availability is not a paid impact class; a consensus halt or config lock is not worth submitting on its own.
- Eligibility: first reporter, report within 24 hours of discovery, runnable PoC, submission only through HackenProof, no external disclosure. The 24-hour clock is a real disqualifier even when the PoC is valid.
- Paid impact classes: loss of funds, unauthorized transaction, transaction manipulation, logic attacks. The public `#1187` precedent shows a latent multi-state-machine issue can still be graded Medium.
- Low pays nothing, so only Medium or higher is worth harness time.

## Audit findings that must not be re-reported

- S4-4 Duplicate leaf indices bypass Merkle multi-proof verification. Critical, Mitigated.
- S3-2 Same-chain partial fills over-release repeated input escrow. High, Mitigated.
- S3-3 Ethereum MPT verifier rejects inline child references. High, Mitigated.
- S3-6 Odd Ethereum leaf handling can alias different keys. High, Mitigated.
- S2-5 Empty trie handling compares raw nodes to empty-root hash. Medium, Mitigated.
- S2-12 Fee-on-transfer tokens can over-credit escrow accounting. Medium, Mitigated.
- S2-13 Predispatch flow harvests pre-existing balances. Medium, Risk accepted, issue #13. This is the shared `CallDispatcher` residual-balance harvest. Do not report it or the close `order.output.call` variant without triage confirmation.
- S2-14 Excess user native tokens become stuck in the gateway. Medium, Mitigated. Covers `placeOrder` and `fillOrder` native overpayment only.
- S2-15 Same-chain partial fills prematurely finalize output legs. Medium, Mitigated.
- S1-7 MerklePatricia conflates absence with empty values. Low, Mitigated.
- S1-9 Updating params can permanently brick gateway. Low, Mitigated.
- S1-11 Universal MMR root forgery via empty leaves. Low, Mitigated.
- S1-16 Single-leaf shortcut. Low, Mitigated.
- ISMP baseline: transfer failure high fixed; host config DoS medium fixed; missing zero-address checks low fixed; several info/gas items fixed or risk accepted.

## Confirmed negative ledger

- `CallDispatcher` residual harvest PoC: `evm/tests/foundry/DispatcherResidualPoC.t.sol`, local log `E:/audit/hyperbridge/dispatcher-poc.log`. Matches S2-13, not eligible.
- Current-code S2-13 reproduction: `evm/tests/foundry/IntentGatewayPredispatchHarvestPoC.sol`, log `E:/audit/hyperbridge/predispatch-harvest.log`. `[PASS] testPredispatchHarvestsDispatcherBalance() (gas: 247179)`: seeds 1,000 USDC on the dispatcher, places a 1 USDC predispatch bait, sweeps 1,001 USDC, credits 1,000 USDC to the attacker commitment, then cancels. Same accepted S2-13 root cause, not a new report.
- IntentGateway invariant campaign: `evm/tests/foundry/IntentGatewayInvariantTest.sol`, log `E:/audit/hyperbridge/intent-invariant.log`. Smoke result `[PASS] invariantHandler() (runs: 10, calls: 300, reverts: 0)` after constructor-only token configuration and `try/catch` for expected invalid shapes. No under-collateralization or double-finalization found.
- `EvmHost.dispatch` native overpayment PoC: `evm/tests/foundry/EvmHostOverpayPoC.t.sol`, local log `E:/audit/hyperbridge/evmhost-overpay-poc.log`. Excess native is refunded by the router to the host, and `receive()` comments call it dust collection. Weak, likely intended behaviour.
- `order.output.call` can touch orphan dispatcher balances after a full fill. Same root cause as S2-13, duplicate risk.

## Public known issues that must not be re-reported

### HandlerV2 timeout proof is not bound to `request.dest` (issue #1187, MEDIUM latent)

Public report: `https://github.com/polytope-labs/hyperbridge/issues/1187`, created 2026-08-30, closed 2026-09-01. It contains the exact finding:

> MEDIUM: HandlerV2 timeouts do not bind proof height to `request.dest`

It covers both `handlePostRequestTimeouts` and `handleGetRequestTimeouts` at `evm/src/core/HandlerV2.sol:254-321`, and compares against the missing Rust check at `modules/ismp/core/src/handlers/timeout.rs:65`:

```rust
if dest_chain != timeout_proof.height.id.state_id && !allow_proxy {
    Err(Error::RequestProxyProhibited { meta: post.into() })?;
}
```

The issue assesses it as latent: exploitable only once a second state machine is allowlisted. Live `hostParams()` on Ethereum, Arbitrum, Base and Optimism all return `stateMachines = [3367]` and `hyperbridge = POLKADOT-3367`, so the PoC's two-state-machine setup cannot run in today's production config. Do not submit this as a new finding, and do not submit a `handleGetRequestTimeouts` variant either. It is not first-reporter material.

PoCs kept for reference: `evm/tests/foundry/HandlerTimeoutDestPoC.t.sol` (passes, gas 184566) and `evm/tests/foundry/HandlerTimeoutDoubleSpendPoC.t.sol` (passes, gas 422294). Logs: `E:/audit/hyperbridge/handler-timeout-poc.log` and `E:/audit/hyperbridge/handler-double-spend-poc.log`.

Live bytecode at `HOST 0x620128E2B19193d6Bd244a3AC8D3bBa0541B19c3` and `HANDLER_V2 0x2a18AB35DEa43474882E05A661e2F20fe89c0535` matches commit `e18c70b` after stripping the 51-byte CBOR metadata on all four chains. EvmHost stripped keccak `0x24dbf71d3b80dfd9a8aeba370d67b2e5975451c02d38a6b6f2f0ef6ab882d2fe`; HandlerV2 `0xfdf819b7d5111561d4cee4c567b3a8823fbebfaa92d38038f6c7a6cc425fe006`. Both are direct contracts, no EIP-1967 proxy slot. The code is live but the config keeps the bug latent.

The same issue also contains a public HIGH on routed-fee double payout (shared fee pot) and several MEDIUMs. Treat all of them as disclosed and ineligible.

### Routed-fee double payout (issue #1187, HIGH, source still unfixed)

Public report `#1187` claims a HIGH: on the routed path, `ProxyModule::on_accept` re-dispatches the identical request with a zero fee (`parachain/runtimes/nexus/src/ismp.rs:388-393`), Hyperbridge `accumulate` credits the original fee and marks `claimed` (`modules/pallets/relayer/src/accumulate.rs:58-63`, `:150-161`), and `timeout.rs:107-111` deletes the request commitment and receipt without checking `claimed`. The EVM timeout proof then becomes provable and refunds the same fee again.

Verified in source at commit `e18c70b` and on `main` on 2026-11-29: all three components are still present, so the HIGH is source-level unfixed. Live Hyperbridge runtime was not independently verified. It remains public and ineligible for submission.

## Open leads

### Removed state machines stay trusted (new, PoC passes)

PoC: `evm/tests/foundry/HostStateMachineRemovalPoC.t.sol`, log `E:/audit/hyperbridge/host-removal-poc.log`. Two tests pass: `testRemovedStateMachineStillAcceptsCommitments` (gas 181462) and `testRemovalByReplacementWithSingleMachine` (gas 3965921). The second starts from the live shape `[3367]`, replaces it with `[999]`, then shows 3367 still accepts a commitment. No second real state machine is required; a non-empty replacement array is enough.

`EvmHost.updateHostParamsInternal` only adds ids to `_latestStateMachineHeight` and never clears ids removed from `params.stateMachines` (`EvmHost.sol:638-644`). `HandlerV2.handleConsensus` checks only `latestStateMachineHeight != 0` (`HandlerV2.sol:156-163`), not the current allowlist. A state machine removed by governance therefore still accepts consensus proofs and commitments. Candidate Medium, but governance-dependent; confirm whether the program treats privileged-action logic as in scope before writing it up.

Live hosts currently have `stateMachines = [3367]` on Ethereum, Arbitrum, Optimism, Base, BSC, Gnosis, Soneium, Polygon, and Polkadot Hub. `updateHostParams` rejects an empty array, but accepts a non-empty replacement such as `[999]`; that removes 3367 from the allowlist while the stale height stays non-zero. Treat this as latent governance-only, not live attacker-triggered.

`TestnetHost.sol:51-56` only resets ids that are still in the new array, so it does not implement removal either.

### Consensus client rotation can brick the host (new, PoC passes, governance-only)

PoC: `evm/tests/foundry/ConsensusClientSwapPoC.t.sol`, log `E:/audit/hyperbridge/consensus-swap-poc.log`. Two tests pass: `testClientSwapBricksHost` (gas 91698) and `testSwitchBackRecoversIfOldClientStillExists` (gas 134376).

`EvmHost.updateHostParamsInternal` rotates `consensusClient` without resetting `_consensusState` (`EvmHost.sol:627-636`). `setConsensusState` is one-shot unless `_consensusState` is empty (`EvmHost.sol:762-780`), and `TestnetHost` is the only variant that lifts that guard. If the new client cannot verify the old state, `handleConsensus` reverts until governance switches back to the old client. Permanent only if the old client is unavailable. Deployment-dependent: `OwnableHandler` (PR #1450, deployed on Ethereum, Arbitrum, Base, BSC, Polygon) lets its owner call `setConsensusState(host, state)` and reset the Hyperbridge height, so mitigated there. Optimism, Gnosis, and Soneium still use base `HandlerV2` (`0x2a18AB35DEa43474882E05A661e2F20fe89c0535`); Ethereum, Arbitrum, Base, BSC, Polygon, and Polkadot Hub use `OwnableHandler`. Report 2 is a Low candidate on the three legacy hosts only. Do not submit as High or for hosts with `OwnableHandler`.

### Governance safety report draft

Draft: `C:/Users/TUF-GAMING/Documents/hyperbridge-governance-safety-report.md`. It combines three governance-gated findings: removed-state-machine (Medium, currently unreachable on single-state-machine hosts), consensus-client rotation (Low/Medium), and HFT pending-refund lock (Medium). Foundry PoCs pass for the first two, and the HFT PoC passes in both the minimal harness and the official `pallet-ismp-testsuite`. Do not submit as High; all require hostManager/governance.

Attacker-triggered receipt review was negative. Checked: EVM `handleGetResponses` omits Rust's `request.dest` and `request.height` checks but that is the router proof model, not a bug; `dispatchIncoming` no-code skip is griefing only; stale-height timeouts are blocked by delivery-before-timeout ordering; MMR bounds are enforced; `IntentGatewayV2.onGetResponse` can only be triggered by a gateway-originated GET; `BandwidthManager.purchase` tier prices are 50/100/250/1000 USD and no truncation gives extra bandwidth.

### Hyper-fungible-token refunds break after config changes (new, official testsuite and minimal harness pass)

`send` escrows or burns before dispatch (`modules/pallets/hyper-fungible-token/src/lib.rs:257-290`). `on_timeout` resolves the asset through `ContractToAsset::get(dest, &to)` (`module.rs:236-237`). `update_token` removes `ContractToAsset` and `Precisions` for removed chains, and both `register_token` and `update_token` can replace a token contract and delete the old reverse mapping (`lib.rs:357-367`, `lib.rs:407-420`). A pending transfer whose chain or contract mapping is removed before timeout cannot refund: `UnknownContractOnTimeout`. Native escrow stays in `pallet_account`; non-native is already burned. Governance/config only, candidate Medium.

PoC executed in a minimal mock runtime at `E:/audit/hft-poc`: `1 passed; 0 failed`. The same test passes in the official `pallet-ismp-testsuite`: `1 passed; 0 failed; 182 filtered out` (log `E:/audit/hft-official-test.log`). The testsuite assertion must compare the pallet account delta, not an absolute balance, because the test runtime pre-funds that account. The full testsuite build needs `protoc` (`apt-get install protobuf-compiler`) and about an hour with two jobs on a 6 GB WSL.

Also checked `intents-coprocessor`: `place_bid` allows offchain bid spam up to 1MB per bid but `MaxBidsPerFiller` bounds it; `add_deployment` ignores dispatch errors; `update_params` with empty `destination_fees` does not clear existing EVM fees; HFT `on_accept` runs under `handle_unsigned` `#[frame_support::transactional]`, so a failed optional runtime call reverts the mint, no double mint; decimals above 38 can overflow the conversion, governance-only.

### Submission pack

The active package contains Reports 3 and 4 only: `C:/Users/TUF-GAMING/Documents/hyperbridge-submission-pack-3-4.md`, plus `hyperbridge-report3-submit.md`, `hyperbridge-report4-submit.md`, and `hackenproof-form-fields-3-4.md` in the same directory. Submit Report 3 first, then Report 4. Report 1 and Report 2 are excluded. Report 4 stands on the second-allowlisted-state-machine path; the stale-removal variant is supporting evidence only and does not depend on submitting Report 1. Keep the latent and governance caveats. Duplicate check found no exact GitHub issue, PR, or SRL finding for Reports 3 and 4. Related but different audit findings: S1-9 IntentGatewayV2 params brick, ISMP 6.16/6.17 host config lock. Public issue #1187 covers timeout proof binding and routed-fee double payout only. Form details are in `references/hackenproof-submission.md`.

### State-coprocessor validate_unsigned residual is closed

The `validate_unsigned` path in `pallet-state-coprocessor` runs `handle_get_requests` through to dispatch, but all writes are on-chain storage and the transaction validation overlay discards them. Test `validate_unsigned_writes_are_rolled_back_with_the_validation_overlay` passes in the official testsuite: `IntermediateLeaves` grows inside the overlay and returns to the pre-call count after rollback; `NumberOfLeaves` is unchanged. `Mmr::push` writes an on-chain buffer, not offchain storage. Treat this as a negative result, not a finding. Recipe: `references/official-testsuite.md`.

### HandlerV2 source binding drains BandwidthManager (PoC passes, latent)

`evm/src/core/HandlerV2.sol:190-209` selects the state root from `request.proof.height` and checks `request.dest`, but never checks `request.source == request.proof.height.stateMachineId`. Rust `modules/ismp/core/src/handlers/request.rs:81` rejects this mismatch with `RequestProxyProhibited`.

PoC: `evm/tests/foundry/SourceBindingBandwidthDrainPoC.t.sol` passes two tests: `testSpoofedSourceDrainsBandwidthManager` (gas 231328) and `testStaleRemovedMachineStillDrainsBandwidth` (gas 555719). The first uses `stateMachines = [1,2]`, a request with `source = EVM-1` proven against state machine 2, and a `Withdraw` body. The second removes state machine 2 first, proves the removed id still has a non-zero latest height, then drains. `BandwidthManager.onAccept` (`evm/src/apps/BandwidthManager.sol:208-228`) has no relayer gate, so it transfers its token balance to the attacker. Single-leaf MMR proof: `overlayRoot = request.hash()`, empty multiproof, `leafCount = 1`.

Live Ethereum fork tests in `evm/tests/foundry/SourceBindingLiveForkPoC.t.sol` pass both `testLiveHostDrainAfterAddingSecondStateMachine` (gas 357014) and `testLiveHostDrainAfterRemovingSecondStateMachine` (gas 363204) against the deployed host at block 26520725. They read the live `HostParams`, call the live `OwnableHostManager` through its owner, add or remove state machine 2, store a commitment as the live handler, and drain the live 100 USDC `BandwidthManager` balance. The owner transaction is simulated, so the finding remains latent. The Ethereum hostManager owner is a Gnosis Safe v1.4.1 at `0x08BcC96ceC579Ce2eDb34E5C5d790e4A40c3e224`, threshold 2 of 2, with both owners as EOAs. Legacy Optimism, Gnosis, and Soneium use base `HostManager`; its admin relayer is the EOA `0xD15007f5fF5c8c5cCc77339A03a3EA60d1Ece854`, so adding a state machine there requires a governance `SetHostParam` delivered by that relayer.

A GET-response variant, `SourceBindingGetResponsePoC.t.sol`, passes `testSpoofedGetResponseReachesApp` (gas 315513), but it reaches only a mock app. Every live `onGetResponse` consumer found has a relayer gate, so the variant is evidence of the primitive, not a live finding.

Live reachability is negative: mainnet hosts have `stateMachines = [3367]`; reachable testnet hosts have `[4009]`. The path needs a second allowlisted state machine or a removed state machine whose trust was not cleared. The removal issue is separate and excluded from the active Reports 3 and 4 package. Live manager balances at test time were 100 USDC on Ethereum and 50 USDT on BSC; testnet manager balance was 0. `BandwidthManager` is the only live app with an unguarded source; `HostManager`, `ExtrinsicIntents`, `BridgeToken` and `SimplexPaymaster` gate the relayer. No app with a larger balance and the same unguarded path was found. Treat this as a Medium latent candidate, not a live drain. Do not merge with `#1187` or with Report 1.

### Remaining smaller surfaces
- `dispatchTimeOut` refunds `meta.fee` to `meta.sender` after the app callback. A payer contract that reverts on feeToken receipt can block timeout; fee only, likely Low.
- Destination with `extcodesize == 0` returns silently without a receipt. Later delivery after deployment is possible. Check whether any app treats silence as final.
- `HandlerV2.batchCall` is a permissionless self-delegatecall batcher. Each handler entry point still verifies its own proof, so it does not add privilege by itself.

## Compile note

Hyperbridge uses `via-ir` and solc 0.8.30. A cold 29-file test compile takes about 250-350 seconds. Run detached with a log and `echo RC=$? > done`, then poll; do not run it in a 300-second cell.
