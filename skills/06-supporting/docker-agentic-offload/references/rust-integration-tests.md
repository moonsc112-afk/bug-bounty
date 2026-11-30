# Full-flow Rust integration tests in a sandbox

Use when a claim needs the repository's own end-to-end test (bitcoind/regtest, full RPC flow), not a unit test.

## Feature flag first

- Full-flow tests are often behind `integration-tests`, which may imply `automation` (`integration-tests = ["automation"]`).
- A `cargo test --lib <name>` that reports `0 tests` usually means the test module is feature-gated. Read `core/Cargo.toml` `[features]` and `test/mod.rs`, then rerun with `--features integration-tests`.
- `cargo test -p <crate> --lib --features automation --no-run` is the cheap compile gate before the long run.

## bitcoind from release, not apt

A stripped Debian image often has no `bitcoind` package, while the harness spawns `bitcoind` from `PATH`. Download the release tarball from `bitcoincore.org`, extract it, copy the binary to `/home/agent/bin`, and export that directory before the test.

If the sandbox policy blocks `bitcoincore.org` but Docker Hub is reachable, pull `bitcoin/bitcoin:28.1` and extract the binary from the image instead of copying a Windows build:

```bash
cid=$(docker create --entrypoint /bin/true bitcoin/bitcoin:28.1)
docker cp $cid:/opt/bitcoin-28.1/bin/bitcoind /home/agent/bitcoind
docker rm $cid
chmod +x /home/agent/bitcoind
sudo cp /home/agent/bitcoind /usr/local/bin/bitcoind
```

The image path is `/opt/bitcoin-28.1/bin/bitcoind`, not `/usr/local/bin/bitcoind`; locate it with `docker run --rm --entrypoint sh bitcoin/bitcoin:28.1 -c 'which bitcoind'` before copying.

Network policy takes a resource list, not a sandbox-then-resource order:

```bash
sbx --cloud policy allow network --sandbox <id> bitcoincore.org:443,github.com:443
```

## Postgres for Clementine E2E

A missing database is reported as `DatabaseError(PoolTimedOut)`, not as a bridge failure. The default test config expects a local Postgres role and database named `clementine`:

```bash
sudo apt-get install -y postgresql
sudo pg_ctlcluster 16 main start
sudo -u postgres psql -c "CREATE USER clementine WITH PASSWORD 'clementine' CREATEDB;"
sudo -u postgres psql -c "CREATE DATABASE clementine OWNER clementine;"
pg_isready
```

If the role already exists, skip the create or use `DO`/`ALTER`; the test drops and recreates its per-test database, so the role needs `CREATEDB`. A `policy-rc.d denied execution of start` message during `apt-get install` is normal; start the cluster explicitly with `pg_ctlcluster`.

Some images install Postgres 17 binaries without creating `/etc/postgresql` or `pg_lsclusters`. In that case initialize a throwaway cluster as the exec user and give the socket a writable directory:

```bash
/usr/lib/postgresql/17/bin/initdb -D /home/agent/pgdata -U clementine -A trust
mkdir -p /home/agent/pgsock
HOME=/home/agent /usr/lib/postgresql/17/bin/pg_ctl -D /home/agent/pgdata \
  -o '-p 5432 -h 127.0.0.1 -k /home/agent/pgsock' -l /home/agent/pg.log start
/usr/lib/postgresql/17/bin/psql -h 127.0.0.1 -p 5432 -U clementine -d postgres -c 'CREATE DATABASE clementine;'
```

## Run detached

A single `execute_code` cell has a hard cap (about 300 seconds); a longer test is killed with the cell. Write a script file, run it with `setsid nohup script > log 2>&1 < /dev/null &`, put `echo $? > done` inside the script, and poll both the log and the marker.

When a nested `sbx --cloud exec <id> bash -c '...'` command contains inner single quotes, the quoting strips and `cd`/`cargo` become separate words. Base64-encode the whole script locally and decode it inside the sandbox:

```bash
echo <base64> | base64 -d > /home/agent/workspace/run.sh
chmod +x /home/agent/workspace/run.sh
setsid nohup /home/agent/workspace/run.sh > /home/agent/workspace/run.log 2>&1 < /dev/null &
```

The first run can generate a large cache (BitVM, SP1, proving keys). A happy-path first run can take roughly ten minutes; check that the process is CPU-bound and the log mtime is moving instead of calling it a hang.

When the launcher is the host tool with a roughly 300 second cap, start the `sbx --cloud exec` wrapper itself as a host background process and redirect the cargo output to a file inside the sandbox. Poll with a separate short exec:

```text
terminal(background=True): sbx --cloud exec <id> bash -lc 'cd <repo> && cargo test ... > /home/agent/test.log 2>&1'
exec <id>: tail -8 /home/agent/test.log; pgrep -af clementine_core
```

Do not depend on `nohup cargo ... &` started inside a one-shot cloud exec: that exec session can close and take the child with it. If the child is genuinely running, do not reissue the launch; if it disappeared, relaunch through the host-side background wrapper. WHY: the wrapper keeps the cloud stream open for the whole run, while the one-shot exec only guarantees the command's own lifetime.

A filtered name can match more than one test. `mock_citrea_run_truthful` also matched `test::manual_reimbursement::mock_citrea_run_truthful_manual_reimbursement`; read the `test ... ok` line to know which path ran, and use the full module path with `--exact` when you need the canonical case. Report the exact test name, not just the filter.

When `libgit2-sys` or another C dependency starts recompiling after a flag change, the environment is inconsistent with the existing artifacts. Keep `CARGO_PROFILE_DEV_DEBUG=0` and `RUSTFLAGS='-C debuginfo=0'` on every rebuild in the same target directory, or the target can exceed the disk before the test runs.

## Disk and runtime

A 30 GB sandbox can fill during the `integration-tests` build: the `target` directory alone reached 24 GB, and a later compile died with `No space left on device`. Before a batch, check `df -h /` and `du -sh target/debug/*`. Delete `target/debug/incremental` first; it is several GB, rebuilt automatically, and removing it does not invalidate the dependency artifacts. Do not reach for `cargo clean` unless a full rebuild is acceptable, and do not delete another campaign's workspace.

Keep the generated `core/bitvm_cache_*.bin` (about 1 GB). Regenerating it costs minutes per run. With the cache present, a happy path is roughly 4 minutes and a bad-path test under a minute on the medium shape; the first run can exceed 10 minutes. A log that stops moving while the process stays near 100% CPU is cache generation, not a hang.

## Canonical Clementine cases

Use the full module path with `--exact`; the substring filter also matches slower cases.

```bash
cargo test -p clementine-core --features automation,integration-tests \
  'test::deposit_and_withdraw_e2e::mock_citrea_run_truthful' --lib -- --exact --nocapture
cargo test -p clementine-core --features automation,integration-tests \
  'test::deposit_and_withdraw_e2e::mock_citrea_run_truthful_opt_payout' --lib -- --exact --nocapture
```

With a warm BitVM cache these ran in about 102 s and 85 s; the first run took about 10 minutes generating the cache. `mock_citrea_run_truthful_manual_reimbursement` is a different path and took about 643 s. `integration-tests` alone can list `0 tests` when the module also requires `automation`; pass both.

## Reorg tests need a Docker-capable sandbox

`test::reorg::reorg_on_deposit` and `test::reorg::reorg_on_cpfp_tx` start a Citrea e2e Docker container in addition to bitcoind. A Simular Box without a Docker daemon fails with `Framework not correctly initialized, result Ok(Err(Failed to connect to Docker`; that is an environment failure, not a code assertion. Use a fresh `shell` cloud sandbox that includes Docker, or a host with Docker:

```bash
sbx --cloud create --name <name> --cpus 4 --memory 8g shell
sbx --cloud exec <id> bash -lc 'docker info'
```

Run it with the same feature set and full path:

```bash
cargo test -p clementine-core --features automation,integration-tests \
  'test::reorg::reorg_on_deposit' --lib -- --exact --nocapture
```

Verified on a fresh 4 vCPU / 8 GiB / 30 GB sandbox: `reorg_on_deposit` 76.58 s. Run the rest of the reorg family in the same sandbox after the build is warm:

```bash
cargo test -p clementine-core --features automation,integration-tests \
  'test::reorg::reorg_on_cpfp_tx' --lib -- --exact --nocapture
cargo test -p clementine-core --features automation,integration-tests \
  'test::reorg::reorg_checks' --lib -- --exact --nocapture
```

Verified: `reorg_on_cpfp_tx` 80.36 s, `reorg_checks` 5.37 s. Remove the temporary sandbox with `sbx --cloud rm --force <id>` after collecting the log. A reused sandbox with unrelated project data and 1-2 GB free is not enough for the Clementine build plus the e2e image; do not delete another campaign's workspace to make room.

## Verified Clementine E2E matrix

Use this table to choose the cheapest environment and to avoid rerunning cases that already passed on the same commit.

| Test | Environment | Runtime |
| --- | --- | --- |
| `deposit_and_withdraw_e2e::mock_citrea_run_truthful` | Simular Box | about 102 s warm |
| `deposit_and_withdraw_e2e::mock_citrea_run_truthful_opt_payout` | Simular Box | about 85 s warm |
| `reorg::reorg_on_deposit` | Docker-capable sandbox | 76.58 s |
| `reorg::reorg_on_cpfp_tx` | Docker-capable sandbox | 80.36 s |
| `reorg::reorg_checks` | Docker-capable sandbox | 5.37 s |
| `full_flow::tests::test_operator_end_round` | Simular Box | 87.71 s |
| `full_flow::tests::test_simple_assert_flow` | Simular Box | 202.79 s |
| `full_flow::tests::test_operator_end_round_with_challenge` | Simular Box | 137.23 s |
| `full_flow::tests::test_unspent_kickoffs_with_state_machine` | Simular Box | 65.25 s |
| `state_manager` suite (3 tests) | Simular Box | 3.04 s |

The full-flow state cases do not start Docker despite sharing the `integration-tests` feature gate. A Simular Box with a warm target runs them without a Docker daemon. The two container-backed reorg cases need the Docker daemon because the harness starts a Citrea e2e container; `reorg_checks` is a fast helper check that can share the same sandbox.

## Ignored tests are not coverage

An `#[ignore]` result is not a pass. Run the test once with `-- --ignored --nocapture` and classify the failure before reporting. A panic in a test helper such as `test/common/tx_utils.rs` is a harness gap, not a production finding; keep it out of the pass count and say it was ignored upstream. Only a failure that reaches production code is a candidate finding.

`full_flow::tests::test_bad_path_3` is marked `#[ignore = "Disprove is not ready"]`. With `--ignored` it panics at `send_tx_with_type` (`test/common/tx_utils.rs:359`) because that checkout passes `all_txs` for `TxType::WatchtowerChallenge`, while `all_txs` comes from the operator's `internal_create_signed_txs` and does not contain the verifier-created challenge. The working `run_bad_path_2` creates it with `internal_create_watchtower_challenge` and sends the raw tx instead. This is an unfinished-test fixture bug, not a protocol bug.

## What the test proves

- Confirm the test calls the target path, not just startup. A deposit happy path should drive aggregator -> verifier gRPC -> `deposit_sign` and `deposit_finalize`.
- The repository's full-flow test may use a mock Citrea client. State that it covers the bridge plus bitcoind, not a real rollup node; do not upgrade the claim to a Citrea e2e without running one.
- Record the exact command, feature set, commit, runtime, and whether bitcoind was real or mocked.
