# near-workspaces harness (NEAR)

Use when the repo ships integration tests under `contracts/*/tests/workspace_env` or you need to exercise the contract on a local sandbox.

## Sandbox

Create a 4 CPU / 8GB cloud sandbox with the `sbx` CLI, install the C toolchain and OpenSSL headers from the image's package manager, install Rust at the repo's `rust-toolchain` version through rustup (download the installer, verify it, then run it), add the `wasm32-unknown-unknown` target, and fetch the repo at the pinned commit.

## near-sandbox file-descriptor limit

`near-workspaces` downloads `near-sandbox` into `target/debug/build/near-sandbox-utils-*/out/.near/near-sandbox-<ver>/near-sandbox`. In a container the hard `nofile` limit is often 4096 and the binary refuses to start:

```
couldn't set the file descriptor limit to (65535, 65535), current limit = (1024, 4096)
```

The test process must inherit a hard limit of 65535. Start it from a root shell that raises the limit first (`ulimit -Hn 65535`) and then runs the test, or run the same test in WSL as root where the hard limit is already high. Point `NEAR_SANDBOX_BIN_PATH` at the downloaded binary.

## Build fixtures

Most repos need mock contracts in `res/`:

```bash
make build
cargo +1.79.0 test -p <pkg> --test <test> --no-run
```

The tests load the repo's `res/` fixtures; missing files show as `No such file or directory` before any transaction.

## Test recipe

1. Run the repo's own integration tests first (`liquidation`, `pyth`, `basic`, `upgrade`, ...). A passing baseline distinguishes environment problems from audit findings.
2. Add a fuzz test in the same `tests/` directory, reusing `workspace_env` helpers (`deploy_mock_ft`, `deploy_burrowland_with_price_oracle`, `supply_to_collateral`, `borrow_and_withdraw`, `deposit_repay`, `liquidate`).
3. Deterministic RNG: LCG, but take high bits (`(next() >> 33) % max`); low bits of an LCG have a very short cycle and can produce the same action every step.
4. Invariants that catch real accounting bugs:
   - per-account, per-token share snapshot before and after each action;
   - only the acting account's shares may change (`assert_only_actor_changed`);
   - protocol-held shares (total minus all user shares) must stay constant across supply/borrow/repay/withdraw;
   - user supply/borrow shares must never exceed total shares;
   - price-shock liquidation: vary the oracle price over 10x down to 10x up and assert the same bounds after each attempt.
5. Count attempts and successes; a fuzz that silently rejects every action proves nothing.
6. Run the full suite (`cargo test -p <pkg> --tests`) and stop the sandbox when done (`sbx --cloud stop <name>`).

## Mainnet-state fork

Near-sdk serializes the whole contract into one `STATE` key, so a partial fork is impossible. Public and archival RPCs reject large contracts:

```
TOO_LARGE_CONTRACT_STATE
```

`view_state` with `prefix_base64=base64("STATE")` still rejects based on total contract size. A full fork needs a paid RPC with raised limits or a self-hosted archival node. `near-workspaces` spooning is only practical for small state (roughly the RPC response cap, tens of kB).
