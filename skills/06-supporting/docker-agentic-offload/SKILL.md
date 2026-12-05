---
name: docker-agentic-offload
description: "Use when offloading heavy builds to Docker sandbox."
version: 1.0.0
author: Hermes Agent
license: MIT
---

# Docker Agentic Platform offload

## When to Use

Use when a job is too heavy for the local Windows host: Rust builds, devnet startup, long fuzz campaigns. For this operator, prefer the already-authenticated Docker Agentic Platform account over Simular Box for heavy builds and fuzz campaigns unless the sandbox is unavailable. Simular Box remains a fallback for quick validation.

## Current setup example (re-verify before use)

The identifiers below belong to one sandbox and can expire. The durable part of this skill is the procedure; before relying on any URL or server name, check `hermes mcp list` and a JSON-RPC `eth_chainId`.

- Platform: https://agentic-platform.docker.com (experimental); requires Docker Hub login (operator handles account).
- Sandbox ID: `sbx_001m80y0mm52zy1efa6d6n96tb2` (Medium, 4 vCPU / 8 GB, 30 GB disk).
- Devnet: Base Everest at pinned commit `689054ee`, patches #6682 then #6680, resource metering disabled, `just devnet up everest`.
- RPC via Console port forwarding: `https://8545-001m80y0mm52zy1efa6d6n96tb2.sbx.sandboxes-cloud.docker.com` (chain id `0x509f455`, client `reth/v2.8.1...base/v1.6.0`).
- Port-forward URL is public, no Docker auth: devnet use only, never put real keys on it.
- Hermes MCP servers already configured: `everest-devnet` (5 RPC tools, env `EVM_RPC_URL`), `docker-gateway` (80 tools, OAuth, mostly Notion), `sbx-control` (6 lifecycle tools, wraps local `sbx` CLI).
- `sbx` CLI v0.54.0 installed at `C:/Users/TUF-GAMING/AppData/Local/DockerSandboxes/bin/sbx.exe`, Docker login done (account `yora13`). WSL may not have `sbx` on `PATH`; invoke the `.exe` from the Windows shell or add its directory.

## Cloud access prerequisite

Cloud creation is gated by the Docker Agentic Platform pay-as-you-go subscription on the same personal account used by `sbx login`. Verify with a real create before planning a long campaign. `resource_exhausted: Sandbox creation and start are disabled for this account` means cloud access is not active, not that the requested shape is unavailable. Active compute credit does not prove access: grants can show a balance while **Active subscriptions** has no Docker Agentic Platform entry, so check that page before retrying. Test the smallest shape (2 vCPU / 4 GiB) to separate an account block from a shape restriction; the same disabled error at that size confirms account-level. Restarting an expired 16 vCPU sandbox by name also fails under that block. Activate at https://agentic-platform.docker.com/ with that account, follow **Go to Docker Billing**, complete checkout, then confirm Docker Home > **Billing** > **Active subscriptions** > **Docker Agentic Platform**. An expired 16 vCPU sandbox is not a substitute; the xl shape is `--cpus 16 --memory 32g`, and a 24-hour run needs `--ttl 24h`:

```bash
sbx --cloud run -d --new --name <name> --cpus 16 --memory 32g --ttl 24h --on-timeout stop shell
```

## Lifecycle control

For in-sandbox devnet operations (exec, cp, port publishing, container recovery, batched RPC scans), use `references/devnet-ops.md`.

Use `sbx-control` tools (or the CLI directly):
- status: `sbx --cloud inspect <id>` / `sbx --cloud ls --format json`. The `sandbox_status` MCP tool targets only the configured sandbox ID; with several cloud sandboxes present, enumerate with `sbx --cloud ls --format json` and operate by explicit `<id>` or `--name`, because the configured ID may not be the one just launched.
- stop: `sbx --cloud stop <id>`
- start: `sbx --cloud run -d --name shell/b7gkhc shell` (reuses existing sandbox; `--cloud attach` requires a PTY)
- extend TTL: `sbx --cloud ttl +2h <id>`

`--name` also restarts a sandbox whose TTL has expired: `sbx --cloud run -d --name <name> shell` reports "reusing the existing sandbox" and comes back with the same ID in seconds, keeping its workspace. Check `sbx --cloud ls --format json` for the status, restart, then extend the TTL in the same breath; the restart resets the remaining TTL to about an hour. Do not create a fresh sandbox just because the listed expiry time has passed.

`stop` takes about 6 minutes to reach `stopped`; while it is `stopping`, resume is refused. Poll `sbx --cloud ls --format json` after stopping: one call can leave a sandbox in `stopping` for minutes, and a second `stop` may be needed. While `stopping`, exec is refused and TTL is paused, so it is already not running. Do not force-remove a stuck sandbox just to change the label; removal deletes its workspace. Report the status and let the operator decide. `run -d` usually returns in seconds, but a sandbox stopped for days can sit in `starting` for tens of seconds to a few minutes, and the launch command itself may time out (180s) while the sandbox is still starting. Poll `sbx --cloud ls --format json` for `running` instead of re-issuing the launch. Resume resets TTL to ~59m, so extend it right after. Always re-verify `eth_chainId` after a lifecycle change.

**If a needed sandbox is still `stopping` and the job is time-boxed, launch a fresh dedicated sandbox with a NEW `--name` instead of waiting out the stop.** Resume is refused until the stop completes, while a fresh shape starts in seconds. Leave the old sandbox to finish stopping and keep its workspace; a fresh 30 GB sandbox is cheaper than losing the run. This is distinct from an expired TTL, where restarting the same name is correct.

## Geo-fenced targets: country exit from the sandbox

A cloud sandbox has no region flag (`sbx --cloud run` exposes only `--cpus` and
`--memory`), and its egress is not the target's country. A local DNS failure or
a failed fetch from the sandbox proves nothing about reachability.

1. Test DNS and TLS separately. A direct connection to the resolved IP with the
   correct SNI can still fail at the handshake (`tlsv1 alert access denied`),
   which is a network-layer geo-block, not a missing record. Only a successful
   fetch from an in-country exit proves the target is reachable.
2. Install Tor from Debian: allow `deb.debian.org:80` and `deb.debian.org:443`
   in the sandbox policy, run `apt-get update`, then `apt-get install -y tor`.
   The Tor Project apt key URL can 404 and is not required.
3. Run Tor as the `agent` user with `SocksPort 9050`, `ExitNodes {cc}`,
   `StrictNodes 1`, and a `DataDirectory` owned by `agent`. Running it as root
   against an agent-owned data dir fails with "Couldn't create private data
   directory".
4. Keep it alive by running `exec tor -f <torrc>` in a foreground Hermes
   background terminal. A detached `setsid nohup` or `tor --RunAsDaemon 1`
   launched through `sbx --cloud exec` dies when the exec stream closes; the
   background terminal keeps the stream open and the daemon alive.
5. Route requests through `curl --socks5-hostname 127.0.0.1:9050` so DNS is
   resolved at the exit. Verify the exit country from the host with
   `ipinfo.io/<exit-ip>/json`, not through Tor (the lookup service can 403 the
   exit).
6. The default deny-all policy blocks Tor relays and package mirrors. Add the
   exact hosts when known, or widen only the recon sandbox to `**` and remove
   the rule after the pass.
7. Tor is for recon and light checks. A persistent auth flow or a parallel race
   test belongs on an in-country VPS. Hostnames behind a second internal DNS
   layer can still return `000` through Tor even when the main host works.

## Two sandboxes or two Docker accounts without tool collisions

**The sbx CLI has exactly one active Docker account per Windows user.** Credentials sit in Windows Credential Manager under `com.docker.sandboxes-auth:sandboxes-auth:docker/auth/hub/<user>`, with a single `docker/auth/metadata/hub/default` pointer. v0.54.0 has no `--account` flag and honours neither `DOCKER_CONFIG` nor `SBX_HOME` (checked in `libexec/lib/sailor.dll`), so `sbx login` as a second account switches every `sbx` call, including the `sbx-control` bridge. Cloud port URLs are public and unauthenticated, so `devnet-<label>` bridges keep working across an account switch while lifecycle control starts answering "sandbox not found". That is the desired failure mode: loud, never acting on the wrong sandbox.

**One MCP server set per sandbox, id-pinned.** Register `sbx-control-<label>` (env `SBX_SANDBOX_ID`, `SBX_LABEL`) and `devnet-<label>` (env `EVM_RPC_URL`) per sandbox. Ports cannot collide because each cloud sandbox publishes on `https://<port>-<sandbox-id>.sbx.sandboxes-cloud.docker.com`. Never repoint a running entry at another sandbox mid-campaign; add a new entry instead.

**Register with the helper, not by hand-editing YAML:** `python3 bin/register_sbx_instance.py --label b --sandbox-id sbx_... [--rpc-url URL] [--dry-run]`. It derives the 8545 URL from `sbx --cloud ls --format json`, refuses duplicate server names, preserves the file's CRLF line endings, and backs up plus YAML-validates `config.yaml` before writing. Follow with `/reload-mcp` or a restart.

**`sandbox_resume` must resolve the sandbox name from the id.** Restart with `run -d --name <agent>/<name> <agent>`, where `name` and `agent` come from `sbx --cloud ls --format json`. A hardcoded `--name` restarts the wrong sandbox as soon as a second bridge exists.

**A second Docker account gives one live account at a time on this host.** For genuinely concurrent accounts, use a separate Windows user (own Credential Manager) or leave the second account's lifecycle in the web UI while the local CLI stays on the first. `docker-gateway` is a per-user gateway URL (`usergw-...`), so a second account needs its own entry name and an OAuth login done in a private window. To switch to the account that owns the target, `sbx logout` then `sbx login` is required: `sbx login` alone only reports the existing username. Logout hides the old account's cloud sandboxes (they are not deleted) and stops local sandboxes, so warn the operator first. A cloud ID copied from a browser session stays invisible until the CLI is on that account; `sbx --cloud inspect` returning `sandbox ... not found` means an account mismatch or a demo page, not a deleted sandbox.

## Rules

**A detached launch whose `sbx --cloud exec` stream closes before the process exits is not a failed launch.** Confirm with a short follow-up `pgrep -af '<process>'` and a done-marker read; if the child is running, do not re-issue the launch. WHY: the CLI can drop the interactive stream after `setsid nohup ... &` has already spawned the campaign, so a retry starts a duplicate job and corrupts the result markers.

**Write the build's own exit status into the done marker inside the same shell that runs it.** Use `cmd > log 2>&1; echo RC=$? > marker` on the detached child, then read both the marker and the final lines of the log. Do not infer success from the wrapper process's exit code or from a marker whose expansion you did not verify. WHY: a wrapper can exit zero after the compiler failed, so a green marker with a failed log is a false result.

**Inventory first.** Before writing a long setup block, check what the sandbox already has: `for x in git curl docker just cargo rustc forge; do command -v "$x" || echo MISSING; done`, plus `docker info`, `df -h /`, `free -h`. Install only the missing pieces. If a reused sandbox is nearly full from unrelated workspaces, create a fresh dedicated sandbox instead of deleting existing project directories; those directories can be other campaigns. Why: deleting another job's workspace to make room is destructive and a fresh 30 GB shape is cheaper than recovering lost work.

**Before creating a new sandbox for a project, list and inspect stopped project-named sandboxes first.** `sbx --cloud ls` can show a stopped sandbox from a previous session with the same repo already cloned, the Rust target warm, the Docker images pulled, and a 16 GB / 8 vCPU shape. Reuse it by ID or name; rebuilding the same target in a fresh sandbox wastes far more time than checking. `sbx --cloud exec <id> bash -lc '<commands>'` needs the explicit shell wrapper; a bare command string is treated as a path and fails with `no such file or directory`. Check `df -h` and `docker images` inside before deciding to rebuild or pull again.

**On a fresh cloud account the network policy is uninitialized and every exec fails with `global network policy has not been initialized`.** Initialize both scopes once: `sbx policy init balanced` for the host and `sbx --cloud policy init balanced` for cloud, then widen per sandbox with `sbx --cloud policy allow network "<host>:443" --sandbox <id>`. The balanced default blocks, among others, `go.dev`, `storage.googleapis.com`, `binaries.soliditylang.org`, `deb.debian.org`, `us-docker.pkg.dev` and `crates.io` mirror hosts, and the block surfaces as a DNS resolution error inside the sandbox that reads like the site is down. Add the exact host before concluding a tool cannot be installed.

**Install Go without go.dev by pulling the toolchain module.** `https://proxy.golang.org/golang.org/toolchain/@v/v0.0.1-go1.24.6.linux-amd64.zip` is a normal module zip; unzip it and run `<dir>/golang.org/toolchain@v0.0.1-go1.24.6.linux-amd64/bin/go`. `yq` (mikefarah build) and foundry come from GitHub release assets the same way. When the image's apt has no `zip` package, a python `zipfile` shim that takes the file list from argv (not stdin) satisfies scripts that call `xargs zip -9 -oX --quiet <out> <files...>`.

**apt still installs from cached indices while `deb.debian.org` is unreachable.** `apt-get update` prints connection warnings, then `apt-get install -y gcc make` succeeds; only packages absent from the cached lists (`zip`, `libclang-dev`) report `no installation candidate`. Try the install before assuming the image has no package path, and take a prebuilt binary from a container registry when a dev package truly cannot be installed (for example an `op-reth` binary out of the OP Labs image instead of building Rust, whose `bindgen` needs `libclang`).

**Create working directories under `/home/agent`.** The exec user is `agent`; `/` is not writable (`mkdir /work` -> Permission denied), and the home is persisted across stop and resume.

**Keep destructive cleanup out of the command that carries the deliverable.** A `docker rm -f` chained after `docker cp` turns the whole command into an approval prompt; if the prompt times out, the copy never runs. Do the copy first and clean up in a separate call.

**Size the sandbox to the compiler, not the checkout.** Cloud shapes include `micro` (1 vCPU / 2 GiB), `small` (2/4 GiB), `medium` (4/8 GiB), `large` (8/16 GiB) and `xl` (16 vCPU / 32 GiB). A single Solidity standard-json for a 1.6 GB contracts project reached 9 GB RSS and was SIGKILLed on the 16 GiB shape; the xl shape finished the same build in roughly 14 minutes. Create a dedicated one with `sbx --cloud run -d --name <name> --cpus 8 --memory 16g shell`. A bare memory number is read as bytes and rejected, so write `16g` or `16384m`. A fresh plain `shell` kit has git but no Rust or C build tools; before a Rust build install `build-essential clang cmake pkg-config libssl-dev m4` and rustup, because crates that wrap GMP need `m4` available at configure time. In `sbx --cloud exec <id> bash -lc`, rustup's cargo is not on PATH, and `HOME` can still be the host Windows home (`/c/Users/...`) even though the toolchain lives under `/home/agent`. Set both explicitly with `HOME=/home/agent PATH=/home/agent/.cargo/bin:/usr/local/bin:/usr/bin:/bin`; do not build PATH from `$HOME`. The kit also has no node/npm; when the target needs Hardhat, install with `sudo apt-get update && sudo DEBIAN_FRONTEND=noninteractive apt-get install -y nodejs npm`, but for a Node CLI with a version floor install the official `.tar.gz` release from nodejs.org (`tar -xzf`; the kit has no `xz`) and `npm install -g --prefix <dir> <pkg>`, exporting both the Node `bin` and the prefix `bin` in the same `sbx --cloud exec` script that runs the tool. WHY: a native solc process can be SIGKILLed by the 8 GiB shape while the same suite passes on 16 GiB, and a missing toolchain otherwise looks like a project failure.

**Before running a build with many small files (Rust, Go, npm) locally or
before offloading it, check whether the local WSL filesystem is the real
bottleneck.** Run the build from native ext4 inside WSL, not from a drvfs
mount such as `/mnt/e`; copy the repo to `/home/<name>` first. Why: build
scripts that create many small files can sit in disk sleep for many minutes on
drvfs while the same build finishes normally on ext4, and that stall is easily
mistaken for a need for more RAM or a bigger cloud sandbox. Let rustup honour
the repo's `rust-toolchain.toml`; it installs the pinned nightly and wasm
targets automatically.

**Decide the switch on CPU time, and export the working tree before killing anything.** When a local drvfs build looks slow, check whether it is advancing (compiler children rotating, artifact timestamps moving) before moving it to the sandbox: a sandbox rebuild is a full cold build, so switching mid-build only pays when the local one is genuinely blocked. If it is, save the tested change as a patch first (`git diff -- <paths> > <patch>`), then clone the pinned commit inside the sandbox and `git apply` it, so the sandbox exercises the same code instead of a retyped copy. WHY: killing a progressing build discards the only build state you had, and a hand-retyped test can silently differ from the reviewed one.

**For a Java/Maven project, install the JDK and Maven explicitly; the fresh shell kit has neither.** Adoptium's API is often blocked, so pull the Temurin 25 Linux tarball from its GitHub release; Maven from Maven Central. Before building a published source snapshot, inspect the pom for `system`-scope jars, generated OpenAPI `<inputSpec>` files and proprietary packages (for example `CryptoServerAPI`/`CryptoServerCXI`): missing entries mean the snapshot is not buildable, not that the sandbox is broken. Do not stub proprietary crypto jars to force a green build. Recipe and exact commands: `references/java-maven-build.md`.

**For a Rust workspace, prove the reviewed crate with `cargo test -p <crate>` before any full workspace build.** Clone at the pinned commit, let rustup honour `rust-toolchain.toml`, launch detached with a log and a done marker. WHY: a crate-level test validates the security review with a fraction of the dependency graph, while a full workspace build pulls unrelated heavy crates and can fail for reasons outside the audited code.

**When reusing a persistent sandbox clone, hash-check the files under test against the local reviewed copy before running.** `sha256sum` the modules you are about to exercise on both sides; equal hashes let the test result transfer, a different hash means the sandbox is on another commit and the test covers different code. WHY: a sandbox named for the project can survive for days and sit on a different checkout than the extraction you reviewed.

**Extract compact results inside the sandbox before copying generated artifacts back.** For large evidence files or build outputs, write a small parser next to the artifact that filters to the facts needed for the report, copy only that compact JSON, and keep the full artifact path as the verifiable handle. WHY: `sbx --cloud cp` of a tens-of-MB file can outlast the command timeout, so a retry spends time without producing new information.

**Batch test-file edits before uploading to the sandbox.** `sbx --cloud cp` resets the source file's mtime, so every copied Rust file triggers a crate rebuild; a mid-size `clementine-core` test build took about 50 seconds per iteration. Make all independent test additions in one local pass, copy once, then run the combined filters. WHY: iterative one-file uploads spend the session waiting on recompiles instead of testing.

**For a Rust crate whose DB tests need Postgres, start a throwaway cluster as the exec user and run the test with its cargo feature.** The Debian `postgresql` package can install binaries without init scripts or a `postgres` role, so `service postgresql start` fails. Use `initdb -D /home/agent/pgdata -U agent --auth=trust`, create `/var/run/postgresql` owned by `agent`, start with `pg_ctl`, and grant the test role `CREATEDB`. A filtered `cargo test` reporting `0 tests` often means the test module is behind `#[cfg(feature = "...")]`, not that the filter is wrong: check the parent `mod.rs` and rerun with `--features <name>`. The same missing feature can fail compilation with E0433 `cannot find crate::states` or `crate::tx_sender`; that is a feature-gate symptom, not a broken clone. Full recipe, concurrency pattern, state-machine snapshot pattern and the narrow-trait refactor that makes a concrete RPC client mockable: `references/rust-db-tests.md`. For a full-flow claim that needs bitcoind, use `references/rust-integration-tests.md`. WHY: DB-backed tests are the only executable proof for unique-index and session-lifecycle claims, and a missing feature makes a valid test look absent.

**A long `cargo test` launched from `execute_code` dies with the cell's ~300s cap.** Write the command to a script file, launch it with `setsid nohup script > log 2>&1 < /dev/null &`, put `echo $? > done` inside the script, and poll the log plus marker. When nested `sbx --cloud exec ... bash -c '...'` quoting strips inner single quotes, base64-encode the script and `base64 -d` it inside the sandbox. WHY: the test process is killed with the cell, and a mis-quoted launch runs `cd`/`cargo` as separate words and reports "No such file".

Also verify the TARGET is analysable by the engine before downloading a large toolchain: check its architecture/format (`readelf -h` for `e_machine`, or the tool's own doctor/probe) first. A rejected format makes the whole download wasted time, and the rejection is usually non-retryable and independent of tool versions. If `forge` is missing, install it with `curl -L https://foundry.paradigm.xyz -o /tmp/foundryup.sh && bash /tmp/foundryup.sh && ~/.foundry/bin/foundryup`, then export `PATH=$HOME/.foundry/bin:$PATH` in every `sbx --cloud exec` shell.

**For a Foundry repo with npm dependencies, install project dependencies inside the sandbox before trusting a green build.** Inventory node/npm first; when present use `npm install --no-audit --no-fund --ignore-scripts` in the clone, then `forge build`. Launch the full suite and the deeper invariant campaign sequentially in one detached script with a done marker per stage, and stop the sandbox after collecting the logs. WHY: a build without project deps can look healthy while tests fail at import time, and a single marker cannot distinguish which stage produced the result.

**The sandbox shell opens in `/home/agent/workspace`, not `/workspace`.** Use that path for clones, `sbx --cloud cp` destinations and log files. A full disk is often Docker build cache or a Rust `target/debug/incremental` tree: check `du -sh target/debug/incremental` and the top-level logs, delete the incremental directory (safe, it only slows the next build) and stale logs, then run `docker builder prune -f` and re-check `df -h /`. A linker failure `error: linking with cc failed` with no compiler diagnostic at 100% disk is usually ENOSPC; read `df` before debugging the code or creating a new sandbox.

**Copy fuzz harnesses in and grep their run counts out.** Write the `.t.sol` locally, `sbx --cloud cp <local>.t.sol <id>:<repo>/test/`, then run `sbx --cloud exec <id> bash -lc 'export PATH=$HOME/.foundry/bin:$PATH; cd <repo> && forge test --match-contract <Harness> --fuzz-runs N > <log> 2>&1; echo RC=$?; grep -E "testFuzz_" <log>'`. WHY: a harness that extends an existing test contract also reruns that suite's inherited tests, so the total test count can look healthy while your fuzz case did not run.

**When `forge test --summary` omits an aggregate line, compute the totals from per-suite rows.** Count `Suite result: ok.` rows and sum numeric fields `$4` (passed) and `$6` (failed) from each row with a small shell loop for example `awk "/Suite result: ok/{s++;p+=\$4;f+=\$6} END{print s,p,f}" <log>`. For invariant campaigns, sum every `calls: N` value in the `-vv` output to report total calls, alongside runs and depth. WHY: quoting only the last suite's "5 passed" understates a full campaign and makes a negative result unverifiable.

**For a third-party Foundry repo with node dependencies, follow `references/foundry-repo-build.md`.** WHY: npm workspaces, case-sensitive import paths and newer Foundry revert encoding each break a first compile, and the ordered workaround avoids a full retry cycle.

**When fetching one commit by SHA with `git init` + `git fetch --depth 1 origin <sha>`, re-pin submodules from the superproject gitlink before compiling.** A submodule can check out its configured branch head instead of the recorded commit, so an import that exists in the gitlink is missing and the compile looks like a broken repo. Read `git ls-tree HEAD <submodule-path>` for the expected SHA, then inside the submodule run `git fetch --depth 1 origin <sha> && git checkout FETCH_HEAD`. WHY: a shallow single-commit fetch has no submodule history to resolve the gitlink, and an import-time error is harness state, not a finding.

**Install the control CLI before treating the sandbox as automation-ready.** If `winget install -h Docker.sbx` stalls on a slow release download, fetch `DockerSandboxes.msi` from the vendor's GitHub releases directly and install it with `msiexec.exe /i <msi> /quiet /norestart`; binaries land in `%LOCALAPPDATA%/DockerSandboxes/bin` and may need an absolute path until a new shell refreshes PATH. Operator performs the one-time `sbx login`; after that lifecycle control is fully automatic.

**Expose every endpoint the PoC needs from the host.** A running service inside the sandbox is not reachable just because the sandbox is attached to MCP. Publish each port with `sbx --cloud port publish <id> <port> --json` and probe the returned URL with a JSON-RPC call before handing it to a PoC; a devnet typically needs both the L2 port and its L1 port.

1. Verify RPC first with a plain `curl` JSON-RPC `eth_chainId`. `Port unavailable` means nothing is listening in the sandbox, not an MCP problem.
2. If the sandbox is empty, install toolchain inside it: rustup, `just` from just.systems, foundryup, build deps (clang/cmake/pkg-config/libssl-dev). Then clone base/base at pinned commit, apply #6682 before #6680, strip `--builder.enable-resource-metering`, run `just devnet up everest`. Docker daemon inside the sandbox must be up.
3. `everest_rpc_mcp.py` is a stdio bridge with `rpc_call`, `devnet_status`, `eth_call`, `send_raw_transaction`, `transaction_receipt`. Change endpoint by re-adding the server with a new `EVM_RPC_URL`, never by editing code.
4. `config.yaml` is what persists: new sessions auto-load those tools at startup. In an already-open desktop session the tool index can stay stale. A gateway-side reconciliation is scriptable: `hermes gateway attach --json` returns a WebSocket `url`, `protocol` and a single-use `ticket`; dial with subprotocols `[protocol, "hermes-gateway-ticket."+ticket]` and send JSON-RPC `{"jsonrpc":"2.0","id":1,"method":"reload.mcp","params":{"confirm":true}}` (Node's global `WebSocket` suffices). It may answer `no server changes` and still not refresh the open session's tools. Say so plainly and give the operator the single literal `/reload-mcp` if they need it immediately; never inject the slash command through desktop UI automation and never loop on retries.

**Automate routine setup and control for this operator.** Register CLI wrappers as MCP servers in `config.yaml` so later sessions inherit them, and look for a programmatic path (CLI, gateway RPC, MCP registration) before handing a routine step back to the operator. Hand back only account, consent, phone-verification and secret steps that genuinely require them.
5. The Docker MCP Gateway only exposes servers listed under YOUR SERVERS in the web UI. It does not control sandboxes; do not expect sandbox/SSH tools from it.
6. SSH alternative: install `sbx` CLI (`winget install -h Docker.sbx`), `sbx login`, `sbx --cloud setup ssh`, then `ssh -N -L 8545:127.0.0.1:8545 <SANDBOX_ID>@sbx_cloud`. Operator handles login.

**For an ExploitBench v8-r1 repro, do not pull the 20-23 GB image into a 30 GB sandbox.** Extract the needed `/rlenv` and LLVM files straight from OCI blobs and run the MCP server directly. Recipe plus the grade-client pattern: `references/exploitbench-selective-image.md`.

**For a browser-exploit PoC that needs a real Chrome build, use a dedicated shell sandbox rather than the host.** Install Chrome for Testing plus Xvfb and serve the page locally; recipe, beacon capture and the `/proc/<pid>/maps` base check: `references/browser-exploit-vm.md`.

## Validation

Confirm with `devnet_status` (chain id, block number, gas price, client version). Only then run PoCs. Never test against the public sequencer endpoint.
