# Clementine watchtower, challenge, and disprove

Use when the bridge core has been reviewed and the next question is whether the watchtower safety net actually constrains the operator's BitVM proof.

## Map

- `core/src/builder/transaction/challenge.rs`: challenge, challenge timeout, OperatorChallengeAck, OperatorChallengeNack, Disprove txhandlers.
- `core/src/states/kickoff.rs`: ack/timeout/disprove state machine and readiness checks.
- `core/src/operator.rs`: operator builds `wt_contexts`, runs `prove_bridge_circuit`, and sends asserts.
- `core/src/verifier.rs`: verifier reconstructs ack preimages and additional disprove witnesses.
- `circuits-lib/src/bridge_circuit/mod.rs`: `verify_watchtower_challenges`, `total_work_and_watchtower_flags`, `bridge_circuit` total-work gate.
- `bridge-circuit-host/src/structs.rs`: `get_wt_inputs`, `get_wt_input`, `BridgeCircuitHostParams::new_with_wt_tx`.
- `sp1-bitvm/src/additional_disprove.rs`: script that checks the operator's committed mask against ack preimages.

## Challenge transaction layout

For `watchtower_challenge_bytes = 144`, `create_watchtower_challenge_txhandler` emits:

- 2 P2TR outputs, 32 bytes each
- 1 OP_RETURN output, 80 bytes: remaining 64 proof bytes plus 16-byte total work

The loop is `while current_idx + 80 < total`; with 144 that is two P2TR outputs, not three or four. `total_work_and_watchtower_flags` accepts exactly this shape or a single 144-byte OP_RETURN. Recompute the loop before reporting a layout mismatch.

`total_work` is big-endian from `work_conversion`, so lexicographic sort is numeric. `work_only` deliberately keeps the lower 128 bits. The bridge circuit compares `hcp.chain_state.total_work[16..32]` against the max, so do not report truncation or byte-order as a bug.

## What the circuit actually proves

`verify_watchtower_challenges` checks, per supplied watchtower input:

- the input spends a kickoff output at `start + watchtower_idx * 2`
- the prevout script is P2TR and its key equals the tweaked watchtower pubkey
- the witness is one 64- or 65-byte BIP340 signature
- the signature is valid for the challenge tx and the chosen sighash type

On success it sets the corresponding bit in `challenge_sending_watchtowers` and passes the outputs to `total_work_and_watchtower_flags`. The circuit verifies the highest valid work-only Groth16 proof and rejects the bridge proof unless the HCP work is strictly greater. `additional_disprove` checks the operator's signed mask and ack preimages for bits that are set.

## High-value seam: supplied watchtower inputs are not complete

Treat this as a seam to prove, not a confirmed finding.

`bridge-circuit-host/src/structs.rs` builds `watchtower_inputs` only from `watchtower_contexts`; there is no comparison against `all_tweaked_watchtower_pubkeys`. `core/src/operator.rs` supplies `wt_contexts` from its own `watchtower_challenges` map. `circuits-lib/src/bridge_circuit/mod.rs` derives `max_total_work` only from those supplied inputs. `core/src/states/kickoff.rs` records a challenge and an ack but never forces the challenge into the proof. `additional_disprove` only checks preimages for mask bits that are set, so an operator that acknowledges a challenge but sets its mask bit to 0 is not caught by the preimage check.

Question to answer with a PoC: can an operator omit a valid watchtower challenge, sign a mask with that bit clear, and still produce a bridge proof whose HCP work exceeds the reduced `max_total_work`? If yes, the watchtower work bound is bypassed and an operator could prove a payout on a lower-work chain.

## Test plan

1. Start from the existing `total_work_and_watchtower_flags_setup` one-input fixture. Assert the before mask is non-zero, clear `watchtower_inputs`, call again, and assert the mask is all zero with no panic. This proves the circuit accepts an omitted challenge; it does not prove a numeric work drop because the fixture's Groth16 proof has work zero.
2. To prove a numeric drop, add a second valid challenge with a non-zero work proof, remove one input, and compare `max_total_work`. Do not fabricate the second witness; the existing fixture only signs watchtower index 1.
3. Build the full `BridgeCircuitHostParams` with a real HCP and payout SPV. If the circuit still verifies with the challenge removed, the seam is reachable.
4. Check the Citrea bridge verifier and the on-chain `Disprove` script for any independent completeness check. Do not assume the Solidity system bridge checks BitVM watchtower inputs; it does not verify the BitVM proof.
5. Only report after an end-to-end proof or an explicit program ruling. Label the candidate as unsubmitted until then.

## Verified unit PoC

Add this test beside the existing `total_work_and_watchtower_flags` tests in `circuits-lib/src/bridge_circuit/mod.rs`:

```rust
#[test]
fn poc_omitting_watchtower_inputs_drops_protection() {
    let (mut input, _) = total_work_and_watchtower_flags_setup();
    let (_, before_mask) =
        total_work_and_watchtower_flags(&input, &REGTEST_WORK_ONLY_PROGRAM_KEY);
    assert_ne!(*before_mask, [0u8; 20]);

    input.watchtower_inputs.clear();
    let (after_work, after_mask) =
        total_work_and_watchtower_flags(&input, &REGTEST_WORK_ONLY_PROGRAM_KEY);

    assert_eq!(*after_mask, [0u8; 20]);
    assert_eq!(*after_work, [0u8; 16]);
}
```

Run with `cargo test -p circuits-lib poc_omitting_watchtower_inputs_drops_protection -- --nocapture`. Verified result: `1 passed; 0 failed; 81 filtered out; finished in 7.16s`. The wider filter `test_total_work_and_watchtower_flags` passed 11 tests.

Patch beside an existing test with a small unique anchor. Anchoring on a line that contains the old function body renames/removes that test; run the wider filter afterward to catch duplicate or missing names.

Build note: the `circuits-lib` workspace resolves `citrea-sov-rollup-interface` from the `citrea` git tag. If Cargo cannot fetch that tag, clone the exact tag with `git clone --depth 1 --branch v0.7.3-rc.5 …` and point the workspace dependency at the local `crates/sovereign-sdk/rollup-interface` path. Use the exact tag, not a newer local checkout: `sha2` resolves differently and fails version selection. Restore `Cargo.toml` after the test so the audit copy stays clean.

## Verified end-to-end mock PoC

The `bridge-circuit-host` fixtures make the seam much cheaper to prove than the old test plan suggested. Do not invent a second watchtower signature; use the existing multi-watchtower fixtures and clear the whole supplied list.

- `bch_params_varying_total_works_first_two_valid.bin`: before clearing, `total_work_and_watchtower_flags` returns work 582; after `input.watchtower_inputs.clear()` it returns 0 with an all-zero mask. This is the numeric drop with a real valid work proof.
- `bch_params_varying_total_works_insufficient_total_work.bin`: the existing `test_insufficient_total_work` rejects the payout while the challenge is present. A new test that clones the params, clears `watchtower_inputs`, and calls `execute_bridge(&params)` gets a successful journal. Calling `prove_bridge_circuit(params, Backend::Mock)` on the same cleared params also succeeds, in about 124 seconds.

Add the tests in `bridge-circuit-host/src/bridge_circuit_host.rs` under `#[cfg(feature = "use-test-vk")]`, and run:

```bash
cargo test -p bridge-circuit-host --features use-test-vk \
  poc_valid_watchtower_work_drops_when_omitted -- --nocapture
cargo test -p bridge-circuit-host --features use-test-vk \
  poc_low_work_payout_accepted_without_watchtower -- --nocapture
```

This proves the semantic bypass end to end at the circuit-host level, but the proof is still `Backend::Mock`; label it that way in any report.

## Non-mock proof blocker

The public `bch_params_*` fixtures cannot produce a non-mock bridge proof. They are Regtest fixtures with 291 blocks, `lcp.verification_mode == SkipForTesting`, and an HCP receipt that is a mock. A `Backend::Cpu` probe fails before proving with `Header chain receipt verification failed` at `bridge-circuit-host/src/bridge_circuit_host.rs:61`.

The fixture stores only 291 block hashes in `block_hashes_mmr`, not the 291 headers. Headers cannot be reconstructed from hashes. Do not spend time provisioning a larger CPU/RAM sandbox, `Backend::Cpu`, or `Backend::Network` from these fixtures; the blocker is missing real HCP/LCP receipts, not compute.

To obtain a non-mock proof, rerun the ignored `bridge_circuit_test_data` E2E generator with Citrea, bitcoind, and a real prover, or capture the original headers and LCP from that environment. That is a separate heavy workflow. The live Citrea bridge predeploy `0x3100...0002` only exposes the deposit bridge and does not verify BitVM, so a contract call cannot substitute for this.

## E2E header capture and fixture reproducibility

The public `bch_params_*` fixture is a snapshot from one regtest run. Regtest block hashes are not deterministic, so a fresh E2E run will not produce the same headers or `hcp best` hash. Do not try to patch the old fixture with headers from a new run; generate the fixture, headers, and HCP receipt in the same run, or start from an early-dump chain and build a new fixture.

Useful runner facts:

- Run the test binary from `core/`, not the workspace root. `ensure_test_certificates` executes `cd .. && ./scripts/generate_certs.sh`; from the workspace root that becomes `/home/agent/workspace` and fails with `./scripts/generate_certs.sh: not found`.
- Start Postgres before the test: user, password, and database `clementine` on `127.0.0.1:5432`. `DatabaseError(PoolTimedOut)` at `setup_utils.rs:309` means the database is absent, not that the bridge failed.
- Build with `cargo test -p clementine-core --features automation,integration-tests,testing --no-run`. The `testing` feature is what enables `use-test-vk`; without it, `SP1_PROVER=mock` panics with `Mock does not match the programs`.
- Run the generator with `SP1_PROVER=mock` when only headers are needed. `SP1_PROVER=cpu` or `network` fails earlier with `NETWORK_PRIVATE_KEY` or mock-receipt errors unless the environment has real HCP/LCP proofs.
- An early dump hook after `start_citrea` and `set_genesis_above_lcp_start` can capture 291 headers in about 42 seconds. The full `disprove_tests_common_setup` path can run for more than an hour without finishing; do not block a review on it.
- Compare the last hash in the dumped TSV with the fixture's `hcp best`. A mismatch proves the fixture and the dump are from different chains; stop trying to make them match and either use the dump to build a new fixture or park the candidate.

## False-positive guards

- A challenge with a valid signature but malformed outputs sets the mask bit but contributes no work. That is a watchtower self-grief, not an operator bypass.
- `WatchtowerChallengeTimeout` spends both challenge and ack outputs only when no challenge tx spent the first output. A timeout after a real challenge is a double-spend and cannot be mined.
- `disprove_if_ready` waits for every ack UTXO. A missing ack is handled by `OperatorChallengeNack` and collateral burn, not by silently disproving.
- `additional_disprove` uses `[0u8; 20]` for an unrevealed preimage. It only matches an ack hash that is `HASH160(zeros)`, which an honest operator does not generate.
