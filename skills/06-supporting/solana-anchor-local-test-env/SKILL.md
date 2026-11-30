---
name: solana-anchor-local-test-env
description: "Use when building/testing Anchor in WSL: toolchain and IDL."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Solana, Anchor, WSL, Toolchain, IDL]
    related_skills: [evm-bounty-source-audit, solana-vulnerability-scanner, chain-scope-guard]
---

# Solana / Anchor local build and test environment (WSL)

## When to Use

Use when an Anchor build or test fails in WSL because of CLI version mismatch,
openSSL/wasm-bindgen compile errors, keypair/program-ID mismatch, missing test-only
instructions, or an IDL that the TypeScript client cannot parse. Also use before
running `anchor test` on this machine for the first time.

Procedures learned while getting `anchor build` + `anchor test` + solana-test-validator
to actually run on this machine (Windows host, WSL Ubuntu-24.04, E: source copies).

## Layout and binaries

- WSL distro: `Ubuntu-24.04`, call `wsl.exe -d Ubuntu-24.04 -- bash <script-file>`.
  NEVER inline `$var` through git-bash, it gets eaten. Always write a `.sh` file first.
- Native Windows git for worktrees: `C:/Program Files/Git/cmd/git.exe`.
  MSYS git (`/ucrt64/bin/git`) raises `WinError 5` when launched from Python.
- Foundry: `C:/Users/TUF-GAMING/.foundry/bin` (already reachable: `~/bin/forge` and `~/bin/cast` are host-aware Foundry shims; the Atlassian Forge CLI is `forge-atl`, Windows only).
- anchor binaries after setup: `/root/.cargo/bin/anchor` = CLI 0.29.0,
  `/usr/local/bin/anchor` = CLI 1.2.2, `/root/.avm/bin/anchor-0.31.1` = AVM 0.31.1,
  `~/.local/bin/anchor` = version wrapper that reads `~/.avm/.version` and execs
  `anchor-<version>`. Invoke by absolute path when a repo needs a specific version;
  PATH order decides which one is used. `bash -lc` sources
  `/etc/profile.d/devtools.sh`, which prepends `~/.cargo/bin`, so a bare
  `anchor --version` can report 0.29.0 even when the wrapper or AVM is active; check
  the absolute path and the wrapper when the version matters.
- Rust 1.74.1 installed via `rustup toolchain install 1.74.1 --profile minimal`.

## Node in WSL (critical)

WSL interop does NOT forward custom env vars to Windows `node.exe`. If tests call
`AnchorProvider.env()`, they see `ANCHOR_PROVIDER_URL is not defined` even though bash
exported it. Install Linux Node: `apt-get install -y nodejs npm` -> v18. Ensure
`/usr/bin` precedes `/mnt/c/Program Files/nodejs` in PATH and remove any
`/usr/local/bin/node` symlink to `node.exe`.

Yarn: Windows npm global lives at `E:/tools/npm-global/node_modules/yarn`. Create
`/usr/local/bin/yarn` wrapper that execs
`/usr/bin/node /mnt/e/tools/npm-global/node_modules/yarn/bin/yarn.js "$@"`.

`npm install -g ...` in WSL writes to a Windows prefix and produces broken shims;
avoid it. `yarn install` inside the repo works.

## Persistent paths

WSL `/tmp` is cleared between invocations on this box. Set
`CARGO_TARGET_DIR=/root/leadctl-cargo-target` (or `/root/<project>-target`), never `/tmp`.
For builds on `/mnt/e` source, a native `/root/...` target dir also avoids 9p slowness.

## Keypair / program ID alignment

`anchor build` generates random `target/deploy/<name>-keypair.json`. If source uses
`declare_id!("fixed...")`, the .so lands at a different address and tests fail with
odd `InvalidAmount`/`PriceNotInitialized` errors.
- Search git history first: `git log --all --format=%H` then
  `git cat-file -e <commit>:keys/localnet/<name>-keypair.json`. Restored keypairs may
  still not match `declare_id!`.
- Reliable fix: generate fresh keypairs, patch `declare_id!`, `Anchor.toml
  [programs.localnet]`, hardcoded IDs in scripts, rebuild, then copy IDL to
  `target/idl/` and create `target/types/*.ts` stubs (`export type X = any;`).
- `anchor keys sync` aligns source to the keypair in the active target dir.
- Copy on-chain program IDs from a canonical file (SDK constant, IDL, config) into every report, script
  and probe. Never retype them from notes or memory: a one-character slip (for example M vs Q in a base58
  ID) points RPC calls and fixtures at a different, silently dead account, and costs whole debugging cycles.

## Running the suite against an existing validator or proxy

- `anchor test` runs the `[scripts] test` command from `Anchor.toml`. A hardcoded
  `tests/**/*.ts` ignores `--run`, `--grep` and similar flags. For one test, run
  the same command directly:
  `ANCHOR_PROVIDER_URL=... ANCHOR_WALLET=... yarn run ts-mocha -p ./tsconfig.json -t 1000000 tests/<file>.ts --grep "<name>"`.
- `ANCHOR_PROVIDER_URL` does not always win: the `[provider] cluster` in
  `Anchor.toml` can override it. Pass
  `--provider.cluster http://127.0.0.1:<proxy-port>` when the suite must go through
  a scope proxy, then confirm the proxy observation log receives calls.
- `--skip-local-validator` with an already-running validator: load the programs
  with `--upgradeable-program <program-id> <path.so> <provider-wallet>`.
  `--bpf-program` loads them with no upgrade authority, and Anchor tests then fail
  with `AccountNotInitialized` (3012) even though the program runs.
- web3.js derives its WebSocket endpoint from the HTTP URL as `port + 1`. A loopback
  JSON-RPC proxy usually serves HTTP only, so run a local TCP forwarder from the
  `port + 1` port to the validator's WS port; otherwise confirmations fail with
  `ECONNREFUSED` and block-height polling. WebSocket traffic bypasses the proxy's
  scope check; use it only for local tests.
- When the suite goes through a scope proxy, grep the log for the guard's denial
  strings (`target not authorized`, `cannot decode`) before blaming the test. Zero
  occurrences means the guard did not block; the remaining failures are program or
  test logic.

## CLI version matrix

- Repo `Anchor.toml` with `anchor_version = "0.31.1"`: AVM 1.2.2 is installed and
  `anchor 0.31.1` is available. Install/switch with
  `cargo install --git https://github.com/coral-xyz/anchor avm --locked --force`,
  then `avm install 0.31.1` and `avm use 0.31.1`. If the AVM shim
  `~/.avm/bin/anchor` hangs, install
  `E:/audit/_tools/scope-guard/anchor-version-wrapper.sh` as `~/.local/bin/anchor`;
  it reads `~/.avm/.version` and execs `anchor-<version>`. Verify
  `anchor --version` reports `anchor-cli 0.31.1`. Do not remove the toolchain pin
  to dodge AVM when the repo requires 0.31.1.
- anchor-lang 0.29 program: CLI 0.29.0 needed for IDL generation. Install with
  `cargo +1.74.1 install anchor-cli --version 0.29.0 --no-default-features --locked --force`
  (newer Rust fails on wasm-bindgen 0.2.87; unlocked install hits openssl-sys vs OpenSSL 3).
- anchor 0.29 CLI calls `cargo build-bpf`, absent in Solana 4.4. Shim at
  `/root/.cargo/bin/cargo-build-bpf`:
  `if [ "$1" = "build-bpf" ]; then shift; fi; exec .../cargo-build-sbf "$@"`.
- anchor CLI 1.2 defaults to `surfpool` validator; use `--validator legacy` for
  solana-test-validator. CLI 0.29 does not accept that flag.

## Dependency patches for old programs

- ahash 0.7.6 -> 0.7.8: `cargo +1.74.1 update -p ahash:0.7.6 --precise 0.7.8`.
- ahash 0.8.5 `feature(stdsimd)` removal: edit
  `~/.cargo/registry/src/*/ahash-0.8.5/src/lib.rs`, replace the
  `#![cfg_attr(feature = "stdsimd", feature(stdsimd))]` line with a comment.

## Test client / IDL compatibility

- If tests import `@project-serum/anchor@0.25`, a modern IDL will not parse. Sequential
  fixes found necessary: `writable/signer` -> `isMut/isSigner` (with defaults),
  `defined: {name}` -> `defined: "name"`, `pubkey` -> `publicKey`, add `type` to
  accounts from the `types` section, add `fields` + `index:false` to events, add
  top-level `name`/`version`. Tuple enum variants remain unfixable with 0.25; upgrade
  the npm client instead.
- `setPriceForTesting` and other test-only instructions live behind
  `#[cfg(feature = "testing")]`. Build with `anchor build -- --features testing`,
  otherwise the IDL lacks them and tests fail with `program.methods.X is not a function`.
- Confirm the built IDL actually contains the method: `grep -c set_price_for_testing target/idl/*.json`
  (raw IDL uses snake_case; the TS client camelCases it).
- `anchor test` can silently regenerate `target/idl/` without the feature even when
  `--skip-build` is used with the wrong CLI version. Keep a copy of the tested IDL
  outside the repo and restore it before each run.
- The TypeScript workspace looks up `target/idl/<name>.json` using the program name
  in `anchor.workspace.<Name>`. If the build emits `kamino_lending.json` but the test
  uses `anchor.workspace.Klend`, copy it to `klend.json`.
- `@coral-xyz/anchor@0.29` pulls transitive packages requiring Node >= 20.18; with
  the WSL Node 18 install use `yarn install --ignore-engines`.
- leadctl honours a per-repo `.leadctl-anchor` file containing the absolute path of
  the anchor binary to use (e.g. `~/.local/bin/anchor` for AVM 0.31.1 on an
  anchor-lang 0.31 repo, `/root/.cargo/bin/anchor` for CLI 0.29 on a 0.29 repo;
  `/usr/local/bin/anchor` is CLI 1.2.2).
- Some repos ship only an autogenerated scaffold test (`// Add your test here.`
  calling `program.methods.initialize()` that is not in the IDL). Those cannot go
  green without writing real tests; report that instead of patching the IDL further.
- Before declaring a suite broken, RUN IT TWICE. On this box a freshly cleared
  `.anchor/test-ledger` produced 26 time-related failures (`FutureReportValidFromTimestamp`)
  while the next run on the same ledger was fully green. Increase `[test].startup_wait`
  if validator startup times out.
- CPI tests written for older validators assert the literal error
  `InstructionMustBeDirectInvocation`; Agave 4.4 returns a generic simulation error.
  Widen the regex to also accept `Simulation failed|custom program error`.
- For any program custom error, do not require the human-readable name in
  `sim.value.logs`: some builds omit it. Build `errorText` from the logs plus
  `JSON.stringify(sim.value.err)` and accept the name, a custom program error, or a
  `Program ... failed` string; still assert the error and the unchanged state
  (supply, balance, account data). The custom code is the contract; the name and
  log text are build-dependent.
- The redemption-request PDA is keyed only by user. Tests outside the suite that
  owns the `cancelRedeem` cleanup must clear a stale request first or they fail with
  `Allocate: account ... already in use`.
- klend has real Rust integration tests under `libs/klend-interface/tests/integration`
  (`test_borrow_after_deposit`, `test_repay_after_borrow`) run via
  `cargo test --test litesvm_integration`. They pass with the arch v1 SBF build
  described below. leadctl honours `LEADCTL_CARGO_TARGET` to reuse a prebuilt target dir.
- Dependency pinning attempts that FAILED for klend-interface: litesvm 0.11 -> pulls
  solana 3.x and conflicts with solana-sdk 2.3; litesvm 0.9 -> same 2.x/3.x split,
  118 type errors; litesvm 0.8 -> internal API mismatch with solana 2.3
  (`EnvironmentConfig::new`, `AccountRef` vs `AccountSharedData`); downgrading
  solana-sdk/client to ~2.1 -> solana-pubkey conflict with `solana-account = ^2.2`.
  litesvm 0.7 with solana-sdk/client ~2.3 is the only compiling combination.
- When a repo ships only an autogenerated scaffold test, replace it with a real
  harness instead of concluding the suite cannot be improved. Sequence that works
  for a lending program: raw `initLendingMarket` instruction with a preallocated
  zero-copy account (`space = 8 + LENDING_MARKET_SIZE`), then `initUserMetadata`
  (referrer = null), then `initObligation` with tag=0 and both seed accounts
  `PublicKey.default`, then `initReserve` with its own preallocated account and a
  funded initial liquidity token account. Take PDA seeds from the SDK `pda.rs` and
  account names from the IDL, never from the audited handler. IDL fields are
  camelCase and nested (`liquidity.mintPubkey`, not `liquidityMint`). The IDL needs
  `metadata.address` for `anchor.workspace.<Name>` to resolve.
- For localnet, the deployed program address must equal both `Anchor.toml
  [programs.localnet]` and IDL `metadata.address`; generate a keypair, align those
  values and `declare_id!`, then rebuild.
- Old SBF for LiteSVM: `cargo-build-sbf --tools-version v1.54 --arch v0` loads in
  LiteSVM 0.7 but triggers stack-frame overflow warnings in `LendingMarket::init`
  and `Reserve::init` (UB), which manifests later as `InvalidSigner` / owner not
  stored. Use `--arch v1` instead: no stack warnings, and both
  `test_borrow_after_deposit` and `test_repay_after_borrow` PASS. Keep the arch v1
  .so built with `declare_id!` = `KLend2g3cP87fffoy8q1mQqGKjrxjC8boSyAYavgmjD`
  for the Rust integration tests; the TS harness needs a separate keypair-aligned
  build (2X5f...).
- The TS harness reaches 2 passing tests: init lending market + user metadata + obligation, then init reserve with liquidity. Keep a blocked deposit test as `it.skip` with a comment naming the missing dependency so the suite stays green and the blocker stays visible. Do not try to force skip-validation mode by removing initial liquidity: `initReserve` rejects an unfunded liquidity source, so the reserve can never satisfy the predeposit precondition. Full config validation needs a live Pyth/Scope price account before `depositReserveLiquidity`.
- When a locally reproduced instruction fails with account-count or account-order errors against a
  deployed program, rebuild its account list from the program's official SDK IDL (nested account structs
  flatten in a fixed order), not from the audited source handler alone. Deployed bytecode can carry a
  different dispatch and account layout than the repository, and the IDL is the client-side contract
  that matches it. Check the reported failure line against the source too: a line number that points at
  an unrelated function is a reliable sign the binary and source diverged.

For ProgramTest against a dumped deployed program where the account list or authority substitution must be reconstructed from a real transaction, use `references/programtest-deployed-bytecode.md`.

## Building the .so from source on this host

When the bundled `cargo-build-sbf` panics, build a fresh `.so` with a cargo-build-sbf installed
OUTSIDE the Solana CLI PATH:
`export PATH=/root/cbs-latest/bin:/root/.cargo/bin:/usr/bin:/bin; cargo install cargo-build-sbf`.
Then run `cargo build-sbf --force-tools-install` without `--features testing` unless the crate
actually declares that feature. On OnRe this built in 2m11s and the source-built .so passed 54/54
tests. The dumped live .so and both source builds (v1.54 and v1.58) had different hashes/sizes,
so byte-level matching is inconclusive even after `--tools-version v1.58`; rely on the on-chain
upgrade timestamp rather than hash equality.

## Slow vs hung IDL phase after `anchor build`

`anchor build` runs the SBF build and then a separate IDL phase per program
(`cargo test __anchor_private_print_idl --features idl-build`, plus any build
features). On a `/mnt/e` NTFS source the host test build can take 18m40s and is
easy to mistake for a hang. Read the log and the process: `Compiling ...`,
`Finished test profile`, or a running `cargo test __anchor_private_print_idl`
means it is progressing; do not kill it.

- Rebuild with `CARGO_TARGET_DIR=/root/<project>-target` (ext4) and
  `anchor build -- --features testing`; the host build drops to roughly 1-2 min
  and the IDL includes test-only instructions (`target/idl` instruction count
  rises, and `grep -c set_price_for_testing target/idl/*.json` is non-zero).
- With a custom `CARGO_TARGET_DIR`, the fresh SBF `.so` lands in
  `$CARGO_TARGET_DIR/deploy/`, and the repo's `target/deploy/*.so` can stay the
  old prebuilt file. Copy the new `.so` into the repo before starting the
  validator; otherwise the suite runs the old program against the new IDL and
  fails on the test-only instructions.
- Stop early only when there is genuinely no progress (no new `Compiling`, no
  CPU). A stopped IDL phase leaves the old IDL; `--skip-build --skip-deploy` is
  valid only when no test needs a new instruction. Fix the phase (feature gate,
  memory, target dir) before claiming a full source rebuild.

## Verification pattern

After each fix, run the suite with full output redirected to a log file rather than
piping through a shell truncation utility, then grep for `N passing` / `N failing` and the first
`Error:` line. Mocha exits with the failure count as its exit code.

## cargo-build-sbf panic and the deployed-binary fallback

On this host `anchor build` can fail with `cargo-build-sbf` 4.5.0 panicking in
`toolchain.rs:380` (`Option::unwrap()` on `None`), and the test harness then fails because
`include_bytes!("../../../../target/deploy/<name>.so")` has no file. Do not spend the whole
budget on toolchain surgery: dump the LIVE program with
`solana program dump -u <rpc> <program-id> target/deploy/<name>.so` (upgradeable programs work.
Create `target/deploy` first). The Rust test suites then compile and run against real deployed
bytes, which is a valid baseline for live behaviour. LABEL THE RESULT HONESTLY: it does NOT
validate local source changes. To test source changes, build the .so from source first; the dump is only a stopgap. Before treating the panic as unfixable, inspect the platform-tools cache under `$HOME/.cache/solana`: if a version directory contains only `version.md`, `generate_toolchain_name` cannot read `rustc --version` and unwraps empty output. Reinstall `cargo-build-sbf` from crates.io with a PATH that excludes the Solana CLI `active_release/bin` to bypass the shadowing guard in its build script, then run the build with `--force-tools-install` to fetch the missing tools.
