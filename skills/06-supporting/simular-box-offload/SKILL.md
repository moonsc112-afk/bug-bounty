---
name: simular-box-offload
description: "Use when offloading heavy bounty builds to cloud sandboxes."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [bug-bounty, simular, box, mcp, offload, foundry, slither]
    related_skills: [evm-bounty-source-audit, hermes-agent]
---

# Simular Box offload

Simular Box = persistent cloud Linux desktop (Chrome + terminal + /workspace) for agents, reached through one remote MCP server `https://mcp.box.simular.ai/mcp` (OAuth). Use it to run heavy bug-bounty jobs (forge fuzzing, builds, slither, recon, agent pipelines) off the user's PC.

## When to Use

- User asks to run heavy audit jobs (fuzzing, builds, scans) without loading their PC.
- User mentions Simular Box / box.simular.ai, or `mcp_box_*` tools.
- Long-running campaigns that should continue while the laptop is closed.
- User asks whether a hosted agent or cloud-computer service can replace or match Simular Box for offload.

## Offload decision — proactively remind the user

User's standing request: when a repo/file/job is big or heavy for their PC (16 GB RAM, WSL capped 6 GB, C: nearly full), present cloud alternatives WITH a recommendation before running it locally — don't silently peg the PC.

For this operator, heavy builds and fuzz campaigns now go to the already-authenticated Docker Agentic Platform account (see `docker-agentic-offload`); list Simular Box as a fallback for quick validation unless that sandbox is unavailable.

Triggers: large monorepo / many deps, Solana/Rust builds, fuzz campaigns > ~10 min, recon at scale, anything that would peg CPU/RAM or fill C:.

| Alternative | Free specs | Best for | Limit |
|---|---|---|---|
| Simular Box (default) | 2 vCPU/4 GB, 50 h/90 d; paid $0.20/h 4 vCPU/8 GB | persistent agent-driven campaigns: EVM fuzz/build/slither | 4 GB tight for big Rust builds |
| LightVela (hosted Hermes Agent) | 1-month trial, 2 vCPU/8 GB/50 GB and 4,500 credits (~45 M tokens); paid $6.5-23/mo | browser-driven Linux desktop with terminal for ad-hoc builds/scans when an account already exists | no public MCP/API documented; desktop is read-only until *Take control* in the browser; model calls burn credits; verify package install and outbound network inside the actual VM |
| BoxLite Cloud (boxlite.ai; runtime OSS, Apache-2.0) | promo credits (tweet claimed ≈$100 at intro — volatile state, re-verify; vendor claims up to 4 vCPU/32 GiB, ~10 GiB disk per microVM) | jobs Simular free cannot hold: big-RAM builds (cargo build-sbf), long agent pipelines | not yet onboarded; ToS bans making credit-burning the workload's point — run `promo-deal-verification`'s credit-clause check before promising it |
| Colab free | ~12 GB RAM, T4 (dynamic quota, cooldowns) | burst Solana builds, hashcat / small LLMs on GPU | ephemeral; stops when tab closed; ≤12 h; background only on Pro+ $49.99 |
| Kaggle | ~30 GB RAM, P100 or 2×T4 (30 h/week), 20 GB persistent | free unattended batch via "Save & Run All" (≤12 h) | phone verification for GPU/internet |
| Docker Agentic Platform | $25 free credits; Micro 1 vCPU/2 GB up to XL 16 vCPU/32 GB, Medium 4 vCPU/8 GB | cloud sandbox kits (shell, hermes-agent, claude, codex) for builds/devnets; has an MCP Gateway endpoint like Simular Box | first `sbx --cloud run <kit>` needs human Docker Hub sign-in; gateway sits behind a feature flag; Hermes absent from documented client list but OAuth verified to work; gateway tools may expose no sandbox control |

LightVela's Cloud Computer is a per-Bot Linux Xfce desktop reached through Explore → Management → Cloud Computer; its managed DeepSeek Harness Labs explicitly disallow arbitrary package install, custom plugin upload and raw network ports, so do not transfer that restriction to the Hermes desktop without checking it. Messaging-channel control of that Bot is an indirect bridge, not a tool-call replacement for `mcp_box_*`.

GPU helps hashcat/LLM work only — forge/Echidna are CPU-bound. Colab/Kaggle facts verified Nov 2026 (Google FAQ + user measurements). Credit-based offers are volatile state: re-verify specs/promo before recommending, and vet the ToS promo-credit clauses per `promo-deal-verification`.

## Windows-only validation

Simular Box and the Docker Agentic Platform templates are Linux. Neither can execute a Windows MSI or PE, so do not schedule a Windows installer test there and wait for Wine to approximate it. Windows Installer service context and `CreateProcess` search order are the thing under test.

Use a private GitHub repo with a `windows-latest` workflow for the cloud Windows runner: checkout, download the installer, build the marker payload with `csc.exe`, run `msiexec /qn /l*v`, and upload markers plus log as artifacts. Pushing `.github/workflows/*` requires the `workflow` OAuth scope. A token with only `repo` is rejected with `refusing to allow an OAuth App to create or update workflow`. Check `gh auth status`, then run `gh auth refresh -s workflow` and have the operator approve the device code at `https://github.com/login/device`.

The runner is an administrator, so a marker proves the elevated custom action resolved the planted binary; it does not prove the standard-user UAC path. Confirm that in a disposable Windows VM before reporting the LPE.

## Access paths

1. **Session tools** `mcp_box_*` — available after `/reload-mcp` or a new chat once the server is configured and authenticated.
2. **Direct client (no reload needed)** — `scripts/boxmcp.py` (stdlib only) speaks MCP Streamable HTTP using Hermes' stored OAuth token at `$HERMES_HOME/mcp-tokens/box.json`; auto-refreshes via the token endpoint. Never print tokens.
   ```python
   import sys; sys.path.insert(0, r"<skill_dir>/scripts")
   import boxmcp
   boxmcp.call("box_ensure")                      # wake
   boxmcp.call("shell", {"command": "...", "timeout_s": 300})
   boxmcp.call("box_hibernate")                   # save credits when done
   ```
   HOME in the script is this host's Hermes home; adjust if the profile moves.

3. **Colab and Kaggle have official programmatic access; browser login is only the fallback.** Before telling the operator a platform cannot be connected automatically, check the vendor's official API/MCP docs: absence from the local tool catalog or connector list is not evidence of absence. Colab exposes `colaboratory.googleapis.com` (REST v1/v1beta plus an MCP server at `https://colaboratory.googleapis.com/mcp` with `create_runtime`, `create_session`, `execute_code`, ...); Kaggle exposes an API token and CLI (`kaggle kernels push`). Register Colab with `hermes mcp add colab --url https://colaboratory.googleapis.com/mcp --auth oauth` inside a PTY, because a piped non-PTY run that answers "continue without authentication" saves `auth` as none. For interactive `hermes mcp add`/`login` prompts, submit the answer and poll; if the prompt stays open on this Windows host, send a bare carriage return with `write(data='\r')` before retrying the same answer. Google's MCP server rejects dynamic client registration, so the operator must create an OAuth client in their own Cloud project and complete one consent before tool calls work. Never ask for or paste client secrets in chat. Account, token, phone verification and consent steps belong to the operator. If the API path is not authorized yet, check the vault, open the site, and hand short numbered login steps instead. Prefer Kaggle for unattended batch work and Colab for short checks; in Kaggle the notebook's Internet setting must be On or cloning fails. See `references/colab-kaggle-access.md` for setup and the pinned-repo scaffold.

4. **Docker Agentic Platform's MCP Gateway is a remote MCP like Simular's**, but its documented client list is SBX, Claude Code, Codex CLI, Cursor, VS Code and MCP Inspector; Hermes is not listed there, but treat the list as untested, not as a hard block: registering the gateway with `hermes mcp add <name> --url <gateway-url> --auth oauth` and completing one human consent has been verified to work. The real constraint is the tool inventory. The gateway URL is shown on the platform's MCP page only after at least one server in that page's server list is connected; the "Add a server" field registers new servers and is not where the gateway URL is copied from. Say this explicitly when the operator asks which field is meant. Do not echo secrets. A sandbox's RPC port is NOT published to this host just because it is attached to MCP - reaching it needs an SSH tunnel or a hosted endpoint. Read the discovered tool inventory before assuming the gateway controls the sandbox: it exposes only servers connected in that platform's own UI, so a successful connection that yields only third-party productivity tools gives no sandbox or RPC control. For sandbox start/stop, TTL and devnet bring-up on that platform, load `docker-agentic-offload`.

5. **For a devnet RPC inside a container, register a stdio MCP bridge, then verify the handshake before trusting the endpoint.** Register with `hermes mcp add <name> --command python3 --env EVM_RPC_URL=<url> --args '<bridge.py>'`; `hermes mcp list` showing the tools proves registration and the `initialize`/`tools/list` exchange proves the server runs. It does NOT prove the RPC URL is reachable - probe that separately with a JSON-RPC `eth_chainId` call. New servers need `/reload-mcp` or a new session. See `references/cloud-devnet-rpc.md` for the full bring-up and port-forward sequence.

## One-time setup (already done on this host)

```bash
npx -y @simular-ai/box@1.2.1 connect --client hermes --yes   # writes mcp_servers.box
hermes mcp login box    # opens browser; USER must sign in + click Allow
```

- OAuth callback times out after ~13 min — tell the user to complete sign-in immediately, then poll the background process.
- If the browser shows an invalid-client error, set `cimd: false` under the server's `oauth:` block (dynamic client registration fallback).
- Verify: `hermes mcp test box` (37 tools).

## Box facts (free tier, verified)

- Ubuntu 24.04, 2 vCPU, 3.8 GB RAM — desktop eats ~2.8 GB, only ~0.9–1.7 GB available, **no swap and it cannot be added** (`sudo swapon /swapfile` → `Invalid argument` inside the container — do not retry it): a `via_ir` build of a 102-file tree still finished in ~76 s and an invariant run of ~100k calls in ~60–75 s on that budget, so work within it rather than pre-emptively stripping `via_ir`. 20 GB disk. Paid tier $0.20/h = 4 vCPU/8 GB.
- User `user` has **passwordless sudo**; git, node, python3 preinstalled; no pip until `apt-get install python3-pip python3-venv`.
- `shell` tool: persistent session (cwd/PATH carry across calls), `timeout_s` default 120, **max 600**; a timeout resets the session. For longer jobs: `nohup ... &` + poll, or chunk the work.
- Free plan: 50 box-hours / 90 days, burns while awake → **hibernate when done** (wake ~20 s). Hibernation preserves your session, not a guarantee of the workspace: a box can come back re-imaged or on a new image version. On every wake run `ls /workspace`, `which scarb forge snforge`, and `df -h /` before planning a build, because a previous session's repo, toolchain or free disk may be gone. The 20 GB disk also fills with old audit workspaces (94% used observed), which is not enough for a fresh clone plus a test target, so check free space before choosing the box over the host. WHY: assuming the workspace survived turns the wake cycle into missing-path debugging instead of the job.
- Installed & persistent: Foundry (`~/.foundry/bin`, check `forge --version` on the box, 1.9.x and 1.10.x both observed), slither 0.11.6 (`~/venv/bin/slither`), Echidna 2.4.0 (`~/.local/bin/echidna`), solc 0.8.30 via solc-select (`~/venv/bin/solc`). One PATH for all: `export PATH="$HOME/.local/bin:$HOME/venv/bin:$HOME/.foundry/bin:$PATH"`. Solana/Rust toolchain NOT installed — 4 GB is tight for `cargo build-sbf`; recommend paid 8 GB tier for that. A fresh image may lack Medusa, crytic-compile and solc: probe with `which` first, then install medusa from the release tarball (`medusa-linux-x64.tar.gz` on Linux x64, not a bare binary), solc static binary, and `pip3 install --break-system-packages crytic-compile`.
- For a Rust E2E fallback (`starknet-os` or another 8 GB/40 GB box), install rustup, `protobuf-compiler`, the harness's `bitcoind` release and its `postgresql` role/database inside the box. Use `CARGO_PROFILE_DEV_DEBUG=0` and `RUSTFLAGS='-C debuginfo=0'`; a 40 GB overlay can still fill with `target/` plus existing workspaces, so remove only `target/`, keep the same flags, and run the test detached because the box MCP call caps at 300 s. For Clementine, the canonical E2E requires `--features automation,integration-tests` and the full module path with `--exact`; `integration-tests` alone can list `0 tests`. A filter such as `mock_citrea_run_truthful` also matches the slower manual-reimbursement test. Warm-cache canonical and optimistic-payout runs were about 102 s and 85 s; the negative-path cases `mock_citrea_run_malicious` and `mock_citrea_run_malicious_after_exit` were about 109 s and 98 s, and `test::full_flow::tests::test_happy_path_1` was about 91 s. The exact Postgres, bitcoind, feature and filtered-test recipe is in the Rust integration-tests reference of the `docker-agentic-offload` skill. Hibernate when done.
- **When `box_shell` fails with `No space left on device` while writing its own `/tmp` wrapper, launch the desktop terminal instead of retrying the shell.** Use `box_computer_act` with `launch_app` `xfce4-terminal`, click the terminal element, type `rm -rf <repo>/target && df -h /workspace`, and press Return. Remove only the generated `target/`, never another workspace, then resume `box_shell`. WHY: the shell tool must stage a script under `/tmp`, so a full overlay makes every shell call fail before it can run the cleanup command.

## Exposing Box execution to remote MCP clients

When a browser/cloud client (Gemini Apps Developer Mode, hosted agent) must run heavy jobs, expose a curated Box-backed tool through the HTTPS MCP bridge instead of any host shell or file tool.

- Keep the remote surface at `hermes mcp-serve --tools-only` plus an explicit allowlist. Never put the default messaging bridge behind a public URL: the URL is a bearer credential for reading conversations and sending messages as the operator's accounts.
- To add execution without touching the host, run one stdio MCP server that forwards the Hermes child's `tools/list`/`tools/call` and implements an extra `run_forge_test` via `scripts/boxmcp.py`. Copy and edit `templates/unified_mcp.py`; the full setup, validation rules and smoke tests are in `references/remote-mcp-bridge.md`.
- `run_forge_test` writes caller-supplied Solidity into a fresh `/workspace/gemini-*` directory, clones forge-std, calls `box_ensure`, and runs an allowlisted `forge build`/`forge test` command with a bounded timeout. Return head+tail of output; never expose arbitrary shell.
- Verify `tools/list` through the public URL after adding a tool: the client caches schemas and needs an explicit Sync in its Tool schemas tab.
- Pitfall: stopping the `npx supergateway` background session can leave its child Node process holding port 8123. Check `netstat -ano | grep :8123` and kill that PID before restarting, or the new gateway dies with `EADDRINUSE`.
- Pitfall: the tunnel URL and its random path segment are the only auth for a browser client. Keep the full URL private, and hibernate the box when the work ends.

## Proven workflow (EVM)

When a task mixes local reading with a box job, LAUNCH THE BOX JOB FIRST (detached, with a
liveness check) and do the local reads while it runs - the install/build/scan is the long pole and
overlapping it costs nothing. Poll it with short reads between local steps, and hibernate once the
results are in.

- **Transferring a LOCAL project (not a repo):** `tar czf poc_src.tgz src test foundry.toml` (a ~600 KB src tree → ~91 KB tgz → ~123 KB base64, comfortably one `write_file` call) → on the box `base64 -d f.tgz.b64 > f.tgz && tar xzf f.tgz -C project && git clone --depth 1 https://github.com/foundry-rs/forge-std lib/forge-std`. A project that vendors its deps inside `src/` (remappings pointing into `src/@openzeppelin/…`) needs forge-std and nothing else.

- **Node/Hardhat projects (yarn.lock, no foundry.toml) need a LOCAL install.** The box's global node
  prefix is root-owned, so `npm i -g <pkg>` fails EACCES and a later `npx <tool>` refuses the
  non-local install (Hardhat: HHE22 "Trying to use a non-local installation"). Install locally and
  call the binary by path: `npm install --no-audit --no-fund` (works even when the repo ships only a
  yarn.lock) → `./node_modules/.bin/hardhat compile` → `slither . --filter-paths
  "node_modules|tests|utils" --exclude-informational --exclude-low`. Slither itself installs with
  `python3 -m pip install --break-system-packages slither-analyzer` (user install → `~/.local/bin`).
  Run install+compile+scan as ONE detached script with a done-marker file: the install is the slow
  part and a failed early step otherwise leaves the later steps silently skipping.

- **Foundry project with `libs = ['node_modules']` and GitHub-URL deps: prefer the box over the
  Windows workaround.** On Linux the package manager resolves git dependencies itself, so a plain
  `npm install --no-audit --no-fund --ignore-scripts` inside the cloned repo completes — no
  separate registry-only `package.json`, no manual dep clones, no remapping guesswork. If Foundry
  is missing from the image, install it with `foundryup` (download the official installer script
  first, then execute it as a separate step). Slither resolves its OWN compiler: for a pinned
  `solc_version` run `solc-select install <ver> && solc-select use <ver>` before `slither .` —
  forge having downloaded that solc does not put it on slither's path. `slither .` auto-detects
  the Foundry project, so no explicit target path is needed.

box_ensure → `git clone --recursive --depth 1 <repo>` in /workspace → `forge build` → `forge test --fuzz-runs N` → `slither . --filter-paths 'lib/|src/test/'` → box_hibernate. Benchmark on solmate: build 6.5 s; 5000-run fuzz suite 45 s; slither 77 contracts/102 detectors 24 s; Echidna invariant campaign 100k calls/seqLen 50 in 37.5 s (~2.7k calls/s, 2 workers) — demo harness in /workspace/echidna-demo (ghost-accounting conservation over mint/burn/transfer/transferFrom/approve; template in templates/).

## Pitfalls

- **When refreshing a project on the box, extract into a fresh directory instead of deleting the old one.** A recursive delete inside a `shell` call is treated as a destructive action and stalls the workflow until the operator explicitly approves it; a new directory name avoids the round-trip. WHY: box projects are disposable scratch space, so versioning by directory is cheaper than an approval prompt.

- **The box MCP client caps ONE call at 300 s, and the box shell serialises calls.** A `sleep`-based
  poll must stay under ~250 s; if it does time out client-side, the poll keeps running server-side
  and silently queues your next call, so a second long sleep times out too. Recover with a SHORT
  status command (no sleep) - it returns as soon as the earlier one drains. For long campaigns:
  launch detached (`setsid nohup bash -c 'for i in ...; do forge test ... > chunk_$i.log; done' &`),
  prove liveness once, then poll with short reads of the chunk logs / a done-marker file.

- **A cloned repo needs the same submodule/remapping repair as the host before the box can build it.** A `--recursive` clone still leaves an SSH submodule URL unresolvable and a `remappings.txt` whose last line has no trailing newline: rewriting the URL to HTTPS + a forced `--init` and a python rewrite of the remappings (never `printf >>`, which concatenates onto `solmate/=lib/solmate/src/`) are prerequisites on the box too. Apply them before the small-suite validation step; see evm-bounty-source-audit § Foundry project setup.
- A gitignored `lib/` makes a clean clone uncompilable even when `forge build` looks fine. Read the repo's `justfile`/README for its dependency recipe and run the pinned `forge install --no-git ...` with every pinned commit before `forge test`; otherwise the first test dies on `Source lib/forge-std/src/Vm.sol not found`. Never substitute latest versions for the repo's pinned SHAs.
- If a multi-dependency `forge install --no-git` aborts on a nested submodule, finish the remaining libs manually at their exact pinned SHAs: `git init`, `git remote add origin <url>`, `git fetch --depth 1 origin <sha>`, `git checkout FETCH_HEAD`. WHY: forge's recursive submodule step can fail on broken submodule metadata while the pinned dependency commit itself is still reachable.
- **A full `forge build` can be SIGKILLed on the 4 GB box while a targeted suite still passes.** A large tree died with `solc exited with signal: 9 (SIGKILL)` during mass compilation, yet `forge test --match-path test/<File>.t.sol --fuzz-runs N` compiled its own import graph and ran green. Validate the specific suite, record the full-build failure as a tier limit, and only move to the 8 GB tier if a full build is actually required.
- **A Scarb test build can exceed an 8 GB box while `scarb build` passes.** A Cairo staking test target peaked at 6.88 GB and was SIGKILLed; `RAYON_NUM_THREADS=1` and `MALLOC_ARENA_MAX=2` did not lower the peak. In a disposable copy, remove the `unstable-add-statements-*-debug-info` profile flags, set `inlining-strategy = "default"`, and set `panic-backtrace = false`. Peak fell to 5.93 GB and `snforge test` completed with 329 passing tests. Disclose the profile change as a test-environment workaround, never as a source fix.
- **When `vm.ffi` fails with `cast: command not found` on a Windows host, fix the spawned shell's PATH instead of the test: forge can spawn WSL bash whose PATH lacks `~/.foundry/bin`, so add a `cast` wrapper on that shell's PATH that execs the native `cast.exe` via its `/mnt/c/...` path and rerun the suite.**
- Old repos using `testFail*` all fail under forge 1.9 (convention removed) — exclude with `--no-match-test 'testFail'`; not real bugs.
- Unbounded-array fuzz tests can fail with huge-gas counterexamples (harness OOG artifact) — inspect before treating as a finding.
- Never put mainnet keys with funds on the box; burner/testnet keys only.
- Check program terms/NDA before cloning private code to third-party cloud; public repos are fine.
- Fuzz/recon output can be megabytes (counterexample calldata) — grep/tail on the box, don't pull raw dumps into context.
- Echidna: pass the explicit `.sol` file (`echidna Harness.sol --contract X`); directory mode `.` can fail with "contract not found". crytic-compile restricts `--allow-paths` to the target dir — copy imported sources in locally instead of `../` imports. `testLimit` counts total calls, not sequences. Foundry 1.9 compiles with the embedded `solar` by default, but a project that PINS `solc_version` makes forge download that exact compiler itself (a pinned 0.8.24 compiled 102 files unattended) — so a pinned foundry.toml needs no solc-select step; Echidna still needs solc-select's solc on PATH.
- solmate ERC20 has `_mint`/`_burn` but no `_transfer` (that's OpenZeppelin naming).
- **Second vantage point.** The box has its own egress IP, so it separates a block that is yours (host, network, geo, rate limit) from a provider-wide one: when an RPC or API returns empty/403/429 from this machine, re-probe the same call from the box before concluding the method is unavailable or the target unreachable. Do this before reporting a blocker to the user — one box call turns "it does not work" into "it does not work from two networks".
- **Long samplers on the box.** `nohup setsid python3 -u script.py > log 2>&1 < /dev/null &` survives the shell call; confirm with `pgrep -af` and a row count in the output file, because a silently dead process (a syntax error at import leaves no log line) looks identical to a slow one. Syntax-check first: `python3 -c "import ast; ast.parse(open('s.py').read())"`.
- **Pass `--force-local` when `tar` writes to a native `C:/...` path on this MSYS host.** Plain `tar czf C:/...tgz` parses the drive letter as a remote host and dies with `Cannot connect to C: resolve failed`. WHY: git-bash tar keeps its own host:path syntax even though the rest of the shell accepts Windows paths.
- **boxmcp `read_file` truncates output around 2 KB; run byte-level comparisons inside the box.** Upload a small Python probe with `write_file`, execute it with `shell`, and print only hashes, lengths and the first difference. WHY: pulling a 40 KB bytecode string back through `read_file` yields a truncated JSON string that fails to parse and wastes the session on a fake parsing bug.
- **Transfer local project files as a tar+base64 blob, not by pasting multi-kilobyte Solidity into `write_file` arguments.** The tar/base64 recipe above is one call and preserves every quote and newline; hand-written tool-call JSON with long sources breaks on escaping and stalls the offload. WHY: the transfer failure is an encoding problem, not a box capability problem.
- **`forge build` never compiles `test/` — validate the suite on the box before launching anything long.** A green build can be followed by a job that dies at its first line on an import error the build never surfaced (and with nothing in the log above the failure it reads as a silent kill). Run one small suite first (`forge test --match-contract <OneSuite> -vv | tail`) and confirm it executed. Portability trap in the same family: relative imports with `../..` chains can resolve on the host and fail on the box — normalize test imports to root-relative paths (`src/mocks/Mocks.sol`, never `../../src/mocks/Mocks.sol`) so both machines compile the identical tree.
- **A harness that deploys a protocol's own upgradeable proxy must follow that proxy's constructor contract.** Constructor-less proxies (`constructor() payable {}` plus `initProxy(impl, data)`) cannot be created with `new Proxy(impl, "")`; deploy empty, then call `initProxy`, and cast through `payable(address(proxy))` when the proxy has a payable fallback. WHY: the generic OZ ERC1967Proxy shape is not universal, and the compiler error shows up in `forge build`, not in the source read.
- **A harness that initializes a `FactoryClient`-based contract becomes the factory when it is the initializer caller.** `__FactoryClient_init(msg.sender)` records the caller, so `whenFactoryNotPaused` calls `paused()` on the harness EOA and reverts. Implement `paused()` and any `getDeployedOrRevert` the exercised path needs, or have a real mock factory call `initialize`. Copy the exact ABI from the interface before writing the mock: enum parameters arrive as `uint8` and string parameters as `string calldata` (for example `getDeployedOrRevert(ContractType,string,string,uint32)`), so a plausible-looking `(bytes32,bytes32,uint32)` mock is never called and every gated handler reverts at the first line. For modifiers that bind `msg.sender` to a named contract, prank that contract address rather than the harness. WHY: a signature mismatch produces an unrecognized-selector revert and a signature match with the wrong caller produces a role revert, and both make an invariant suite pass with almost no code under test executed.
- **Read a getter's return struct before destructuring it.** Assign `Contract.Struct memory e = getter(i)` and read `e.field`; positional tuples silently bind the wrong fields when a bool pair sits at the tail. WHY: a wrong destructure compiles cleanly and produces a misleading pass or fail.
- **Prove invariant campaigns non-vacuous from the `-vv` call-count table, not the revert count.** Report successful calls per handler (the `| Contract | function | calls |` rows) alongside runs x depth. WHY: a suite can pass with handlers never reaching the code under test, and a high revert ratio alone says nothing about coverage.
- **Chunk a long campaign so one kill cannot cost the whole run.** A `nohup`-only forge campaign was found dead between polls with its log truncated at the compile step and no OOM trace; launch it as `setsid nohup bash -c 'export PATH=…; for i in 1 2 3 4 5; do FOUNDRY_INVARIANT_RUNS=… forge test --match-contract … -vv > /workspace/chunk_$i.log 2>&1; echo "chunk $i rc=$?" >> /workspace/chunks_done.txt; done' >/dev/null 2>&1 </dev/null &` so every chunk leaves its own result file. forge prints nothing until a campaign finishes, so prove liveness inside the same shell call (`sleep 100; ps aux | grep -c "[f]orge"`) instead of waiting for output — and remember nothing notifies you about a detached box job, so poll it and `box_hibernate` when the results are in.
- **A watch that must outlive one session belongs on the host.** The box burns paid hours while awake and can be hibernated at any time, so pair a box sampler with a host-side Hermes cron watchdog (the hermes-agent skill documents the watchdog pattern) and let the box sleep; keep the box for the work that needs its CPU or its egress.
- **Write-capable box calls can expire mid-flight.** When the MCP transport session drops during a `write_file`/`edit_file`/mutating `shell` call the result is `outcome_uncertain`, not a failure: the change may or may not have landed server-side, and the client deliberately did not retry. Confirm with a read-only call (`grep -c` the target, or `read_file` it) and retry only once it provably did not take — re-issuing blind risks a duplicate side effect. For the same reason, edit files on the box with a python heredoc that asserts the anchor string exists, rewrites, re-parses with `ast.parse` and prints a token from the new content, so every edit verifies itself inside the call that made it.
