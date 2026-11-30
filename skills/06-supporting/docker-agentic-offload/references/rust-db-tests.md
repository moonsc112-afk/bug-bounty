# DB-backed and state-machine tests for audited Rust workspaces

Use when an audit claim needs an executable test against Postgres, a concurrent DB writer, or a serialized state machine.

## Postgres in a sandbox

The Debian `postgresql` package can install the server binaries without `pg_lsclusters`, init scripts, or a `postgres` role. Start a throwaway cluster as the exec user instead of fighting `service`:

```bash
export PATH=/usr/lib/postgresql/17/bin:$PATH
initdb -D /home/agent/pgdata -U agent --auth=trust
sudo mkdir -p /var/run/postgresql && sudo chown agent:agent /var/run/postgresql
pg_ctl -D /home/agent/pgdata -l /home/agent/pg.log start
createuser -h 127.0.0.1 -p 5432 <db_user>
psql -h 127.0.0.1 -p 5432 -U agent -d postgres -c "ALTER ROLE <db_user> CREATEDB;"
```

`initdb --auth=trust` makes the password in the test config irrelevant; the role still needs `CREATEDB` because the harness creates a database per test thread. Confirm with `pg_isready -h 127.0.0.1 -p 5432` and `psql -U <db_user> -d postgres -c 'select 1'`.

A stopped sandbox loses the process but keeps `/home/agent/pgdata`; after resume only `pg_ctl start` is needed. Start Postgres before the test in the same exec session.

## Feature-gated test modules

A filtered `cargo test` that reports `0 tests` can mean the module is behind `#[cfg(feature = "...")]`, not that the name is wrong. Check the parent `mod.rs` and rerun:

```bash
cargo test -p <crate> --features <feature> --lib -- --list | grep <name>
cargo test -p <crate> --features <feature> --lib <module::test> -- --nocapture
```

WHY: a feature-gated module is not compiled into the default harness, so the filter has nothing to match. Renaming or moving the test is the wrong fix.

## Concurrent DB writer test

For a claim that a unique index prevents two writers from owning the same key, spawn two tasks that hold independent DB handles and join them:

```rust
let db = std::sync::Arc::new(setup_test_db().await);
let h1 = tokio::spawn(async move { db1.insert(...).await });
let h2 = tokio::spawn(async move { db2.insert(...).await });
let (r1, r2) = tokio::join!(h1, h2);
assert_eq!(
    [r1.unwrap(), r2.unwrap()].iter().filter(|r| r.is_ok()).count(),
    1
);
```

This exercises the database constraint, not the in-memory guard. It passes only if exactly one insert wins; if both return `Ok`, the guard is missing or the rows are not unique.

## Session lifecycle test

Mirror the production sequence exactly, including how the function consumes the resource. If production removes a session, signs, re-adds it, and later pops the last two nonces in place, the test must do the same. Do not invent a `remove` in the finalize step: a test that asserts the wrong mechanism can pass while the real path is untested.

For a concurrent consume, put the map behind `tokio::sync::Mutex`, spawn two consumers, and assert one gets the resource and the other gets none.

## State-machine snapshot test

Build the smallest machine the constructor accepts, set the fields the restore path depends on, serialize with `serde_json`, deserialize, and assert those fields. This catches skipped fields and entry actions that do not run while restoring.

- Use valid nested values. An empty `SecurityCouncil` serializes to `"0:"` but `FromStr` rejects it on deserialize, so the round trip fails with `Invalid public key`.
- A snapshot test is a characterization test: if it shows a field is not reconstructed, say the gap is representable, not that it is reachable. Check where the save happens before calling it a bug.

## Concrete RPC clients

Do not stop at "write a local JSON-RPC server" when the client type is concrete. A narrow trait plus a trait-object field is a small refactor and gives a fast deterministic test.

1. Add a trait with only the methods the tested path calls, and implement it for the concrete client by delegating to the inherent methods.
2. Keep the concrete field for subsystems that need it (automation, state manager, header prover) and add `rpc_client: Arc<dyn Trait>` next to it. Switch only the tested call sites.
3. If the struct's constructor requires the concrete field, add a `#[cfg(test)]` constructor that builds it without a socket or ping, for example `Client::with_timeouts(...)`.
4. Inject a mock that counts calls and assert the count. That proves the trait object is wired, not just that the struct compiles.
5. Methods sharing a name with the concrete client's inherent or `RpcApi` methods make `self.method(...)` ambiguous inside the concrete type's module (E0034). Use UFCS `RpcApi::method(self, ...)` at those call sites.
6. Match the concrete method's exact error type in the trait signature. Mixing a crate error alias and `bitcoincore_rpc::Error` is fine at call sites that convert, but not in one signature.

A full-flow integration test with bitcoind is the complement, not a replacement: use it when the claim depends on the whole deposit or withdrawal flow. See `rust-integration-tests.md`.
