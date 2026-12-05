# Shipped WebView2 / wry desktop app audit

Use when the desktop target is not Electron: a Rust host embedding Microsoft Edge WebView2 through wry or tao, usually shipped as one signed exe inside an MSI. The boundary is the injected JS bridge plus the host's local HTTP service, not `webPreferences`.

## 1. Identify before assuming Electron

- Grep the exe for `electron` and `asar`. A Rust host shows `WRY_WEBVIEW`, `msedgewebview2`, Rust crate paths (`data/src/...`, `.../cargo/registry/...`) and one large exe.
- WebView2 runtime processes appear as `msedgewebview2.exe` under the app's process tree.
- Read version and signer from file metadata and Authenticode, not from the installer name.

## 2. Extract without executing

- `7z x installer.msi` yields MSI tables (`!*` files) and little else; the payload sits in the CAB.
- Administrative install lays out the app: `msiexec /a installer.msi /qn TARGETDIR=<dir>`, then look under `PFiles/<App>/`.
- Record the exe hash, version, and signer before analysis.

## 3. Strings without binutils

When the shell has no `strings` or `objdump`, extract in Python, 8 MB chunks:

- ASCII: `re.compile(rb"[\x20-\x7e]{6,}")`
- UTF-16LE: `re.compile(rb"(?:[\x20-\x7e]\x00){6,}")`

Write both to files and grep those. For short exact tokens (`chrome.webview`, `WRY_WEBVIEW`, `X-Host-Token`) grep the binary directly instead of loading 200 MB of strings into context.

## 4. Map the bridge

- Host-injected bridge: `Object.defineProperty(window, 'ipc', { value: Object.freeze({ postMessage: s => window.chrome.webview.postMessage(s) }) })`.
- Page templates inject per-session globals: `__HOST_TOKEN__`, `__WEBVIEW_ID__`, theme, PSP or checkout config. The frontend adds `X-Host-Token: window.__HOST_TOKEN__` to every request.
- Grep `defineProperty(window`, `__HOST_TOKEN__`, `X-Host-Token`, `addScriptToExecuteOnDocumentCreated`.

## 5. Map the loopback service

- Grep `webview proxy server`, `/pages/{name}`, `/host/{webview_id}/{name}`, `127.0.0.1`, `openBrowserAsync`.
- The page URL is built as `http://<addr>:<port>/pages/<name>?theme=&webview_id=&token=`: the token is in the query string as well as the header.
- The service can start on demand when a modal or trading webview opens. No listener at idle or at the login screen is NOT proof the service is absent; check again after entering the flow that spawns it.
- Runtime check: snapshot `netstat -ano | grep LISTENING`, trigger the flow, diff. If no new port appears, the transport may be a named pipe (an `urlserver_address.txt` naming `\\\\.\\pipe\\...`) or a WebView2 virtual-host mapping.

## 6. Secrets at rest

- A Rust host that stores wallet secrets usually uses the `keyring` crate (Windows Credential Manager through `CredWriteW`/`CredReadW`), with a service name and entry name visible in strings.
- No plaintext mnemonic or private key in strings plus a keyring entry is the expected safe state. Report plaintext only when found.

## 7. Hypotheses for the reachable phase

- Page route without token: does `GET /pages/<name>` return HTML containing `__HOST_TOKEN__` without validating the token?
- Host/Origin validation on the loopback server: DNS rebinding needs a missing Host check, not just a loopback bind.
- Token scope: is a token from one webview id accepted for another?
- Referrer or history leakage: a token in the query string can leak through third-party subresources or WebView2 history.
- Only claim a finding after the flow that starts the service is reachable without an account; otherwise record it as gated.

## 8. Driving the app

- Background clicks often do not reach the WebView2 child window. Foreground delivery needs the window actually in front.
- Confirm the coordinate mapping from the tool result itself: the reported `Sent click ... at (x,y)` coordinate is authoritative, and the parameter may be interpreted in screenshot pixels and scaled to native pixels. Re-capture after every state change.
