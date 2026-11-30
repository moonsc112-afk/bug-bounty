# leadctl anchor usage on this machine

Repo copies used while validating:
- hastra: `E:/audit/hastra/sol-vault-idfix` (temporary, original untouched)
- kamino klend: `E:/audit/kamino/klend-idfix` (temporary, original untouched)

```bash
TOOL=E:/audit/tools/leadctl/leadctl.py
DB=<scratch>/leadctl-soltest.sqlite3

python3 "$TOOL" --db "$DB" static <id> --source <lib.rs> --function <fn> --repo <repo>
python3 "$TOOL" --db "$DB" poc <id> --repo <repo> --test tests/<file>.ts --test-kind anchor
```

leadctl detects anchor CLI major version and adds `--validator legacy` only for CLI >= 1.
It exports `ANCHOR_PROVIDER_URL` and `ANCHOR_WALLET` from `Anchor.toml` and uses
`CARGO_TARGET_DIR=/root/leadctl-cargo-target`. Copy built `.so` into
`<repo>/target/deploy/` as well: anchor 0.29 validator looks there.

Two .so configurations are kept side by side because the Rust and TS suites need different program IDs:
- Rust LiteSVM tests: arch v1 build (`cargo-build-sbf --tools-version v1.54 --arch v1`) with `declare_id!` set to the canonical SDK program ID. Keep that .so outside the repo as a backup.
- TS harness: build aligned to a locally generated deploy keypair, with `declare_id!`, `Anchor.toml [programs.localnet]`, and IDL `metadata.address` all set to that same address.
Restore the repo's deploy .so and IDL to the configuration of the suite you are about to run; do not assume one artifact serves both.

Final observed results:
- hastra idfix: **186 passing / 2 pending / 0 failing** against a real solana-test-validator after (a) `anchor build -- --features testing`, (b) widening the two CPI regex assertions to accept Agave 4.4's generic simulation error, and (c) clearing stale `redemption_request` PDAs in the two tests outside the owning suite. A freshly cleared ledger can produce a one-off 26-failure timestamp run; rerun before concluding.
- klend idfix: TS harness passes 2 tests (init market/metadata/obligation, init reserve with liquidity; deposit skipped pending oracle). Rust integration tests `test_borrow_after_deposit` and `test_repay_after_borrow` both PASS with an arch v1 SBF build (`--tools-version v1.54 --arch v1`) and `declare_id! = KLend2g...`.
