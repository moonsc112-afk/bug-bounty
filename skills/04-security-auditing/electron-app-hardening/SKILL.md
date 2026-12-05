---
name: electron-app-hardening
description: "Use when auditing Electron or WebView2 desktop apps."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [electron, security, preload, ipc, csp]
---

# Electron App Hardening

Use when building, forking, or securing an Electron desktop app whose renderer talks to a main process. The deliverable is working code plus failing-then-passing regression tests, not a checklist-only answer.

## When to Use

- User asks to fork, rebuild, or harden an Electron application.
- A preload exposes Node modules or raw `ipcRenderer` to the renderer.
- An Electron app hosts a loopback MCP or HTTP service with file-writing tools.
- A static audit found IPC channels without sender validation.
- The app's source is on GitHub and the user wants a pre-install security review or an advisory candidate.
- A shipped desktop app is WebView2/wry rather than Electron (Rust single exe, `WRY_WEBVIEW`, `chrome.webview.postMessage`, no `electron` strings): read `references/webview2-wry-audit.md` before applying the Electron boundary model.

## Procedure

1. **Scope the reusable code before copying anything.** Read the repo LICENSE and `git ls-files`; copy only files explicitly in the MIT or first-party scope. Fork with a local `git clone <source> <dest>` when the source has no remote, then remove the origin. Never carry over a proprietary main process, vendor runtime, `node_modules`, project data, or export folders. When tagging the fork, base the tag on the newest upstream tag already present in the clone, such as `<upstream-tag>-hardened`, because inventing a lower version makes the fork release look older than its ancestry.
2. **Lock the renderer boundary.** Replace any preload that exposes `fs`, `shell`, `request`, `path`, or raw `ipcRenderer` with an allowlisted bridge. Expose only `invoke` and `on`, each checking an explicit channel and event set. A sandboxed preload cannot `require()` a sibling application module, so inline the lists and add a test that parses the inline list and compares it with the shared allowlist module used by the main process.
3. **Validate IPC senders.** Route every handler through one wrapper that checks `event.senderFrame.url` against the app root or an explicit dev-origin list. Accept headless callers with no `senderFrame` so offline tests can still call handlers. Reject foreign file URLs and unlisted http origins with a plain `{ ok: false, error }` result.
4. **Harden window creation and file I/O.** Use `nodeIntegration: false`, `contextIsolation: true`, an explicit preload path, and a CSP meta tag with `script-src 'self'`. Move any inline script into an external file, because CSP will block it and a structural test should catch the regression. Let the main process own file pickers and writes through `dialog.showOpenDialog`/`showSaveDialog` instead of accepting renderer-supplied paths, because a renderer with a valid IPC channel can otherwise write anywhere the process can reach.
5. **Lock loopback services.** For any in-process HTTP or MCP endpoint: bind `127.0.0.1`, generate a token when none is configured, verify bearer tokens with `crypto.timingSafeEqual`, and reject requests whose `Host` or `Origin` is not loopback. Cap request bodies. Add tests for missing token, foreign origin, foreign host, and a valid loopback call.
6. **Write tests before each guard.** Use pure rule modules for URL and channel checks so tests exercise real code without mocking Electron. When a test must stub `electron` through `Module._load`, delete `require.cache[entryPath]` before each require that needs a different stub.
7. **Verify with a real launch.** After `npm install --ignore-scripts`, run `npm rebuild electron` to fetch the binary. Start the app under a timeout with logging enabled, emit an explicit ready log from `did-finish-load`, then inspect stderr for `CONSOLE` errors. A crash line printed at the timeout signal is not a startup failure, so rely on the ready log. For CDP browser harnesses, pin the viewport with `Emulation.setDeviceMetricsOverride` before navigation; `--window-size` sets the window, not the viewport, and headless Chrome can subtract internal chrome so media queries fire at the wrong breakpoint.
8. **Verify parity when a fork and a clean-room build both exist.** Write one canonical input to scratch, run each real pipeline through a small driver that saves artifacts in separate folders, then compare objective metrics (file count, generated tags, labels, residual directives, validation issues, bytes) plus a unified diff. A `.ks` file that still contains raw `@directives` is structurally valid but not runtime-ready, so do not call that parity. For a claim that outlives the session, commit the driver under `tests/parity/` with an env var pointing at the reference implementation instead of leaving it only in scratch. For a deterministic generator, also lock one implementation over time with a committed golden corpus and checksum manifest, regenerated by a script and verified by a single drift test. See `references/parity-comparison.md`.
9. **Package the hardened app when productizing.** Prefer the locally installed Electron dist over a downloader, flatten the app root, regenerate a minimal `package.json` with a root-relative `main`, exclude secrets and vendor code, then verify the packaged exe with a CDP smoke check. See `references/portable-packaging.md`.
10. **Report for this user in Indonesian, casual register, no em-dash.** Lead with what changed, give test counts, name any real bug found during launch, then offer three or four numbered next actions.
11. **Audit a shipped app without rebuilding it.** Extract `app.asar`, read `webPreferences` and the preload, map `createServer` origin allowlists, and test dangerous primitives in a copied runtime. See `references/shipped-app-static-audit.md`. When the program's main scope includes macOS, extract the macOS `app.asar` too (the installer-static-triage skill's macOS .pkg extraction reference) and diff the same surfaces: loopback ports, CORS/`allowRequest`, preload APIs, and fallback keys. Label it static parity, not runtime parity, and extend the Windows finding only where the class exists. If the app ships a native helper service or encrypts local stores, use §10-§11 of the same reference: reconstruct the gRPC contract from the client bundle, test caller-publisher validation, and audit the at-rest fallback separately. Do not extend a native-service finding to macOS unless the Mac package contains the equivalent binary; shared JS parity is not native parity.
12. **Audit the app from its source repository when the source is public.** Size it with `gh api repos/<owner>/<repo> --jq '{size,license,stargazers_count,created_at,pushed_at}'`; a full `git clone --depth 1` of a 100 MB+ repo can exceed a short timeout, so clone `--filter=blob:none --depth 1 --sparse` and `git sparse-checkout set src packages config test scripts`. Read the boundary in this order: daemon bootstrap and token intake, auth middleware and CORS allowlist, window `webPreferences` and navigation guards, preload bridge and per-channel sender checks, loopback file/preview/plugin servers, archive extraction, plugin release signing, preview proxy target, child-process environment and spawn arguments, telemetry default, update feed. Locate code with `gh api "search/code?q=repo:<owner>/<repo>+<term>" --jq '.items[].path'` when the checkout is partial. Report each candidate with `file:line`, precondition, impact and proposed fix, and label static versus runtime. A null result is a valid deliverable if you list the weakest surfaces. Check `SECURITY.md` for the disclosure channel and whether a bounty exists before promising a reward; confirm private reporting with `gh api repos/<owner>/<repo>/private-vulnerability-reporting --jq .enabled` before sending the user to the form. When the maintainers need a runtime repro, launch the packaged build with `--remote-debugging-port` and drive the main frame over CDP (reference §5); use `templates/github-security-advisory.md` for the report. See `references/source-repo-audit.md`.

## Pitfalls

- Do not keep a preload that exposes whole Node modules because the app is local: any renderer script injection becomes filesystem and network access, and contextIsolation alone does not narrow an explicitly exposed module.
- When swapping a shipped host UI for a minimal shell, provide the global API the existing panels read, such as `window.getApp()` returning project name, current file, and install root; populate it from the main-process handshake or config response instead of constants, because a missing or stale shim yields empty or wrong context in the panel instead of an error.
- Do not assume a zero `electron.*` counter in a static summary means no IPC: conditional findings with an unknown loader can be absent from summary counts while still present as graph nodes, so cross-check source.
- Do not let a loopback service run with an empty token: any local process or rebinding page can call file-writing tools, so generate a token and surface it in startup output.
- Do not add framework mocks to every guard test: extract the rule into a pure module and test that module first, then add one wiring test through the real handler.
- Do not edit any proprietary editor file or bundled runtime while hardening a fork: build a new main process and load your own HTML shell instead.
- Do not equate raw `ipcRenderer` in a preload with exploitability: the renderer still needs code execution, and the navigation and window-open controls decide whether remote content can replace the app page.
- Do not read a timeout from a raw renderer RPC call as proof the boundary is safe: the channel prefix is app-specific (`CHANNEL_PREFIX`, not necessarily `rpc`), the response is usually `{channel, payload: [token, error, result], origin}`, and a locked wallet returns `false` rather than the seed. Grep the client/server implementation for the exact prefix and response shape, then test from the least-trusted renderer.
- Do not assume a shared RPC server is safe because it checks origin: read the allowlist and the API object. A server shared by `network`, `unlock`, and `keyviewer` exposes every enumerable method to all three, and a spread wallet instance can carry seed and private-key export.
- Do not test `shell.openExternal` in the installed app: run the extracted Electron binary with a copied `resources/app` and a harmless marker file, then restore `app.asar`, because a `file://` URL to a `.bat` executes it on Windows.
- Do not stop at `getMnemonic` when a wallet API is spread into an RPC server: `getPrivateKeys` takes `{ seedId, keyIds }`, and a keyId needs `derivationAlgorithm`, `derivationPath`, `keyType`, plus `assetName`. Reconstruct it from the bundle's `EXODUS_KEY_IDS` (for example `WALLET_INFO` = BIP32 `m/6645871'/1'/0`, `nacl`) and record only the result type and array length, never the key bytes.
- Run `npx --yes @electron/fuses read --app <exe>` before describing an `app.asar` swap as an attack: `OnlyLoadAppFromAsar` and `EnableEmbeddedAsarIntegrityValidation` disabled make `resources/app` replacement a local tampering finding, not a remote RCE, and the same swap is your test harness.
- Do not equate an unvalidated event name in an NFT protocol handler with wallet access: grep the listener list first. State-only listeners are hardening; a listener that reaches `openExternal`, wallet, keychain, or signing is the escalation.
- Do not treat a documented trust boundary as a bug: native plugins executing unsandboxed, a project build running its own install scripts, and an agent with local tool access are the product's design. The advisory starts only where remote or imported data crosses into that boundary without a gate.
- Do not accept a renderer-supplied loopback URL for a window that displays remote content without checking its scope: `http://127.0.0.1` from a cloud catalog turns a sandboxed window into a reader for local services that need no auth. The same class covers sign-in popups that allow any localhost HTTP page.
- Do not report a missing `realpath` or dotfile check as a finding until you prove the mounted directory can contain a symlink or a secret: extraction that rejects symlinks and mounts only build output closes the path, so the correct output is a hardening note with the precondition named.

## References

- `references/parity-comparison.md` - scenario ladder and bulk pair checks for two implementations claiming the same output.
- `references/portable-packaging.md` - building a Windows portable Electron package from the local runtime without a downloader.
- `references/shipped-app-static-audit.md` - static audit of a signed third-party Electron app: asar extraction, IPC origin model, openExternal primitive test, renderer sink search.
- `references/source-repo-audit.md` - source-level audit of an Electron app with a local daemon: sparse clone commands, boundary read order, finding classes, report shape.
- `references/webview2-wry-audit.md` - shipped WebView2/wry (Rust) app audit: MSI extraction, injected host token, loopback proxy routes, on-demand service, OS keyring secrets.

## Templates

- `templates/secure-preload.js` - starting point for an allowlisted, sandboxed preload bridge.
- `templates/github-security-advisory.md` - fill-in shape for an OSS advisory: severity vector, affected build, repro, root cause, fix, evidence status.
