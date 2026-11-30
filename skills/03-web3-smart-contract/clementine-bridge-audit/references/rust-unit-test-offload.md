# Offloading a Clementine Rust unit test

Use when the local `clementine-core-src` extraction has no `Cargo.toml` or `target/`, or when a full Clementine build is too heavy for the host.

## Working recipe

1. In a Linux sandbox with enough disk, clone `chainwayxyz/clementine` at the reviewed commit. A shallow clone is enough for a parser test.

2. Install Rust with rustup, then install the protobuf compiler (`protoc`) with the sandbox package manager. `protoc` is required by the `sp1-prover-types` build script; its absence looks like a project build failure.

```bash
source $HOME/.cargo/env
protoc --version
```

3. Test package name uses a hyphen, not the crate underscore:

```bash
cargo check  -p clementine-core --lib --tests
cargo test   -p clementine-core <test_name> --lib
```

4. On a small overlay, disable debug info before the first build. A full debug build can fill a 40 GB disk; the reduced build fits:

```bash
CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 \
RUSTFLAGS='-C debuginfo=0' cargo test -p clementine-core <test_name> --lib
```

If the build hits ENOSPC, remove only the generated `target/` (not the source), re-check free space, and retry with the reduced flags. `cargo check --lib --tests` first proves the test type-checks before paying for the link step.

## Parser negative test

Add a test to `core/src/rpc/parser/operator.rs` that constructs a 65-byte signature with trailing `0x82` (`SIGHASH_NONE|SIGHASH_ANYONECANPAY`) and asserts the parser rejects it with `tonic::Code::InvalidArgument` and a message containing `SinglePlusAnyoneCanPay`. The parser validates the sighash type before the outpoint, so `input_outpoint: None` is sufficient for the rejection path.

This is the missing negative case around the E2E helper: `generate_withdrawal_transaction_and_signature` signs only `TapSighashType::SinglePlusAnyoneCanPay`, so a green withdrawal suite does not prove rejection of unsafe types.

## Full-flow E2E in the same sandbox

E2E tests need more than the parser test: real `bitcoind` on `PATH`, Postgres role/database `clementine`, and the `automation` plus `integration-tests` features. `DatabaseError(PoolTimedOut)` means Postgres is missing.

Minimal setup in a Debian/Ubuntu sandbox:

```bash
# bitcoind from the official Linux release (apt may not have it)
curl -L -o /tmp/bitcoin.tar.gz \
  https://bitcoincore.org/bin/bitcoin-core-28.1/bitcoin-28.1-x86_64-linux-gnu.tar.gz
tar -xzf /tmp/bitcoin.tar.gz -C /tmp
sudo cp /tmp/bitcoin-28.1/bin/bitcoind /usr/local/bin/

# Postgres role/database expected by the test config
sudo apt-get install -y postgresql
sudo pg_ctlcluster 16 main start
sudo -u postgres psql -c "CREATE USER clementine WITH PASSWORD 'clementine' CREATEDB;"
sudo -u postgres psql -c "CREATE DATABASE clementine OWNER clementine;"
pg_isready
```

A `policy-rc.d denied execution of start` message from apt is normal; start the cluster explicitly.

```bash
cargo test -p clementine-core --features automation,integration-tests \
  'test::deposit_and_withdraw_e2e::mock_citrea_run_truthful' --lib -- --exact --nocapture
cargo test -p clementine-core --features automation,integration-tests \
  'test::deposit_and_withdraw_e2e::mock_citrea_run_truthful_opt_payout' --lib -- --exact --nocapture
```

Use the full module path with `--exact`: a substring filter also matches the slower manual-reimbursement test. With a warm BitVM cache the canonical path ran in about 102 seconds and optimistic payout in about 85 seconds; the first run took about 10 minutes generating the cache. See `docker-agentic-offload` `references/rust-integration-tests.md` for bitcoind/Postgres setup and detached-run patterns.

Additional warm-cache cases in the same binary:

```bash
cargo test -p clementine-core --features automation,integration-tests \
  'test::deposit_and_withdraw_e2e::mock_citrea_run_malicious' --lib -- --exact --nocapture
cargo test -p clementine-core --features automation,integration-tests \
  'test::deposit_and_withdraw_e2e::mock_citrea_run_malicious_after_exit' --lib -- --exact --nocapture
cargo test -p clementine-core --features automation,integration-tests \
  'test::full_flow::tests::test_happy_path_1' --lib -- --exact --nocapture
```

These ran in about 109 s, 98 s, and 91 s. The full-flow module needs both `automation` and `integration-tests`; the shortest exact path may be `test::full_flow::tests::<name>` even though the source file is `test/full_flow.rs`.

## Pitfalls

- Do not run `cargo test` before installing protoc; the error is `Could not find protoc` from a transitive build script, not parser code.
- Do not use `clementine_core` in `-p`; Cargo accepts the package hyphen name `clementine-core`.
- A successful `cargo check` can still be followed by a link-time ENOSPC. Free the generated target before changing the Rust source or blaming the test.
- Simular Box `starknet-os` is a valid fallback: wake it, use `box_shell` with `box: "starknet-os"`, and hibernate it when done. The box has git and network; install Rust and protoc inside it.
- When a filtered `cargo test` reports `0 tests` and `cargo test -- --list` would trigger a rebuild, list the built binary directly: `target/debug/deps/clementine_core-<hash> --list | grep <name>`. Copy the exact module path from that output and rerun with `--exact`; the binary already has the feature-gated tests.
