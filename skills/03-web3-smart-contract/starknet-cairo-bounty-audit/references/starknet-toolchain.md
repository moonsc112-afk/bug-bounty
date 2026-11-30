# Starknet toolchain

Concrete versions and commands that built and tested the Starknet staking and sequencer targets.

## Versions

- Scarb 2.12.0
- starknet-foundry 0.48.0 (`snforge`, `sncast`)
- universal-sierra-compiler 2.11.0
- solc 0.8.24 for StarkGate L1 Solidity
- Rust 1.96.1 with `rustc-dev` for the sequencer workspace

Install the binaries from GitHub release tarballs when the project install script cannot resolve its domain. Put them in `$HOME/.local/bin` and keep them on PATH.

## Cairo / Scarb project

```bash
git clone --depth 1 --branch "<pinned-tag>" <repo> project
cd project
export PATH="$HOME/.local/bin:$PATH"
scarb build
scarb build --test
snforge test --color never
```

`snforge test` runs `scarb build --test`. If it reports `Failed to build test artifacts with Scarb`, run `scarb build --test` directly to see the real error.

## Memory-reduced test profile

A staking test build peaked at 6.88 GB and was SIGKILLed on an 8 GB box while `scarb build` succeeded. `RAYON_NUM_THREADS=1` and `MALLOC_ARENA_MAX=2` did not lower the peak.

In a disposable copy, edit the root and package `Scarb.toml` profiles:

- remove `unstable-add-statements-code-locations-debug-info = true`
- remove `unstable-add-statements-functions-debug-info = true`
- change `inlining-strategy = "avoid"` to `"default"`
- change `panic-backtrace = true` to `false`

Peak fell to 5.93 GB and the suite ran: 329 passed, 0 failed. The profile change is a test-environment workaround, not a source fix; disclose it in the report.

If the profile reduction is not acceptable, move the same project to a 16 GB cloud sandbox and run the identical commands there. A 16 vCPU / 32 GB Docker cloud sandbox resumed with `sbx --cloud exec <sandbox-id> bash -lc '<command>'` ran the suite without touching the host or the 8 GB Simular box.

A newer Scarb plus newer snforge can compile the tests but fail at runtime with `Could not specialize libfunc enum_match_v2`. Keep the pinned pair unless you also upgrade `snforge_std` and every test dependency together.

## OS / sequencer build

The OS program is a Rust crate with a Cairo 0 build script.

```bash
# Rust toolchain from rust-toolchain.toml
rustup toolchain install 1.96 --component rustc-dev --profile default

# The repo's .cargo/config.toml forces sccache
sudo apt-get install -y sccache

# Build script needs cairo-compile from the repo venv
python3 -m venv sequencer_venv
. sequencer_venv/bin/activate
pip install -r scripts/requirements.txt

cargo build --locked -p apollo_starknet_os_program
cargo test --locked -p apollo_starknet_os_program --lib
```

Without sccache the build fails with `could not execute process sccache`. Without the venv it fails with `Failed to find cairo-compile in PATH`.

## Flow-test crate build

`starknet_os_flow_tests` pulls the whole sequencer test graph, so the OS build prerequisites are not enough. Install the native headers first:

```bash
sudo apt-get install -y libclang-dev pkg-config libssl-dev
export LIBCLANG_PATH=/usr/lib/llvm-18/lib
. sequencer_venv/bin/activate
export PATH="$PWD/sequencer_venv/bin:$HOME/.cargo/bin:$PATH"
```

Then run a single test:

```bash
cargo test -p starknet_os_flow_tests <test_name> -- --nocapture
```

Check disk before starting. The debug target can reach about 10 GB, and a 40 GB box can fill completely. `du -sh /workspace/* | sort -h` often finds a runaway multi-GB log; remove that before rebuilding. If the OS program build fails with `Failed to find cairo-compile in PATH`, the venv is missing from PATH; if it fails on `libclang`, `openssl`, or `pkg-config`, install the three packages above.

For the flow-test PoC, gate the rejecting layer behind an env var and leave the layer under test unmodified. Run once with the bypass and once without it; the paired runs are the evidence.

## Devnet PoC

The devnet PoC path below was verified with Scarb 2.22.0, sncast 0.65.0, USC 2.11.0, and Starknet Devnet 0.12.0; the staking test pin above stays on Scarb 2.12.0 / snforge 0.48.0. Starknet Devnet 0.12.0 is a single binary release. Download the `x86_64-unknown-linux-gnu` tarball, extract it, and run it with a fixed seed:

```bash
./starknet-devnet --host 0.0.0.0 --port 5050 --seed 0 > devnet.log 2>&1 &
curl -s http://127.0.0.1:5050/is_alive
```

Predeployed account addresses and private keys are printed in `devnet.log`. The `/predeployed_accounts` endpoint returns 404 on 0.12.0, so parse the log instead of guessing a REST path.

Sncast 0.65 takes the account as a global flag before the subcommand, while `--url` belongs to the subcommand:

```bash
sncast account import --url http://127.0.0.1:5050 --name devnet0 \
  --address 0x... --private-key 0x... --type oz --silent
sncast -a devnet0 declare --url http://127.0.0.1:5050 --contract-name Replacer
sncast -a devnet0 deploy --url http://127.0.0.1:5050 --class-hash 0x...
```

For a Cairo 1 contract, `Scarb.toml` needs a Starknet target or `declare` fails with `Failed to find ... artifact`:

```toml
[[target.starknet-contract]]
sierra = true
casm = true
```

`sncast` also needs `scarb` on PATH and `UNIVERSAL_SIERRA_COMPILER` set to the USC binary; otherwise `declare` fails with `Failed to load artifacts` or `universal-sierra-compiler binary not available`.

Devnet 0.12.0 rejects `replace_class` to an undeclared or zero class hash with `Class with hash ... is not declared`. That is the sequencer check, not an OS proof; use it to separate defense-in-depth from a reachable bug.

## L1 Solidity / Slither

When the repo has no `.gitmodules`, reconstruct `starkware/` from a `cairo-lang` checkout plus the local project. Copy `third_party/` as well. A StarkGate-style tree also needs `solidity/components/Roles.sol`, `solidity/upgrade/ProxySupportImpl.sol`, `solidity/tokens/ERC20/IERC20.sol`, and `solidity/libraries/NamedStorage8.sol`; overwrite the old `NamedStorage.sol` with the 0.8-compatible `NamedStorage8.sol` copy. Add minimal stubs only where a file is absent: `CairoConstants.sol`, `Transfers.sol`, and `IERC20Metadata.sol`. Keep stubs outside the reported production paths.

If Slither aborts on `Ternary operator are not convertible to SlithIR` in `Fees.sol`, replace `uint256 immutable MIN_FEE = (block.chainid == 1) ? 10**12 : 1;` with `uint256 immutable MIN_FEE; constructor() { if (block.chainid == 1) { MIN_FEE = 10**12; } else { MIN_FEE = 1; } }` in the disposable copy. Keep the rewrite out of the report.

Run the scan from a Linux checkout under a short path. Crytic-compile on Windows can cache a source map keyed to the original path and then reject a copied tree as stale; a fresh Linux directory avoids the cache entirely.

Compile with a pinned solc and explicit base path:

```bash
slither src/solidity/StarknetTokenBridge.sol \
  --solc /path/to/solc-0.8.24 \
  --solc-args '--base-path /workspace/sg' \
  --solc-working-dir /workspace/sg \
  --json /workspace/sg_slither.json
```

`slither-check-upgradeability` takes the file and contract name:

```bash
slither-check-upgradeability src/solidity/StarknetTokenBridge.sol StarknetTokenBridge \
  --solc /path/to/solc-0.8.24 \
  --solc-args '--base-path /workspace/sg' \
  --solc-working-dir /workspace/sg
```
