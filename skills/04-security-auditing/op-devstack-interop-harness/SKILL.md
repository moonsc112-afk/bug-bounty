---
name: op-devstack-interop-harness
description: "Run OP Stack interop acceptance tests in a cloud sandbox."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [optimism, op-stack, interop, acceptance-test, devstack, sandbox]
    related_skills: [evm-bounty-source-audit, foundry-audit-harness]
---

# OP Stack interop acceptance tests (op-devstack, in-process)

## When to use

Use when an Optimism/OP Stack bug needs a full L1+L2 system to prove: cross-chain messages, the
interop ETH bridge, CrossL2Inbox / L2ToL2CrossDomainMessenger, supernode behavior, or any withdrawal that
needs a live devnet. The Immunefi Optimism program explicitly accepts an acceptance test instead of a
fork PoC for cross-domain bugs, so this is the sanctioned PoC vehicle.

Do NOT use for single-chain bugs. Those belong in a Foundry fork PoC (see `foundry-audit-harness`).

Canonical depth for this route lives in the `evm-bounty-source-audit` skill, file `op-stack-acceptance-test-poc.md` in its references directory; this file is the short version. When the two disagree, that reference wins.

## Hard requirements

- 16 vCPU / 32 GB Linux sandbox. 16 GB OOMs or thrashes.
- ~25 GB free disk (repo 1.5 GB, artifacts 1.6 GB, Go build cache 2 GB, modules 1.5 GB).
- Go >= 1.24, Foundry >= 1.5, a C compiler, and a `cc` symlink.
- A way to run op-reth: the published image needs a newer glibc than most sandboxes ship.

## Sandbox lifecycle (Docker Sandboxes CLI)

The `sbx` CLI drives the cloud sandboxes; the MCP exposes lifecycle verbs only. Exact verbs that matter:

```bash
sbx policy init balanced                     # once per host; without it exec fails "network policy has not been initialized"
sbx --cloud policy allow network "*.soliditylang.org:443,us-docker.pkg.dev:443,ghcr.io:443" --sandbox <id>
sbx --cloud create --name optimism-xl --cpus 16 --memory 32g shell
sbx --cloud ls
sbx --cloud exec <id> bash -lc '<command>'
sbx --cloud cp "E:/path/file" <id>:/home/agent/file
sbx --cloud stop <id>
```

`create` takes minutes; `stop` preserves the disk, so a later `exec` restarts in seconds with the repo,
Go toolchain and forge artifacts intact. Stop the 16 vCPU shape whenever idle, it bills per minute.

## Recipe (verified 27 Nov 2026, op-devstack two-L2 supernode preset)

### 1. Toolchain without go.dev

go.dev is often blocked by sandbox network policy while the Go module proxy is allowed. Get the
toolchain as a module:

```bash
curl -sSL -o /tmp/tc.zip "https://proxy.golang.org/golang.org/toolchain/@v/v0.0.1-go1.24.6.linux-amd64.zip"
mkdir -p ~/sdk && (cd ~/sdk && unzip -qo /tmp/tc.zip)
export PATH=~/sdk/golang.org/toolchain@v0.0.1-go1.24.6.linux-amd64/bin:$PATH
```

Foundry comes from a GitHub release (`foundry-rs/foundry/releases/download/stable/...`).
`yq` (mikefarah v4) is needed by `sync-superchain.sh`; the image usually has no `zip`, so write a
python3 zipfile shim named `zip` that takes the output as the first positional arg (the script calls
`xargs zip -9 -oX --quiet superchain-configs.zip <files>`; xargs passes files as ARGV, not stdin).

### 2. Repo and the embedded bundle

```bash
git clone --depth 1 https://github.com/ethereum-optimism/optimism.git
git submodule update --init --depth 1      # includes superchain-registry and contracts libs
cd optimism && OP_CORE_SYNC_SUPERCHAIN=1 bash op-core/superchain/bundle/sync-superchain.sh
```

The Go build fails on `go:embed superchain-configs.zip` without step 2's script, and the sync script
needs `yq` and `zip`. `OP_CORE_SYNC_SUPERCHAIN=1` rewrites the pinned `.sha256`, which is required when
the archive contents differ from the committed hash.

### 3. Contracts artifacts (mandatory)

```bash
cd packages/contracts-bedrock && forge build          # NOT --offline: solc must download
```

Expect ~600 artifact dirs and 1.6 GB. `--offline` fails on a fresh box with "no compiler versions are
available"; allow `*.soliditylang.org:443` in the sandbox policy first. The op-deployer **forge script**
needs `DeploySuperchain.s.sol` etc., so building sources alone (`--skip script`) is not enough.

### 4. Two harness patches (the failure everyone hits)

`op-deployer` runs `forge script` for L1 preinstalls and installs a `compileWatcher` that cancels the
context (SIGKILL) the instant forge prints `Compiling`. That looks like OOM, and no amount of RAM fixes
it. Gate it on an env var in `op-deployer/pkg/deployer/forge/client.go`:

- in `run` (both the `watcher.compiled.Load()` and the `Compiler run successful` checks): skip the
error return when `OP_DEPLOYER_ALLOW_COMPILE=1`
- in `compileWatcher.Write`: skip `w.cancel()` under the same env

Optionally gate `op-devstack/sysgo/singlechain_build.go:applyConfigLocalContractSources` on
`OP_DEVSTACK_EMBEDDED_ARTIFACTS=1` to use `artifacts.EmbeddedLocator` (build the tzst first with
`go run ./pkg/deployer/artifacts/cmd/mktar -base ../packages/contracts-bedrock -out ./pkg/deployer/artifacts/forge-artifacts/artifacts.tzst`).
This path extracts to an empty target dir in the devstack (`mkdir : no such file or directory`) unless
further patched, so the local-artifacts route with the compile allowed is the reliable one.

### 5. op-reth

The supernode preset requires `op-reth`. Published images (`us-docker.pkg.dev/oplabs-tools-artifacts/images/op-reth:develop`)
need GLIBC 2.44 while Debian trixie ships 2.41, so extracting the binary fails with
`version GLIBC_2.44 not found`. Run it in Docker behind a wrapper and point the devstack at the wrapper:

```bash
cat > ~/bin/op-reth-docker <<'EOF'
#!/bin/bash
exec docker run --rm -i --network host -v /tmp:/tmp -v $HOME:$HOME us-docker.pkg.dev/oplabs-tools-artifacts/images/op-reth:develop "$@"
EOF
chmod +x ~/bin/op-reth-docker
export RUST_BINARY_PATH_OP_RETH=$HOME/bin/op-reth-docker
```

The image entrypoint is already `op-reth`, so pass `"$@"` only; adding the binary path makes it a
subcommand and fails with `unrecognized subcommand`.

### 6. Run

```bash
export OP_DEPLOYER_ALLOW_COMPILE=1
export RUST_BINARY_PATH_OP_RETH=$HOME/bin/op-reth-docker
go test ./op-acceptance-tests/tests/supernode/interop/ -run <TestName> -v -count=1 -timeout 40m
```

First run compiles the whole Go tree (10+ min) and the deploy script recompiles under the sandbox
config (3-5 min). Later runs reuse the Go cache. Expect 3-6 minutes per test after warm-up.

## What good looks like

```
interop ETH conservation held  rounds=3  amount_wei=10000000000000000
  pool_a=340282366920938463463374607431768211455  total=680564733841876926926749214863536422910
--- PASS: TestSupernodeInteropETHBridgeConservation (218.78s)
```

## MIPS differential fuzz campaign (Go VM vs Solidity MIPS64)

The repo ships Go-native differential fuzzers in `cannon/mipsevm/tests/`: each runs an identical MIPS
state through the Go VM and the Solidity MIPS64 implementation and fails on any divergence, so a PASS is
an equivalence result, not a unit test. Twelve targets: `FuzzStateSyscallBrk`, `FuzzStateSyscallMmap`,
`FuzzStateSyscallExitGroup`, `FuzzStateSyscallFcntl`, `FuzzStateHintRead`, `FuzzStatePreimageRead`,
`FuzzStateHintWrite`, `FuzzStatePreimageWrite`, `FuzzStateSyscallCloneMT`, plus the arithmetic ops
`FuzzMulOp`, `FuzzMultOp`, `FuzzMultuOp`.

```bash
for t in FuzzMulOp FuzzMultOp FuzzMultuOp FuzzStateSyscallBrk ...; do
  echo "=== $t $(date -u +%H:%M:%S)"
  go test ./cannon/mipsevm/tests/ -run "^$t$" -fuzz "^$t$" -fuzztime 600s 2>&1 | tail -3
done
```

Native Go fuzzing, so no Foundry artifacts are involved and the 8 vCPU / 16 GB shape is enough. Rate is
about 6,000 exec/s per target on 16 vCPU, so a 600 s target is a few million executions and the
full twelve-target loop runs tens of millions over about two hours; a 120 s per-target pass is a cheap
smoke run before committing the time.
Launch detached with `setsid nohup ... > log 2>&1 &`, and gate billing with the watchdog cron described
in Pitfalls, with a marker file so it goes silent after the single report.

## Pitfalls

- `sbx exec` streams drop after ~2 minutes on long jobs. Always `setsid nohup ... > log 2>&1 &` and poll
the log; never run a multi-minute build in the foreground.
- `pkill -f "forge build"` kills the shell running it, because `-f` matches its own command line. Kill by
PID instead.
- Do not `--skip test`: the supernode/devstack needs test-contract artifacts for some presets, and
skipping produces a cache op-deployer rejects.
- The devstack's temp dirs are created by a root-running container (op-reth wrapper), so cleanup logs
`permission denied` at the end. Harmless; the test result is already printed.
- Sandbox policy: allow `*.soliditylang.org:443`, `us-docker.pkg.dev:443`, `github.com`, and
`proxy.golang.org` before starting, otherwise you debug DNS instead of contracts.
- Stop the sandbox when done. The 16 vCPU shape bills per minute.
- Match the box to the job: the MIPS differential fuzz needs only Go and the repo and runs fine on 8 vCPU /
  16 GB; reserve 16/32 for the devstack acceptance test, which needs it.
- `sbx --cloud stop` is asynchronous. An `exec` issued straight after returns `sandbox is stopping; retry
  once it stops`; poll `sbx --cloud ls` until the row reads stopped before reusing the disk.
- For a multi-hour campaign, write a no_agent cron that polls the log, prints the result once and calls
  `sbx --cloud stop`; an unattended 16 vCPU box bills real money while nobody reads the log.