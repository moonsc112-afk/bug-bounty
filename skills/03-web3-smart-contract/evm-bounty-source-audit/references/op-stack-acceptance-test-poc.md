# OP Stack in-process acceptance-test PoC

Use when a program pays for cross-domain findings and its PoC rule asks for an
acceptance test rather than a mainnet-fork script (Optimism-style programs). The route
is the monorepo's `op-devstack` / `op-acceptance-tests` stack: it boots an L1 and two
L2s in process, no Docker, no devnet cluster.

Status of this recipe: end to end VERIFIED. A two-L2 supernode interop test reached
`--- PASS` (219 s of test time after a warm build) with three A->B/B->A ETH round trips,
both `ETHLiquidity` pools back at `uint128.max` and the system-wide sum conserved. The
working run needs the two corrections below: an env-gated compile in op-deployer's forge
client, and op-reth through a Docker wrapper.

## Where the tests live

- Package `op-acceptance-tests/tests/supernode/interop/`. Harness:
  `devtest.SerialT(gt)` plus
  `presets.NewTwoL2SupernodeInterop(t, delay, presets.WithSuggestedLagoonActivationOffset(delay))`.
- Reuse the package's own helpers (`bridgeETH`, `newPostGenesisSupernodeInterop`) instead
  of rebuilding the send/relay flow: they assert the exact log emitters per hop
  (ETHLiquidity, SuperchainETHBridge, CrossL2Inbox, L2ToL2CrossDomainMessenger).
- Interop ETH model: each L2 has its own `ETHLiquidity` pool, bootstrapped with
  `uint128.max` wei. A transfer burns on the source pool and mints on the destination
  pool, so the SUM across L2s is conserved. The L1 `ETHLockbox` only backs L1/L2
  deposits and withdrawals. Do not write an invariant tying the lockbox balance to the
  L2 pool balances; they are separate pools.

## Generated inputs the monorepo needs before any test compiles

1. `op-core/superchain/bundle/superchain-configs.zip` is `go:embed`ed and absent from a
   shallow clone. Without it every package compile fails with
   `pattern superchain-configs.zip: no matching files found`.
   - `git submodule update --init --depth 1 superchain-registry`
   - provide `yq` (mikefarah build) and `zip` on PATH. If the image has no `zip`
     package, a python `zipfile` shim works when it takes the file list from argv, not
     stdin: the script calls `xargs zip -9 -oX --quiet <out> <files...>`.
   - `OP_CORE_SYNC_SUPERCHAIN=1 bash op-core/superchain/bundle/sync-superchain.sh`.
     Refresh mode rewrites the pinned `.sha256`; default mode aborts when the produced
     zip's hash differs from the committed one.
2. `packages/contracts-bedrock/forge-artifacts`: a full `forge build` with the default
   profile. `--skip test` is enough for reading the code, but not for running a test:
   op-deployer then fails with `the contracts bundle has no DeploySuperchain script`.

## op-deployer's forge client

The devnet deployer runs `forge script` inside a bundle directory with its own sandbox
config. Two behaviours cost time:

- Its stdout watcher cancels the run on the first `Compiling` line, so a cold cache
  shows up as `signal: killed` in well under a second and looks like an out-of-memory
  kill. No amount of RAM fixes it. Gate BOTH the error return and the watcher's
  `cancel()` behind `OP_DEPLOYER_ALLOW_COMPILE` and export that variable for the test
  run; this is the route that actually passes.
- Warming the bundle does not avoid the compile: the bundle is keyed by project path,
  gets its own `cache/`, and is repacked under op-deployer's sandbox config even when
  both the repo build and a prebuilt bundle root are warm. A manual `forge build` inside
  the bundle reports `No files changed`, and the script run still recompiles. Budget a
  3-5 minute solc pass on the first run instead of chasing cache warmth.

## Embedded bundle

The release bundle is a zstd tarball at
`op-deployer/pkg/deployer/artifacts/forge-artifacts/artifacts.tzst`, absent from a
source checkout. Build it from a completed forge build:

```
cd op-deployer
go run ./pkg/deployer/artifacts/cmd/mktar \
  -base ../packages/contracts-bedrock \
  -out ./pkg/deployer/artifacts/forge-artifacts/artifacts.tzst
```

A 1.6 GB project packs to about 15 MB in roughly 30 s. `artifacts.ExtractEmbedded(dir)`
then extracts a complete bundle (`artifacts/`, `cache/`, `forge-artifacts/`, `src/`,
`foundry.toml`) with a warm cache. Note that `artifacts.EmbeddedLocator` still needs a
destination directory: an empty target dir fails with
`failed to ensure destination dir: mkdir : no such file or directory`.

## op-reth binary

The supernode preset requires an `op-reth` binary and fails with
`op-reth binary not found ... cargo: executable file not found` when only the Go build is
present. Do not build Rust for this: `bindgen` needs `libclang`, which a shell image
typically lacks and stale apt indexes cannot install. Take the binary from the OP Labs
image instead:

```
docker pull us-docker.pkg.dev/oplabs-tools-artifacts/images/op-reth:develop
docker create --name opr us-docker.pkg.dev/oplabs-tools-artifacts/images/op-reth:develop
docker cp opr:/usr/local/bin/op-reth ./op-reth
```

Extracting that binary and running it directly fails on a Debian trixie sandbox with
`version 'GLIBC_2.44' not found`. Keep it inside the image and expose a wrapper:

```
cat > ~/bin/op-reth-docker <<'EOF'
#!/bin/bash
exec docker run --rm -i --network host -v /tmp:/tmp -v $HOME:$HOME \
  us-docker.pkg.dev/oplabs-tools-artifacts/images/op-reth:develop "$@"
EOF
chmod +x ~/bin/op-reth-docker
export RUST_BINARY_PATH_OP_RETH=$HOME/bin/op-reth-docker
```

`--network host` lets the devstack reach the node's ports, and the `/tmp` and `$HOME`
mounts cover its datadir and JWT paths. The image entrypoint is already `op-reth`, so
pass only `"$@"`; repeating the binary path turns it into a subcommand and fails with
`unrecognized subcommand`.

## Run

```
export OP_DEPLOYER_ALLOW_COMPILE=1
export RUST_BINARY_PATH_OP_RETH=$HOME/bin/op-reth-docker
go test ./op-acceptance-tests/tests/supernode/interop/ -run <TestName> -v -count=1 -timeout 40m
```

Expect the deploy script to compile under the sandbox config on the first run (3-5 min),
then the devnet boots and the test body runs. A green conservation test logs both pools
back at `340282366920938463463374607431768211455` and ends with a PASS line such as
`--- PASS: TestSupernodeInteropETHBridgeConservation (218.78s)`. Cleanup may log
`permission denied` on `/tmp/l2-el-*` because the op-reth container created those
directories as root; it happens after the result line and does not affect it.

## Sizing

- The contracts build uses `optimizer_runs = 999999`. On 8 vCPU / 16 GB, solc reached
  about 9 GB RSS and was SIGKILLed; 16 vCPU / 32 GB finished the same build in roughly
  14 minutes. Budget 30 GB disk for clone, modules, artifacts and the bundle.
- `forge build --offline` fails on a machine with no installed solc
  (`Found Solidity sources, but no compiler versions are available`); run it online once
  so solc is fetched, then go offline.
- A build that sits at 0.5% CPU is usually finished compiling and waiting on a tail
  step; check `pgrep solc` and its RSS before killing it.
