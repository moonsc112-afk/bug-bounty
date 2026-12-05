---
name: rea-static-analysis
description: "Use for native/app RE with REA or craft-anything triage."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [rea, static-analysis, electron, reverse-engineering, code-audit]
---

# REA Static Code Analysis

Use when the user asks to analyze code, an Electron app, an archive, or a binary, with REA for depth or craft-anything for a fast first pass. The deliverable is a short evidence-backed findings report with concrete facts and `path:line` references, never a raw graph dump.

## When to Use

- User asks to analyze code or an application with REA, for example in Indonesian.
- Need architecture, IPC, preload, or security-surface facts without executing the target.
- Need to inspect an obfuscated codebase where normal source reading is insufficient.
- Need passive facts about a live web/JS surface (script bundles, endpoint candidates, browser targets) without mutating the page.
- A quick "what is this binary" first pass is needed before paying REA/Ghidra startup cost; run craft-anything's CLI triage first (`references/craft-anything-triage.md`).

REA tools are deferred here: load schemas with `tool_describe`, then invoke with `tool_call`. Do not assume a tool exists just because its name appears in another tool's description.

## Procedure

0. **Check version freshness first.** Read the installed version from `mcp__rea__binary_session` (`server_identity.package.version`) or the installed `rea-agents/package.json`, then compare with `npm view rea-agents version dist-tags`. State which version produced an analysis; tool catalogs and schemas change between releases.
1. **Check the REA session and capabilities first.** Call `mcp__rea__binary_session`. Its response can exceed the inline budget and spill to a file; parse that saved JSON once with `json.JSONDecoder().raw_decode(...)` and ignore the trailing `<mcp-result-metadata>` block instead of re-requesting it. From it read `capabilities`, `analysis_provider_candidates` and `tool_availability.groups` to learn which providers and operations are actually available.
2. **Pick the right target and scope.** For an unpacked Electron app, analyze the JS application root, not the large launcher EXE. Call `mcp__rea__analyze_javascript_application` with absolute `input_path`, `detail: "summary"`, and an explicit `source_paths` list of exact relative paths. Use separate scoped passes for vendor or obfuscated core and for first-party modules; this makes the architecture split visible. Omitting `source_paths` analyzes thousands of inventoried files; globs are rejected.
3. **Read the summary fields rather than the graph.** `normalized_result.summary` gives `statistics` (files, AST nodes, findings, parse failures) and `electron` (contextBridge APIs, exposed members, IPC operations, literal channels, main handlers, sender validation observations). `coverage` and `limitations` tell you what REA could not resolve. Record those limits in the report.
4. **Get detail via export when the inline budget is exceeded.** `detail: "complete"` on analyze or evidence bundle can exceed REA's stdio response cap. Use `mcp__rea__export_evidence_bundle` with a caller-chosen absolute scratch path, then parse the file locally with Python. `get_evidence_bundle` filters require `detail: "summary"`; a filtered complete request is rejected. If `inspect_analysis_view` is absent from your tool subset, export plus local parsing is the working route.
5. **Extract concrete facts from the exported bundle.** Read `records[].normalized_result.graph.nodes` for high-level facts (`ipc-channel`, `ipc-handler`, `context-bridge-api` nodes carry channel names and exposed members in `observations[].properties`) and `.semantic_graph.nodes` for file/line/column in `evidence.location.value`. Build a node-id map before walking `relations`. See `references/javascript-application-graph.md` for field details and a parsing pattern.
6. **Cross-check every REA claim against real source.** REA is static and conservative. Read `preload.js`, the `ipcMain.handle` wrapper and `webPreferences` directly; decode obfuscated JS booleans by hand (`!![]` is true). Phrase negative results as static observations, not runtime proofs, for example no sender-validation observation rather than no validation exists.
7. **Report for this user.** Indonesian, casual register, no em-dash. Lead with a compact results table, then 3 to 5 concrete findings with `path:line`, then explicit analysis limits, then 3 to 4 numbered next-action options. For web captures use `script_key` with line/column plus `evidence_id` instead of `path:line`. Include the exported evidence path as a verifiable handle. Offer heavy native or Ghidra work as an offload recommendation, not as a local default.

## Fast triage before opening Ghidra

When the target is new and the question is only "what is this, and which
functions matter", run craft-anything first. It has a built-in lifter with no
setup, returns evidence records, and takes seconds; its pseudocode is
register-level and labels itself partly unstructured, so use it to choose
functions, not to conclude logic. Open the same binary in REA for typed
pseudo-C, xrefs and value flow. Verified commands, provider-count caveats and
the routing table: `references/craft-anything-triage.md`.

## Web and JS browser surfaces

- Discover the browser CDP endpoint from the host (`netstat -ano | grep LISTEN`,
  then `curl <endpoint>/json/version`) and pass it plus an explicit
  `allowed_origins` list to `mcp__rea__list_browser_targets`; use the returned
  `target_id` in later calls. When no endpoint is listening, start a dedicated
  Chromium with `--headless=new --remote-debugging-port=<port>
  --user-data-dir=<fresh scratch dir>` and use `http://127.0.0.1:<port>`.
- Verify the page's real `location.href` through CDP `Runtime.evaluate` before
  attaching REA: `/json/list` can advertise an HTTP URL while the page is still
  `about:blank`, and REA rejects that target with `target_not_allowed`.
- Put every origin whose scripts or resources must be retained into
  `allowed_origins` at capture time, including third-party challenge or CDN
  origins, and set `include_script_sources: true`. URL-less scripts are excluded
  as `unattributed_origin` and cannot be recovered without a new capture.
- When the URL resolves to a bot challenge (security-verification heading,
  challenge iframe), report the gate itself as the observed result and mark
  app-level claims unverified. Offer a caller-supplied HAR or an already
  authenticated browser session instead of trying to bypass the gate.
- When a challenge or missing CDP attach prevents observing the app, fetch the
  page HTML directly with a browser User-Agent
  (`curl -sS -L -A '<Chrome UA>' -o <scratch>/index.html <url>`) and check for
  challenge markers. A direct fetch can return the real app HTML even when
  automated browsers are challenged; extract script and modulepreload URLs,
  download the first-party JS assets to scratch, and analyze them with
  `analyze_javascript_application` using explicit `source_paths`. See
  `references/web-js-recon.md`.
- `mcp__rea__analyze_web_bundle` requires a `view` object. On a fresh call its
  projection accepts only `collection` values `summary`, `endpoints`, or
  `inferences`; richer views need retained evidence. Ask for `summary` first,
  then a narrow projection. Page retained facts with `inspect_analysis_view`:
  `source: {kind: "retained-evidence", evidence_id: <parent_evidence_id>}` plus
  `{kind: "web-page", collection: "accessibility"}` or
  `{kind: "web-bundle", collection: "endpoints"|"inferences"}`.
- Treat bundle endpoint lists as candidates: unresolved fetch sites and lazy
  chunks appear as coverage limits, not proof of absence. Cross-check live call
  shape with a CDP fetch/XHR recorder when it matters (see web-api-bounty-hunt,
  `web-api-bounty-hunt: references/js-bundle-recon.md`). Discard `endpoint_candidate` rows whose only
  basis is `call:<receiver>.get:unverified-network-receiver` on minified vendor
  code: those are usually parameter keys, not URLs.
- A server-rendered Next.js page can yield only `/api/auth/session` from the
  client bundle; that is not proof the app has no API. Read the RSC payload in
  the inline script for the rendered data, then fingerprint the backend's
  public metadata before deeper bundle work. The client bundle often carries
  the UI, not the business payload.
- `inspect_web_page` and `observe_web_session` collect only after attach. A page
  that already navigated yields `attach_limited` with an empty network or
  timeline section; arm REA before navigation or use direct CDP for live flows.

## Pitfalls

- Do not assume the live MCP server matches the installed package after `npm install -g`: the running process keeps its old version and `binary_session` reports `alignment.state = mcp_server_restart_required`. Restart by killing the `rea.mjs` node processes, then calling `manage_connections` with `action: enable`, `connectors: [{name: "rea", mcp: true}]`. Hermes does not auto-respawn a killed stdio server.
- After upgrading the package, the first tool call can fail with `lost its stdio subprocess` while the new server boots; check that a `rea.mjs` process is alive and retry once instead of reinstalling. Prove the swap with `binary_session` plus `expected_package_version`, whose `alignment.state` must read `aligned`. REA 7.0.0 ships 274 MCP tools and 217 CLI commands; the Hermes include list is currently 90 names, each verified against the shipped `dist/mcp-catalog.json` before it was configured.
- After editing `mcp_servers.rea.tools.include`, neither `manage_connections enable` nor a plain `reload.mcp` respawns the server: enable returns `tools: []` and reload answers `no server changes`. Force a real reconcile through `hermes gateway attach --json`: set `mcp_servers.rea.enabled false`, send `reload.mcp` over the ticket WebSocket (expect `removed: rea`), set it `true`, reload again (expect `added: rea`). The server then starts with the new filter. Verify with `tool_describe` on a newly included tool and confirm an excluded name returns `not_found`.
- `rea doctor` flags every other client registration that pins an older runner (`npx -y rea-agents@6.x`) as `config_drift`; that is separate from the Hermes stdio registration, which uses a fixed script path. Refresh only the clients the user actually uses with `rea setup --client <name>`, and leave foreign-owned registrations alone.
- `rea doctor` flags stale bundled skill copies as `skill:identity` config_drift. Refresh only the skill files with `rea setup --skill-client shared --skill-client antigravity --skill --yes --format json`; `--skill-client` alone leaves MCP registrations untouched (`clients: {}` in the result). Verify with `rea doctor --format json` that `identity.skill.state` is `aligned` and the installed version matches the CLI package. On 7.0.0 the bundled skill is version 63 with 274 tools.
- The Ghidra provider requires Ghidra >= 12.2 AND a 64-bit JDK 25+, and reports `unsupported_version` otherwise. `rea doctor` with explicit `GHIDRA_INSTALL_DIR` and `JAVA_HOME` is the cheapest check; on 7.0.0 with Ghidra 12.2 + Temurin 25 every ghidra check reports healthy.
- Confirm the engine supports the target's binary format BEFORE paying for toolchain setup: read the ELF `e_machine` first. Solana SBF/eBPF ELFs (machine 247 or 263) are rejected by REA/Ghidra at file-format level with `retryable: false`, however current Ghidra/JDK/Node are. Do not stop at that rejection: Solana's platform-tools bundle ships LLVM 22 with SBF support, and `<platform-tools>/llvm/bin/llvm-objdump -d --no-show-raw-insn prog.so` disassembles `.text`. `.rodata` has VA == file offset, so string xrefs are `grep 'lddw r4, 0x<VA>'`; map the handler from the `Instruction: <Name>` log literal and its `call` target. See solana-bounty-onchain-poc, Binary-level RE limits, for the string-xref technique.
- Check the provider matrix against the target format before opening: on win32 the Ghidra route accepts PE and DOS MZ only, Kuna is Linux/macOS-only and Hopper is macOS-only, so an ARM64 Android ELF needs the direct Ghidra headless workflow in android-app-security-review, `android-app-security-review: references/native-library-analysis.md`. Do not report the binary as unanalyzable when a direct engine path exists. For a stripped ARM64 firmware ELF (Unitree `vui_service`, `xfkTon`, vendor service binaries), Capstone plus `.rela.plt`/`.dynsym` PLT mapping is the fast call-site fallback; `llvm-objdump` over a multi-MB binary can exceed the tool timeout. See `robotics-software-fuzzing: references/unitree-firmware-audit.md` section 4.
- For a .NET NativeAOT service, skip CLR decompilers and Ghidra auto-analysis. Extract the request field numbers from the client's generated gRPC module, start the service as a console host with `--urls`, and replay the call with `grpcurl`; `Invalid caller` plus `not trusted publisher` is a negative result, not a harness failure. See `references/windows-pe-service-audit.md` section 6.
- Before calling a `LocalSystem` service a privilege-escalation finding, decode the service DACL it installs. Use `search_strings` with `detail: "complete"` for the install-error string address, `xrefs`, `analyze_function` for the containing procedure, then `procedure_assembly`/`procedure_pseudo_code` around `SetEntriesInAclW` and `SetServiceObjectSecurity`; resolve the indirect `CALL qword ptr [iat]` with `inspect_address_context`. A service ACE with mask `0x20070` grants `READ_CONTROL | SERVICE_START | SERVICE_STOP | SERVICE_PAUSE_CONTINUE`, not `SERVICE_CHANGE_CONFIG` (`0x2`), so a SYSTEM service limited to start/stop is not a reconfiguration LPE. Check the separate executable/update path before claiming impact. A `SERVICE_START` grant is still an attack surface: follow `procedure_references` into the `CreateProcessW` wrapper and read whether the service enqueues caller-supplied `StartServiceW` arguments into its command line. The stock client may open with `SERVICE_START | SERVICE_QUERY_STATUS` and fail when the ACL omits `SERVICE_QUERY_STATUS` (`0x4`); a custom caller can open with `SERVICE_START` only. Confirm with a marker run before claiming a SYSTEM LPE.
- A service-start marker run with a bare path is a weak probe. `START_PENDING` to `STOPPED` with no marker is inconclusive: the service may parse only its vendor command grammar (`-newinstancecommand=...`, commandlet name, quoted arguments), not a path. Decompile the argument parser and replay the exact shape before closing the lead. Invoking the same binary from a console with service-only flags can exit with an elevation/service error and proves nothing either.
- A string literal's name is not its role. Decompile the referencing function before treating a path like `/Updater.egu` as an update package; a function that opens it and writes `ReturnCode=`/`ReturnError=` is a logger, not an installer.
- When `binary_session` reports `inspect_evm_interface` as `unsupported_host` on win32, do not conclude EVM analysis is impossible. Run the REA CLI from a Linux x64 environment (WSL on this host) with a Node version above the CLI floor against the same installed `rea.mjs`, using the evmole provider, and label any standalone EVMole CLI output as a cross-check rather than as REA. Why: the bundled EVM interface profile is real-verified on Linux x64 only, while the CLI path follows the Node runtime instead of the MCP host.
- Before setting up a Linux Node toolchain for EVM work, try the bundled EVMole JSON CLI directly; its own Node floor is normally lower than the REA CLI floor. From the installed `rea-agents` package run `node <rea-agents>/node_modules/evmole/dist/evmole_cli.mjs analyze --file <runtime.hex> --include selectors,arguments,stateMutability,storage,metadata,disassembly,basicBlocks,controlFlowGraph --pretty`. It returns function selectors, inferred arguments, storage slots, disassembly and metadata without chain access; label it as a standalone EVMole cross-check and verify call guards with `eth_call` or a fork. Why: it recovers the interface immediately while the MCP EVM profile is platform-gated.
- Treat a repo contract with the same name as a related version, not as the deployed source, until the runtime hashes match. Compare the live `cast code` hash with `forge inspect <Contract> deployedBytecode`; a matching selector set is not a byte match. A live variant can be stripped: the distributor here exposed four selectors while the repo source declared six, and the removed `verify`/`claimVerified` entry points were not reachable. Do not let a removed or different entry point carry a finding, and record the bytecode mismatch in the report limits.
- For an admin-configured `allowedSelectors`-style global mapping, prove a live grant before treating it as a privilege-scope bug. A selector grant is not target-bound, but the setter is admin-only; query the mapping for every dangerous selector and caller, and scan the grant event over the full chain. Zero events plus false mapping reads is a negative configuration finding, not a payout.
- The REA CLI enforces a Node floor (>22.23.4 on 22.x, >24.22.1 on 24.x, or 26.12.1+); `rea doctor` prints the exact requirement. In a fresh Linux sandbox with an older system Node, install a supported Node tarball under the workspace and export its `bin` in the SAME script that runs `rea.mjs`, because each `sbx --cloud exec` starts a new shell.
- Do not read `target_support: unknown` in `binary_session` as a capability verdict when no target is open. The response explicitly means nothing has been opened yet; open the target and recheck candidates before telling the user a format can or cannot be analyzed.
- When editing `mcp_servers.rea.command`, `args` or `env` via `hermes config set`, a killed/respawned MCP server can still inherit the session's cached old command line. A directory junction from the old configured path to the new tool version fixes the binary swap without restarting the whole desktop app; new args still apply only on the next app start, so use the CLI for the current session. Verify the effective version with `binary_session` or `rea doctor`.
- If after reconnecting REA the tools vanish from `tool_search`/`tool_describe` (`manage_connections` reports `tools: []`), use the REA CLI directly with explicit env: `node <rea.mjs> inspect <path> --provider ghidra --format json`. Gateway `reload.mcp` can fail because of an unrelated disconnected server, so it is not a reliable repair inside a live session.
- Do not assume the live MCP server matches npm latest: Hermes registers a fixed tool subset from the installed version, and an upgrade needs a server restart plus tool re-discovery.
- When a second scoped pass through MCP fails with `resource_constraint` (retained representation allowance exhausted, retention never evicts earlier Evidence), do not retry the same MCP call. Export the existing bundle, then run the CLI in a fresh process: `node <rea.mjs> analyze-javascript-application <path> --source-paths-json <paths.json> --detail summary --evidence_output <bundle.json> --format json`, with SYSTEMROOT/COMSPEC/TEMP/APPDATA/USERPROFILE passed explicitly on Windows. The CLI writes its own evidence file and avoids the MCP session budget.
- Do not re-request a large `binary_session` result after it spills to disk; parse the saved file once.
- Do not analyze an entire app root without `source_paths`: thousands of unselected files become explicit unknowns and burn time.
- Do not call `get_evidence_bundle` with `detail: complete` plus filters; the guard rejects it. Use summary filters or export the full bundle.
- Do not treat static absence as runtime absence: dynamic IPC channels are never paired and runtime registration is never evaluated, so say what REA did not observe.
- Do not read zero `electron.*` summary counters as proof of no IPC surface: conditional findings with an unknown module loader are excluded from summary counts but still appear as `ipc-handler` and `ipc-channel` nodes in the exported graph, so cross-check the nodes and the source before reporting.
- Do not report IPC/contextBridge nodes at face value on a non-Electron target. `context-bridge-api`, `ipc-channel` and `ipc-handler` emitted by `rea-javascript-artifact-reconstruction` with confidence low and no matching literal in the package text are reconstruction artifacts, not an attack surface. Grep the literal channel and member names in the raw source before believing any IPC observation.
- Do not assume REA's browser tools can retroactively see traffic from before attach; an empty timeline means the observation window missed the activity, not that the page made no calls.
- Do not pass a `view.collection` value that is only valid on a projected evidence id into a fresh `analyze_web_bundle` call; the guard rejects it with `invalid_input`.
- Do not paste graph nodes or evidence JSON into chat; summarize counts and named observations, keep the full evidence on disk.
- Do not start Ghidra on a 100 MB plus Electron executable locally without first warning about cost and recommending the cloud or Docker sandbox offload.
- Do not retry a multi-megabyte minified JS bundle with the default 1024 MiB analyzer heap after it reports heap exhaustion or `resource_constraint`, even with `semantic_analysis: structure-only`. Start with small first-party chunks and workers, then raise `max_heap_mb` or move the analysis to a larger sandbox, and recommend offload before the expensive local retry. If the refusal names `member-mutation analysis scheduled more than N alias states`, raise `REA_JAVASCRIPT_MEMBER_MUTATION_ALIAS_STATES` for the CLI together with `max_heap_mb`; heap alone does not admit the source. See `references/web-js-recon.md` for the working sandbox recipe. Why: one large bundle can exceed the worker's V8 old space and its alias-state budget, and a longer client timeout changes neither ceiling. Never byte-split a bundle into equal-size files: each slice is invalid JavaScript and reports `parse_failures` with zero parsed sources. Download the individual chunk URLs from the site's chunk manifest into a directory and analyze that; 102 real Next.js chunks (7 MB total) parsed cleanly as one structure-only pass.

## References

- `references/javascript-application-graph.md` - evidence bundle layout, node kinds, Electron surface checklist, obfuscation notes.
- `references/web-js-recon.md` - CDP capture fallback, direct-HTTP asset download, scoped JS bundle passes, retained fact views, sizing and offload decisions.
- `references/windows-pe-service-audit.md` - native service install, DACL mask decode, StartServiceW argument tracing, string-role checks, NativeAOT dynamic gRPC.
- `references/craft-anything-triage.md` - fast first-pass triage with craft-anything, routing table against REA/Ghidra, command forms and provider-count caveats.
