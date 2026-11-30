# Solana versioned transaction enforcement

How the scope guard decodes and scope-checks v0 transactions, and how to verify an Anchor suite through the proxy.

## Message decoding

- Skip the compact-u16 signature count and the 64-byte signatures, then parse the message.
- Legacy: the first message byte is the compact-u16 signature count (0x01..0x7f).
- Versioned: the first byte has the high bit set, `0x80 | version`. Only v0 is supported; any other version returns `None`.
- v0 layout: 3-byte header, static account keys (32 bytes each), 32-byte recent blockhash, compact-u16 instruction count, then each instruction = program index (u8), compact-u16 account-index vec, compact-u16 data vec.
- Address table lookups follow the instructions: lookup count (u8), then each entry = 32-byte table account, compact-u16 writable indexes, compact-u16 readonly indexes.
- Key order is static keys, then resolved writable lookup keys, then resolved readonly lookup keys. Instruction account indexes address that combined list.

## Lookup table checks (fail closed)

Fetch the table with `getAccountInfo [table, {"encoding":"base64","commitment":"confirmed"}]` through the gateway and check:

1. The table account is authorized by `accounts`, `in_scope`, or local `allow_any_account`.
2. The owner is the address lookup table program (the decoder's `LOOKUP_TABLE_PROGRAM` constant).
3. Data length is at least 56 bytes; header type u32 is 1; the deactivation slot is `u64::MAX` (active).
4. Every writable and readonly index is below the table's address count; the address is at `56 + 32 * index`.
5. A missing fetcher, denied table, wrong owner, deactivated table, or out-of-range index is an error, never an empty target list.

Use the `confirmed` commitment for the table fetch. The default finalized commitment can miss a table that was just created or extended; the decoder then raises `lookup table unavailable` while the table is active and usable.

Unknown versions return `None`. `allow_undecodable_transactions` admits an unknown version only for read-only local simulation; `sendTransaction` with an unknown version is refused. A versioned send must be decoded to run.

## Gateway and scope

- `extract_targets(method, params, lookup_fetcher)` passes the lookup fetcher only for transaction methods.
- The lookup fetch uses the control rate budget and records an observation; do not log the table contents.
- The table account must be listed in `accounts`, or `allow_any_account: true` on a local scope. Keep `allow_any_account` and `allow_undecodable_transactions` false for live targets.
- A program instruction with no data has `discriminator=None`. A `"*"` instruction rule accepts None; an exact instruction list rejects it. This matters for ATA `create` and similar empty-data instructions.
- A local proxy fronting a CLI or test client needs a high `--max-rate` (for example 1000) so the client's burst does not trip the guard's own budget; keep the default low for live targets.
- The `bin/solana` wrapper refuses a direct RPC. A test runner that spawns the `solana` CLI for local setup needs `SCOPE_GUARD_ALLOW_DIRECT=1` for that child only; never for a live target. The web3 client still uses the proxy.
- The `bin/solana` wrapper execs the real CLI named by `SCOPE_GUARD_REAL_SOLANA`; set it when the release binary is not at the wrapper's default path.

## ALT end-to-end recipe

A working probe is `E:/audit/_tools/scope-guard/alt_probe.js`; adapt its ports and scope paths.

- Add the lookup table program (`AddressLookupTab1e...`) to the local scope with `"*"` instructions when create/extend also goes through the proxy.
- Create and extend the table through the proxy, then wait until the current slot is greater than `lastExtendedSlot + 1`; `getAddressLookupTable` can return the account before the runtime will load it. Confirm `deactivationSlot == u64::MAX`.
- `compileToV0Message` keeps instruction program IDs in the static keys even when the same key is in the table. A table containing only the program ID can produce a target from static keys and a "negative" test that never fetches the table, which is a false pass. Put a non-program account (for example the transfer recipient) in the table and assert `message.addressTableLookups` has a writable or readonly index.
- Positive: `allow_any_account: true`; the observation must show a `getAccountInfo` for the table and the transaction target. Negative: a second proxy with `allow_any_account: false` and the table not enrolled must deny with `target not authorized` at the lookup table account check; its observation stays empty because the deny happens before forwarding.
- If the program and IDL are built with `testing`, add the test-only instruction names to the local scope (`cpi_invoke_for_testing`, `set_price_for_testing`, `apply_verified_report_for_testing`) or use `"*"` for the local test only. A live scope must not carry test-only names.

## Verification

- Unit tests: legacy and v0 decode; v0 with a lookup table (56-byte header plus addresses); v0 without a fetcher; wrong owner; unauthorized table; out-of-range index.
- End-to-end: a versioned `simulateTransaction` must show the real program ID and discriminator in the observation `targets`; a versioned `sendTransaction` must be accepted only after decoding and must show its actual target. A versioned send accepted with `targets: []` is a blind allow, not enforcement.
- Full suite: run it through the proxy, then grep the log for `target not authorized` and `cannot decode`. Zero occurrences means the guard did not deny any call; failures left in the log are program or test logic. Do not call a suite failure a scope denial without that grep.
- Triage the remaining failures in this order: `program.methods.X is not a function` means the client/IDL lacks the instruction (usually a prebuilt IDL built without `testing`); a custom program error means the program rejected the call; an assertion expecting an error name means the test pattern is build-dependent; expected/actual fixture mismatches are test state. Fix the IDL/feature first and rerun, because one stale IDL creates a cluster of method-missing failures.
- The full-suite versioned test may not include an ALT. Cover the ALT path with a dedicated local test that creates a lookup table and sends a v0 transaction through it; unit tests with a synthetic table prove the parser, not the live fetch.

## Anchor suite integration

See `solana-anchor-local-test-env` for the full procedure. For the proxy path, pass `--provider.cluster http://127.0.0.1:<proxy-port>` because the `[provider]` cluster overrides `ANCHOR_PROVIDER_URL`, and grep the suite log for `target not authorized` and `cannot decode` before treating a failure as a program bug.

For program-error assertion pitfalls (custom names absent from logs), see `solana-anchor-local-test-env`.
