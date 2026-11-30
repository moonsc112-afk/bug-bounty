# Citrea node: DA, system transactions, STF, block rules

Use when the scope includes the `chainwayxyz/citrea` node and the bridge core has already been exhausted. These are protocol-liveness and state-transition surfaces, not the Solidity bridge.

## Map first

- `crates/bitcoin-da/src/verifier.rs`: header-chain and DA transaction verification.
- `crates/bitcoin-da/src/service.rs`: completeness-proof construction.
- `crates/citrea-stf/src/verifier.rs`: L1 hash reads used by the proof.
- `crates/l2-block-rule-enforcer/src/hooks.rs`: timestamp and max-block rules.
- `crates/evm/src/evm/executor.rs`: system transaction verification.
- `crates/evm/src/evm/handler.rs`: gas, L1 fee, and system-caller bypass.
- `crates/evm/src/evm/system_events.rs`: system transaction construction.

## DA verifier

Start with `verify_transactions` and the asymmetry between the two sides of the proof:

- `wtxids` and `completeness_proof` are built by the node's DA service from the same Bitcoin block (`extract_relevant_blobs_with_proof` and `extract_relevant_blobs` in `service.rs`); a normal block gives equal lengths. A mismatch requires an inconsistent DA/sequencer proof or corrupt local block data. Do not describe the panic as triggerable by an ordinary Bitcoin transaction.
- A length mismatch must return a validation error. `itertools::zip_eq` panics instead. The panic is real, but reachability needs a malformed proof, not just a prefix-matching wtxid. The production builder filters the same witness tree, so a real block with one, two, or an odd number of transactions produces equal lists. Prove a real-block trigger before calling it a full-node DoS.
- `witness_tree.depth()` must equal `coinbase_merkle_proof.len()`, otherwise internal witness nodes can be reinterpreted as leaves.
- The coinbase wtxid must be zero, the coinbase transaction must be a coinbase, and the witness commitment must match the header.
- Prefix filtering is on wtxid, not txid. A relevant transaction whose witness is missing is skipped; verify whether that is intended completeness or a liveness hole for the caller.

Then inspect `verify_header_chain_common`:

- Height must be exactly `latest + 1`. The subtraction can underflow for height zero; a malformed block should be rejected, not panic.
- Previous hash, bits, proof of work, and median-time-past must all be checked.
- Testnet has BIP94 epoch rules; do not apply mainnet difficulty logic to it.

## DA panic reachability

A `zip_eq` unit test with an artificially short `completeness_proof` proves the panic, not the reachability. Separate the two:

1. Build a regtest block with one coinbase-only block and one block with an odd transaction count.
2. For each block, read verbosity 2 and compare `wtxid.starts_with(prefix)` against the per-transaction completeness list. Run with the production 2-byte prefix and with a 1-byte prefix that actually matches a transaction. The counts match in every case because both sides filter the same block.
3. Run the Rust panic test with `cargo test -p bitcoin-da --lib --features native <test_name> -- --nocapture`. Default features omit `serde_json`, `get_idx_path`, `to_bytes`, and `service`; the lib-test build then fails with E0432, E0433, and E0599. `native` is the feature gate, not an optional optimization.
4. Treat the result as: panic confirmed at the function, no ordinary-block trigger. A DA or sequencer that supplies an inconsistent proof can still trigger it, but that is an operator/DA fault, not an unprivileged Bitcoin transaction.

On a fast Linux filesystem the `bitcoin-da` test build was about 14 minutes and several GB of `target/`; run it in a sandbox or WSL, not on the Windows host, and keep `CARGO_BUILD_JOBS` modest.

## EVM: EIP-7702 and precompiles

Before flagging the EIP-7702 path, check both the state-diff accounting and the code lookup:

- `crates/evm/src/evm/handler.rs` `calc_diff_size` derives authorities from the authorization list and only marks an account as changed when the final code equals `Bytecode::new_eip7702(delegated_to)`. It also marks `tx_caller`. Failed authorizations do not undercharge the L1 fee.
- A failed authorization on an authority that was already delegated to the same target can still be marked changed because the final code matches. This overcharges the sender's own L1 fee; it is not theft, not a payout finding, and should be recorded as a minor observation only.
- `crates/evm/src/evm/db.rs` `code_by_hash` rejects forged `0xef0100 || address` wrappers by checking the canonical bytecode. Existing `forged_eip7702_code_rejected_by_canonical_code_check` tests are the guard; do not report the cache path as injectable without a failing test.
- EIP-7702 activation follows the spec Tangerine gate. A test for activation before and after the fork is stronger than reading the spec enum.
- The only custom precompile is Schnorr BIP340 at `0x200`: exactly 128 input bytes, fixed 4600 gas, x-only pubkey plus 64-byte signature, `k256::schnorr`, returns 32-byte 1 or empty. The BIP340 vectors and negated-signature cases are already covered. Standard EVM precompiles come from revm; there is no Citrea override to review.

## System transactions

System transactions are built from `SYSTEM_SIGNER` with a zero signature and are not normal user transactions. `verify_system_tx` is the gate.

- It currently verifies only `BitcoinLightClient.setBlockInfo` through the short-header-proof provider. Every other selector returns `Ok(())`, with a TODO in the source.
- A malicious sequencer can therefore include any system-selector call. Check every `onlySystem` and `onlySystemOrOperator` function before calling it exploitable.
- `Bridge.deposit` still verifies the SPV proof and n-of-n signature, so arbitrary system calldata does not mint by itself.
- `Bridge.initialize` and `BitcoinLightClient.initializeBlockNumber` are one-shot. On a live chain they are already initialized; on a fresh deployment a malicious sequencer could front-run initialization, which is a deployment/genesis trust issue, not a current-funds drain.
- `Bridge.pause` is owner-or-operator. Compare the live operator to `SYSTEM_SIGNER`; if they differ, the system selector cannot pause.
- Treat any privileged function that trusts `SYSTEM_CALLER` and moves value or changes the light client as critical. A pure whitelist gap is defense-in-depth.

## Block rules and STF reads

- `l2-block-rule-enforcer/src/hooks.rs` uses `<` against the last timestamp, so equal timestamps pass even though the error is `TimestampShouldBeGreater`. This is a spec/implementation mismatch; no fund-loss path was found. Check whether equal timestamps affect any contract using L2 time before escalating.
- `citrea-stf/src/verifier.rs` computes `next_l1_height - 1`; if the height is zero, the proof path can panic. Use `checked_sub` and return an error.
- `state_roots.last().unwrap()` and other `unwrap` calls in proof code are denial-of-proof candidates; classify them as robustness, not payout.

## Triage

1. Prove whether the input is reachable by the sequencer, a user, or only a prover.
2. Separate loss of funds from network liveness. A panic in DA verification or a timestamp rule mismatch is not a Citrea payout under the current loss-of-funds gate.
3. For system-selector gaps, check the live privileged functions and the initialized state before writing a report. Do not claim arbitrary minting from the TODO alone.
4. Record the exact line and the missing check in the review, then move on if the impact table does not match.
