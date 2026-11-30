# Official pallet-ismp-testsuite runs

Use this when a Hyperbridge pallet claim must be backed by an official `pallet-ismp-testsuite` PASS, not only a standalone mock runtime. A minimal harness is useful for fast iteration; it is not a substitute for the testsuite result.

## Build

- A sparse checkout of the main repo fails to load the workspace because `parachain/runtimes/gargantua` is missing. Use a full copy for the testsuite build, for example `/mnt/e/audit/hyperbridge-testsuite`.
- Install the protobuf compiler before the first build: `apt-get install -y protobuf-compiler`. `litep2p` fails with `Could not find protoc` otherwise.
- Build detached with a log and a done marker. A cold build on a 6 GB WSL with two jobs can take about an hour:

```bash
CARGO_BUILD_JOBS=2 cargo test -p pallet-ismp-testsuite --lib <test_filter> --no-run \
  > /mnt/e/audit/<name>-build.log 2>&1
```

- A done marker or `RC=0` is not proof of success. Check the log for `could not compile` and confirm the test binary exists before running it.
- A one-line test edit can trigger a long re-link. After `--no-run`, run the emitted binary directly for repeat runs:

```bash
./target/debug/deps/pallet_ismp_testsuite-<hash> <test_filter> --nocapture
```

## Test authoring

The testsuite crate exposes the SDK through the `polkadot-sdk` facade. Bare SDK crate imports can fail with E0433 even when other modules compile. Use the facade paths:

```rust
use polkadot_sdk::frame_support::{
    pallet_prelude::ValidateUnsigned,
    storage::{with_transaction, TransactionOutcome},
};
use polkadot_sdk::sp_runtime::transaction_validity::TransactionSource;
```

`with_transaction` expects a `Result`, so a rollback needs the error type spelled out:

```rust
TransactionOutcome::Rollback(Ok::<(), polkadot_sdk::sp_runtime::DispatchError>(()))
```

For balance assertions, compare the delta from a balance recorded before the action. The testsuite runtime can pre-fund the pallet account, so an absolute equality assertion fails even when the protocol path is correct.

For the state-coprocessor `handle_unsigned` path, allowlist the test app key so validation reaches the bandwidth gate:

```rust
pallet_bandwidth::Allowlist::<Test>::insert(
    SOURCE_CHAIN,
    pallet_bandwidth::AppKey::truncate_from(vec![0xAB; 20]),
    (),
);
```

## Executed results

- HFT refund lock: `should_fail_to_refund_after_chain_removed` gives `1 passed; 0 failed; 182 filtered out` (`E:/audit/hft-official-test.log`).
- State-coprocessor validation overlay: `validate_unsigned_writes_are_rolled_back_with_the_validation_overlay` gives `1 passed; 0 failed; 183 filtered out` (`E:/audit/validate-unsigned-test.log`).

The state-coprocessor test asserts that `IntermediateLeaves` grows inside the validation overlay, then returns to its previous count after rollback, and that `NumberOfLeaves` does not change. `Mmr::push` writes an on-chain buffer, not offchain storage, so transaction validation leaves no persistent leaf. This is a negative result: do not report it as a finding.

## Pitfalls

- When mirroring a test edit between the testsuite checkout and the repo copy, anchor the insertion on the next unique assertion variable, not on the `send` call. The HFT test file has several `send` sites, and a generic anchor lands in the wrong test.
- Do not claim an official testsuite PASS from a minimal mock runtime. Name the harness and the exact test count in the report.
- The filtered result count changes as tests are added. Quote the count from the run being reported, not a count copied from an earlier run.
- Keep the test-only edit separate from production code and record the final test filter and binary path.
