---
name: clementine-bridge-audit
description: "Use when auditing Clementine/Citrea bridge, CLI, or node."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Rust, Bitcoin, BitVM, Citrea, Clementine, Bounty, Audit]
---

# Clementine bridge audit

## When to use

Use for the Rust BitVM bridge in `chainwayxyz/clementine` and the Citrea system contracts in `chainwayxyz/citrea`. Also use for the in-scope `chainwayxyz/clementine-cli` wallet and release surface, and for the `chainwayxyz/citrea` node surfaces that feed the bridge: Bitcoin DA verification, system transactions, STF reads, and block-rule hooks. The program requires a runnable PoC and first-reporter discipline; review-only claims do not count.

## Procedure

1. Clone at the pinned commit and record `git rev-parse HEAD`, `rust-toolchain.toml`, and the audit PDFs. Do not audit a moving branch without a commit. For the system contracts, pin the live implementation too: read the EIP-1967 implementation slot behind the Bridge proxy, `cast code` the implementation, and require exact equality with `forge inspect Bridge deployedBytecode` before trusting a contract finding. Use the deployed-source-provenance reference in `evm-bounty-source-audit` for immutable and metadata masking.
2. Build and test Rust in a Docker sandbox on Linux, not on the Windows host. Follow `docker-agentic-offload` for lifecycle, PATH, and detached runs. For DB tests and the full flow use its `rust-db-tests.md` and `rust-integration-tests.md` reference files. If the local `clementine-core-src` extraction has no `Cargo.toml` or `target/`, clone `chainwayxyz/clementine` in the sandbox and run the crate-level test; the exact recipe, including the required protoc install and disk-saving flags, is in `references/rust-unit-test-offload.md`. For watchtower, challenge, and disprove work, a partial core extraction is not enough: clone the full repository, because `core/src/states/kickoff.rs`, `core/src/builder/transaction/challenge.rs`, `circuits-lib/src/bridge_circuit/mod.rs`, and `sp1-bitvm/src/additional_disprove.rs` may be absent from a subset. A verified fallback is Simular Box `starknet-os` (8 GB RAM, 40 GB disk); the same reference carries the Rust, bitcoind, and Postgres setup. For the Solidity system contracts, a local Foundry run is fine and much faster: run `forge test --match-path test/<file>.t.sol -vv` from the package directory that contains `foundry.toml`. Offload only when the full suite exceeds the tool timeout.
3. Start with `cargo test -p clementine-core --lib --no-run`, then the specific invariant. Feature gates are mandatory:
   - `--features automation` for `states`, `database::tx_sender`, `database::operator`.
   - `--features integration-tests` for `test/full_flow.rs`; it implies `automation`.
   A filtered run with `0 tests` means wrong feature, not absent test.
4. Prove the claim against the production sequence, not an invented one. For the deposit path, use the aggregator -> verifier gRPC flow or mirror `deposit_sign` then `deposit_finalize` exactly.
5. Report verified vs reviewed separately. A passing characterization test is not a finding unless the gap is reachable; state where state is saved or a tx is queued before calling it a bug.
6. Before writing a PoC, fetch the live program scope from `https://hackenproof.com/programs-api/programs/citrea-protocol-and-smart-contracts` and check each hypothesis against the impact table and the Resolution sections of the previous audit reports. Classify operator-downtime and privileged-role assumptions as out of scope or Low unless the code lets an unprivileged actor trigger them. Promote a hypothesis only when the program's impact wording matches the proven effect. A class already fixed in the current commit is closed, not a lead: read the Resolution text and grep the current code for the fix. Doing this before the PoC prevents a clean characterization test of an out-of-scope or already-fixed behaviour.

## Invariants worth a test

- Fee payer outpoint uniqueness: two `bumped_id`s aliasing the same `(txid, vout)` must not both insert. Test concurrent inserts against the unique index, not the in-memory map.
- Nonce session single use: `deposit_sign` removes the session, signs, and re-adds it; `deposit_finalize` gets it in place and pops the last two nonces. A second finalize must find no nonce. Test the in-place pop, not a remove.
- Deposit data guard: re-inserting the same deposit returns the same id; changing `evm_address` for the same outpoint is rejected.
- Kickoff snapshot: serialize `challenged` plus the watchtower matcher, restore, and assert both survive. Entry actions are skipped while restoring, so a flag without its matcher is representable; check save timing before claiming reachability.
- Round/kickoff ordering: `on_round_tx_exit` queues UnspentKickoff through `tx_sender` before `on_round_tx_entry` drops the previous round's matchers. The ordering is safe; the residual risk is tx-sender liveness, not a missing queue.
- Ack timeout: `WatchtowerChallengeTimeoutSent` is matched by the specific timeout txid. An arbitrary spend of the challenge UTXO cannot fake it.

For Citrea EVM contracts (system contracts, xCTR, GaugeVotes, vaults), use `references/citrea-solidity-harness.md` for source acquisition, Foundry settings, and lint/tooling pitfalls. For the operator reimbursement and presigning lifecycle, plus the code paths that can make an honest operator fail to get paid, use `references/reimbursement-presigning.md`. For operator collateral initialization, verifier `collateral_check`, round traversal and `passed_round_kickoffs_are_safe`, use `references/collateral-lifecycle.md`. For Bitcoin regtest PoCs that separate contract behavior from Bitcoin consensus behavior, use `references/bitcoin-regtest-pocs.md`. For watchtower challenge layout, work bounds, the ack/timeout/disprove state machine, and the supplied-watchtower-input completeness seam, use `references/watchtower-challenge-disprove.md`.

The scope also includes the client and node repositories. Use `references/citrea-cli-release-and-wallet.md` for `clementine-cli` config parity, wallet import binding, and release checksum verification. Use `references/citrea-node-da-system-tx.md` for `citrea` node DA verification, system transactions, STF reads, and block-rule hooks.

## Aggregator key and operator selection

- Withdrawal fan-out selects only configured operators whose keys were collected. A request with an empty operator list goes to all reachable operators; a non-empty list is intersected with the reachable set. Unknown keys are rejected only when every configured operator key is already known; otherwise they are silently dropped. This affects fan-out coverage, not payout destination, because the payout signature is `SinglePlusAnyoneCanPay` and commits output 0.
- Do not flag the absence of a per-withdrawal collateral check. Collateral usability is enforced on the deposit/operator-set side (`Verifier::is_deposit_valid`, operator setup, and `collateral_check`); `Operator::withdraw` only needs the deposit signatures, a profitable amount, and a valid user signature.
- Deposit key distribution binds each response to the selected operator x-only key, forwards the original deposit params unchanged, and lets the verifier validate membership, signatures, and collateral. Duplicate or missing operator keys make the deposit fail closed; a single unreachable operator aborts key collection rather than producing a partial set.
- The key cache only fills missing slots. A duplicate key resets every slot holding it before returning an error, so one operator cannot poison another operator's slot; a key rotation after the cache is complete is a liveness issue until the aggregator restarts, not an impersonation path.

## Full-flow E2E tests

The canonical Clementine E2E is feature-gated and needs a real `bitcoind` on `PATH` plus a Postgres role/database named `clementine`. `DatabaseError(PoolTimedOut)` means the DB is missing, not a bridge failure.

```bash
cargo test -p clementine-core --features automation,integration-tests \
  'test::deposit_and_withdraw_e2e::mock_citrea_run_truthful' --lib -- --exact --nocapture
cargo test -p clementine-core --features automation,integration-tests \
  'test::deposit_and_withdraw_e2e::mock_citrea_run_truthful_opt_payout' --lib -- --exact --nocapture
```

`integration-tests` alone can list `0 tests` when the module also requires `automation`. A substring filter such as `mock_citrea_run_truthful` also matches the slower `manual_reimbursement::mock_citrea_run_truthful_manual_reimbursement`; always use the full module path and `--exact`, and report the exact test name. With a warm BitVM cache the canonical path is about 100 seconds and optimistic payout about 85 seconds; the first run can take ten minutes while generating the cache. If the build fills the disk, remove only `target/` and rebuild with `CARGO_PROFILE_DEV_DEBUG=0` and `RUSTFLAGS='-C debuginfo=0'`.

The negative-path and full-flow cases use the same feature set and the full module path:

```bash
cargo test -p clementine-core --features automation,integration-tests \
  'test::deposit_and_withdraw_e2e::mock_citrea_run_malicious' --lib -- --exact --nocapture
cargo test -p clementine-core --features automation,integration-tests \
  'test::deposit_and_withdraw_e2e::mock_citrea_run_malicious_after_exit' --lib -- --exact --nocapture
cargo test -p clementine-core --features automation,integration-tests \
  'test::full_flow::tests::test_happy_path_1' --lib -- --exact --nocapture
```

With a warm cache these ran in about 109 s, 98 s, and 91 s. They cover malicious-operator handling and the BitVM happy-path flow that the canonical deposit/withdraw cases do not.

Reorg cases: `test::reorg::reorg_on_deposit` and `test::reorg::reorg_on_cpfp_tx` start a Citrea e2e Docker container, so a Simular Box without Docker fails with `Failed to connect to Docker`. `test::reorg::reorg_checks` is a fast helper check. Run the reorg family in the same fresh Docker-capable cloud sandbox to amortize the build, then remove the sandbox. Verified with `--features automation,integration-tests`: `reorg_on_deposit` 76.58 s, `reorg_on_cpfp_tx` 80.36 s, `reorg_checks` 5.37 s. The exact sandbox setup, bitcoind-from-image fallback, Postgres 17 initdb fallback, and cleanup are in `docker-agentic-offload`'s `rust-integration-tests.md`.

Full-flow state cases do not start Docker and run in the Simular Box after the same build: `test::full_flow::tests::test_operator_end_round` verified in 87.71 s and `test::full_flow::tests::test_simple_assert_flow` in 202.79 s. Use the full module path with `--exact`; a short filter can match a different case.

## Bridge.safeWithdraw BIP-341 checks

- For `SIGHASH_SINGLE|ANYONECANPAY`, BIP-341 still commits the current input outpoint, amount, scriptPubKey, and sequence. It omits `input_index` and the four prevout hash fields. Do not report the presence of outpoint, amount, scriptPubKey, or sequence as a bug, and do not report `input_index` as missing.
- `spentOutput` in `Bridge.safeWithdraw` is the 43-byte CTxOut: 8-byte amount plus 35-byte scriptPubKey. That is the BIP-341 amount and scriptPubKey pair, not an extra field.
- `SIGHASH_SINGLE` signs the output at the same index as the input. A payout tx with one input and one output is coherent; adding inputs after signing is only safe if they are appended after the signed input, because prepending shifts the input index and the corresponding SINGLE output.
- A 64-byte withdrawal signature parses as `TapSighashType::Default`. `parse_withdrawal_sig_params` rewrites Default to `SinglePlusAnyoneCanPay` for backward compatibility, but BIP-341 Default means SIGHASH_ALL, so only a signature actually created over the SinglePlus message with the type byte omitted passes. Do not report the rewrite itself as a sighash bypass.

## Mocking the RPC boundary

`Verifier.rpc` is a concrete `ExtendedBitcoinRpc`, and automation (`StateManager`, `HeaderChainProver`, `get_l1_status`) needs that concrete type. Do not replace it globally. Add a narrow `BitcoinRpc` trait, keep `rpc` for automation, add `rpc_client: Arc<dyn BitcoinRpc>`, and switch only the tested call sites. The full recipe, including the E0034 ambiguity fix, is in the `docker-agentic-offload` skill's `rust-db-tests.md` reference.

## Pitfalls

- `DepositData` equality ignores `nofn_xonly_pk` and sorts actor lists. Do not compare raw structs to prove a mismatch; compare the stored fields that matter.
- An empty `SecurityCouncil` serializes to `"0:"` but `FromStr` rejects it. Snapshot tests need a non-empty council with `threshold >= 1`.
- `deposit_finalize` does not remove the session; it pops nonces in place. A test that calls `remove_session_with_id` in the finalize step asserts the wrong mechanism.
- An `#[ignore]` test is not coverage. Run it once with `-- --ignored --nocapture`; if it panics in a test helper such as `test/common/tx_utils.rs`, report a harness gap and keep it out of the pass count, not a production finding.
- `BitcoinRpc` methods sharing names with `RpcApi` methods make `self.method(...)` ambiguous inside `extended_bitcoin_rpc.rs` (E0034). Use `RpcApi::method(self, ...)` at those call sites.
- `test_bad_path_3` is stale: it pulls `WatchtowerChallenge`, `OperatorChallengeAck`, and `MiniAssert` from `all_txs` (operator `internal_create_signed_txs`), but those come from verifier `internal_create_watchtower_challenge`, operator `internal_create_signed_txs`, and operator `internal_create_assert_commitment_txs` (copy `test_bad_path_2`). After fixing those, the verifier's `internal_create_signed_txs` still returns `has_disprove = false`; `Disprove` needs the full BitVM witness from `verify_additional_disprove_conditions`/the state machine, which the current test RPCs cannot supply. Completing it needs a test-only RPC or a real state-machine run, not another `send_tx_with_type`.
- Running `test_bad_path_3` through the state machine (`should_run_state_manager = true` plus `internal_handle_kickoff`) needs a working SP1 prover: `SP1_PROVER=mock` fails `create_actors` with `Mock does not match the programs; use mock with use-test-vk, or cpu/network without it`; `SP1_PROVER=cpu` reaches the challenge but `send_tx` times out at mini assert 19 on an 8GB sandbox, then the SP1 recursion worker panics `RecvError(())`; `network` needs `NETWORK_PRIVATE_KEY`. Treat completion as needing a test-only RPC with prepared witness data or a larger machine.
- A test-only `InternalCreateDisprove` RPC can feed prepared witness data into `Duty::VerifierDisprove` and bypass the state manager, but `test_bad_path_3` still cannot go green: under regtest params `get_g16_verifier_disprove_scripts()` returns 1 script while `verifier.rs` hardcodes `.try_into()` for 364 (`static bitvm_cache contains exactly 364 disprove scripts`). That hardcoded count is the real reason upstream ignores the test; more CPU/RAM or a cloud sandbox does not fix it. Before escalating an ignored-test failure to a larger machine, log the actual value at the failing assert; a test/prod hardcode is code-level and reproduces everywhere.
- The real-Citrea e2e is sensitive to the Clementine and `citrea-test` image pair. A mismatched pair fails with `Light client proof verification failed` (`core/src/citrea/lcp.rs`) or leaves HCP at height 0 until timeout. Record the source commit behind each image before running, and note that the harness checks gRPC status/HCP, not deposits.
- The full-flow test uses `MockCitreaClient` unless the harness starts a real Citrea node. Say so; do not claim a rollup e2e from a mock-client test.
- Do not publish or discuss Citrea findings, including resolved ones, outside the program. Report within the program's 24-hour window.
- Do not call an operator-offline withdrawal lock Critical until you prove no recovery exists inside the documented model. The documented withdrawal path has an operator-payout fallback, and the Rust core has payout checking plus manual reimbursement paths, so a contract-only view of a burned UTXO proves a lock, not permanent freezing. Reframe as a High finding only if an honest operator cannot reimburse because of a presigning or state-machine bug.
- Do not treat a passing Foundry characterization test as evidence that no off-chain recovery exists. State explicitly which layer the test covers and which layer remains unverified.
- A deposit path guarded by `onlySystemOrOperator`, with the recipient committed in the BTC deposit script, is not an unprivileged griefing vector. Check the existing Bridge tests for the recipient-revert route before treating it as new; the depositor can only fail their own deposit.
- Do not re-report a deposit-halt or nonce-mismatch class from an old audit without checking the current code. The fixes appear as a nonce decrement plus `continue` on a failed deposit, pending-block simulation, and a duplicate-deposit mempool rejection; if those are present, the class is closed.
- `Bridge.deposit` verifies only the leaf-version byte of the taproot control block; mutations in the Merkle path or parity byte can pass the contract when the wtxId is supplied through a zero-depth light-client root. Treat this as parser laxness, not a finding: Bitcoin consensus rejects the mutated control block and the light client only accepts a wtxId mined in a real block. Prove the distinction with a regtest control-block PoC before writing a report.
- To fuzz `Bridge.deposit` witness parsing, first recompute the wtxId after mutation, call `setBlockInfo(blockHash, wtxId, 0)` as `SYSTEM_CALLER`, and use an empty proof. This isolates parsing and signature checks from inclusion. Constrain mutations to the signature and deposit-script items; a byte inside the unused control block can produce a false positive because the contract ignores it.
- The E2E withdrawal helper signs only `TapSighashType::SinglePlusAnyoneCanPay`; a green withdrawal suite does not prove rejection of `SIGHASH_NONE` or `SIGHASH_NONE|ANYONECANPAY`. Add the parser negative test with a 65-byte signature ending `0x82` and assert `InvalidArgument` plus the `SinglePlusAnyoneCanPay` message; see `references/rust-unit-test-offload.md`.
- Before promoting a missing validation in a core Rust function, grep every RPC/CLI caller for a shared parser. `Operator::withdraw` does not itself require `TapSighashType::SinglePlusAnyoneCanPay`, but all reachable withdrawal paths call `parse_withdrawal_sig_params`, which rejects every other type at `rpc/parser/operator.rs:199-205`; the aggregator, operator RPC (public and internal), and verifier RPC all use it. Treat the function-level gap as defense-in-depth only. A Bitcoin-level `SIGHASH_NONE|ANYONECANPAY` output-redirect PoC is still useful to explain why the parser check matters, but it is not an operator-level exploit.

- When adding a test beside an existing test, anchor the patch on a small unique line or append at the end, never on a block that contains the old function body; that replaces the existing test. Re-run the full contract suite after adding so a silently removed test is caught.
- When a filtered `cargo test` reports `0 tests` and a full `cargo test -- --list` would trigger a costly rebuild, list the already-built test binary directly: `target/debug/deps/clementine_core-<hash> --list | grep <name>`. Use that output to copy the exact module path for `--exact`. WHY: the binary already contains the feature-gated tests, while `cargo test --list` can re-enter compilation and time out or fill the disk.
- The CLI's hardcoded network config is part of the protocol. Compare `aggregated_public_key`, `bridge_amount`, `optimistic_withdrawal_amount`, `user_takes_after`, `bridge_contract_address`, and chain id against live `Bridge.getAggregatedKey()`, `depositAmount()`, `optimisticWithdrawAmountSats()`, and `cast chain-id`. A wrong aggregate key or deposit amount makes every deposit unspendable; a wrong withdrawal amount produces signatures the contract rejects. Test both mainnet and testnet configs when the program exposes both.
- A wallet import can validate a mnemonic against the stored address while never checking that the encrypted private key derives the same address. Trace `load_key` as well as the import path. If the decrypted key is used without an address re-derivation, a swapped or crafted backup can make the CLI sign with an unrelated key. This is a loss-of-access or hardening finding unless the attacker can also spend the stored address.
- Citrea's published payout gate is loss of funds. A `zip_eq` panic, DA liveness gap, timestamp-rule mismatch, or system-selector defense-in-depth gap is a real availability or hardening issue but not a payout candidate. A normal Bitcoin block builds both DA lists from the same block and cannot trigger the `zip_eq` mismatch; the malformed proof must come from a dishonest DA/sequencer or corrupt local data. Record it separately and do not spend submission budget on it unless the program wording explicitly includes availability.
- Watchtower input completeness is a seam, not a payout finding by itself. `bridge-circuit-host` builds `watchtower_inputs` from the supplied contexts and does not compare the count with `all_tweaked_watchtower_pubkeys`; a `circuits-lib` test that clears the list proves the circuit accepts an omitted challenge, not that an operator can steal funds. A stronger mock PoC now exists: with `bch_params_varying_total_works_first_two_valid.bin`, clearing the list drops valid work from 582 to 0; with `bch_params_varying_total_works_insufficient_total_work.bin`, the payout is rejected while the challenge is present, but `execute_bridge` and `prove_bridge_circuit(..., Backend::Mock)` both succeed after the list is cleared. Treat that as a verified semantic bypass, not a production claim: the proof is mock, the fixture HCP is mock, and the LCP is `SkipForTesting`. Do not retry on a larger sandbox; `Backend::Cpu` fails before proving with `Header chain receipt verification failed`, and the fixture has only MMR hashes, not the headers needed to regenerate HCP. The concrete tests and blocker are in `references/watchtower-challenge-disprove.md`. Citrea also lists operator-dishonesty issues as Low, so a submission needs that classification resolved. A fresh E2E run cannot regenerate the old fixture: regtest block hashes differ, so capture headers in the same run that creates the fixture; the reference carries the test-cwd, Postgres, `testing` feature, and early-dump recipe.

## Reporting

Use Indonesian casual register, no em-dash. Give exact counts, command, feature set, commit, and what was not run. Keep the sandbox log and a done marker; stop the sandbox after collecting results.
