# Shipped Electron app static audit

Use when the target is a signed third-party Electron app and you cannot rebuild it from source. The goal is an evidence-backed map of the renderer boundary, the IPC authorization model, and the dangerous primitives, not a checklist of scary strings.

## 1. Extract without executing

Follow `installer-static-triage` for hash, Authenticode, Squirrel/NSIS extraction, and `@electron/asar`. Keep the original `app.asar`; work from a copy.

```bash
npx --yes @electron/asar extract app.asar app
```

Read `package.json` first: `main` names the main-process bundle. List the app root and find `src/app/main`, `src/app/preload`, and the renderer bundles (`ui`, `network`, `wallet`, `core`, `unlock`).

## 2. Read the renderer boundary

In the main bundle, locate the default `webPreferences` object and record:

- `nodeIntegration`, `sandbox`, `contextIsolation`, `webSecurity`, `enableRemoteModule`
- the `preload` path
- every `BrowserWindow` or `WebContentsView` that overrides the defaults

The preload is the real boundary. A small preload that exposes raw `ipcRenderer` is a hardening issue, not automatically a vulnerability: the renderer still needs code execution. Record it, then move to navigation and IPC authorization.

Check navigation controls on each window:

- `will-navigate` handler: what protocols or hosts are allowed
- `setWindowOpenHandler`: deny or allow
- `<webview>`, `<iframe>`, `<object>`, `<embed>`, `srcdoc` in the renderer HTML and bundles
- `will-attach-webview`: a shipped app can force `nodeIntegration: false`, `contextIsolation: true`, `sandbox: true`, and delete the preload for a specific partition. Record which partition still gets a preload; that partition is the privileged one.
- remote content loaded by the app versus local `file://` HTML

A remote page that replaces the app renderer inherits the preload and its IPC surface. A locked-down `will-navigate` that allows only `mailto:` plus a denying window-open handler is the control that keeps raw IPC from becoming remote code execution.

## 3. Map IPC authorization

Do not stop at `ipcMain.handle` names. Find the wrapper and the origin model.

Typical pattern:

```js
const rpc = wrapIpc(ipcMain, (e) => !!getIpcType(e.sender))
rpc.on("ipc:target:send", (e, { target, channel, payload }) => {
  sendTo(target, channel, payload, getIpcType(e.sender))
})
```

Questions that decide whether the relay is a confused deputy:

1. Is `origin` taken from a WeakMap of registered webContents, or from the message payload? Payload-controlled origin is spoofable; WeakMap origin is not.
2. Does the receiving server enforce an origin allowlist? Look for `createServer(name, [allowedOrigins], api)` and a check like `if (!allowed.includes(origin)) return`.
3. Does the same `api` object get passed to more than one server? If a server for `network` shares the object used by `unlock` and `keyviewer`, every method on that object is exposed to the network process.
4. Does the API object spread a wallet or keychain instance? A spread copies every enumerable method, including seed export and private-key export.

Example audit result to record, not assume:

- `createServer("wallet", ["ui"], walletApi)`
- `createServer("wallet-raw", ["network", "unlock", "keyviewer"], walletApi)`
- `createServer("keychain", ["ui"], keychainApi)`

If `walletApi` is `{ ...walletInstance }` and the instance has `getMnemonic` or `getPrivateKeys`, the network origin can call them. That is an over-privileged RPC surface. It becomes loss of funds only when the network renderer or UI renderer can be compromised.

### Custom-scheme frames and postMessage bridges

Agentic apps render model-generated HTML in custom-scheme iframes (`sand-canvas`, `sand-html-preview`, `sand-visualization`) with `sandbox="allow-scripts allow-pointer-lock"`. The frame cannot read the host DOM, but it can `postMessage` to the parent. Map the bridge before calling the frame sandboxed: message-type constants, the parent listener, the `event.source`/`event.origin` check, and the action allowlist. A frame that can invoke `run-routine`, `run-connector-tool`, or `open-link` is an action surface, and `allow-scripts` alone is not the boundary. Cross-user shared documents are the attacker-controlled source to test; a shared canvas from another account is not the reporter's own admitted content.

## 4. Test the openExternal primitive

Find the handler and its validation:

```js
ipcMain.handle("openExternal", async (e, url) => {
  if (!validate(url)) throw new Error("Navigation request declined")
  await shell.openExternal(url, { activate: true })
})
ipcMain.handle("openExternal:unchecked", async (e, url) => {
  const { permissions = [] } = getWebContentsMeta(e.sender)
  if (!permissions.includes("openExternal")) throw new Error("no permission")
  await shell.openExternal(url, { activate: true })
})
```

An `openExternal` handler that accepts an arbitrary URL is not a remote primitive by itself. Check the sender gate: `sender === trustedContents && senderFrame === mainFrame` (plus a frameToken/processId check) means only the app's own top frame can call it. The missing control is then a renderer XSS, not the IPC handler; state that as the unproven link.

`shell.openExternal` on Windows uses ShellExecute. A `file:///.../x.bat` URL can execute the batch file. Test in a copied runtime, never the installed app:

1. Copy the extracted `resources` tree.
2. Rename `app.asar` to `app.asar.bak`.
3. Create `resources/app/package.json` and `main.js` that calls `shell.openExternal("file:///.../marker.bat")`, then quits.
4. Create `marker.bat` that writes a marker file.
5. Run the extracted Electron binary, check the marker, then restore `app.asar` and remove the test app.

A `.bat` marker proves execution. A `.txt` marker only proves file open. State which one you used.

## 5. Search for code execution in the renderer

Search the renderer bundles for sinks that can turn remote data into script:

```bash
grep -aoc 'dangerouslySetInnerHTML' ui/index.js
grep -aoc 'innerHTML' ui/index.js
grep -aoc 'insertAdjacentHTML' ui/index.js
grep -aoc 'document.write' ui/index.js
grep -aoc 'eval(' ui/index.js
grep -aoc 'new Function' ui/index.js
```

Then inspect every hit with context. React and Inferno internals produce hits that are not app sinks. A hit is only a candidate when the value comes from remote data (NFT metadata, token name, dApp message, QR payload).

Check QR and dApp paths end to end: handler, URI parser, state assignment, and any `href` or `window.open`. A URI parser that calls `setState({ address })` is not an HTML sink.

Do not call a bundle vulnerable because it contains `dangerouslySetInnerHTML`; call it vulnerable only when a remote-controlled string reaches that sink without sanitization.

## 6. Runtime PoC harness (app.asar swap)

When the app blocks `--remote-debugging-port` with an argument whitelist, do not fight it. Swap `resources/app` in a copied runtime instead:

1. Copy the extracted `app` tree and keep the original `app.asar`.
2. Rename `resources/app.asar` to `resources/app.asar.bak`.
3. Copy the modified app tree to `resources/app`.
4. Run the extracted Electron binary; restore `app.asar` and remove `resources/app` afterward.

Inject a test script by adding `<script src="./poc.js"></script>` to the target renderer HTML (`src/static/network.html`, `src/static/exodus-prod.html`). The CSP usually allows `script-src 'self'`, so an external file under `static/` passes while an inline script is blocked.

The RPC channel prefix is app-specific. Do not assume `rpc:`. Grep the bundle for `CHANNEL_PREFIX`; in one shipped wallet it was `electron-rpc-broadcast`. The call channel is `${CHANNEL_PREFIX}:${server}:call`; the response channel is `${CHANNEL_PREFIX}:response`. The response message is an object `{channel, payload: [token, error, result], origin}`, so destructure `msg.payload`, not the message itself.

Minimal raw call from a renderer:

```js
const ipc = window.exodusPreload.ipcRenderer
ipc.on('electron-rpc-broadcast:response', (event, msg) => {
  const [token, err, result] = msg.payload
  localStorage.setItem('poc_result', JSON.stringify({ token, err, result }))
})
ipc.send('ipc:target:send', {
  target: 'wallet',
  channel: 'electron-rpc-broadcast:wallet-raw:call',
  payload: { func: 'getMnemonic', args: [], token: 'poc:0' },
})
```

A timeout can mean the wrong channel prefix, the wrong target, or a server that is not ready. A result of `false` from `getMnemonic` means the wallet is locked, not that the method is absent; unlock first or test with the app's generated passphrase. Do not print a seed phrase: store only length and word count, and purge the localStorage LevelDB after reading it.

For `openExternal:unchecked`, the same injection into `exodus-prod.html` proves the real UI handler, not just the Electron primitive:

```js
ipc.invoke('openExternal:unchecked', 'file:///E:/.../marker.bat')
```

A marker file proves execution. Restore `app.asar` and remove `resources/app` and the PoC scripts afterward.

## 7. Key export methods

A server that spreads a wallet instance exposes more than `getMnemonic`. `getPrivateKeys` takes one object argument `{ seedId, keyIds }`; each keyId needs `derivationAlgorithm`, `derivationPath`, `keyType`, and for this method `assetName`. Reconstruct a known key from the bundle instead of guessing: `EXODUS_KEY_IDS.WALLET_INFO` is `BIP32`, `keyType: nacl`, path `m/6645871'/1'/0` (`6645871` is `parseInt(Buffer.from("exo").toString("hex"), 16)`). Call with `seedId: null` to use the primary seed:

```js
payload: {
  func: 'getPrivateKeys',
  args: [{ seedId: null, keyIds: [{ derivationAlgorithm: 'BIP32', derivationPath: "m/6645871'/1'/0", keyType: 'nacl', assetName: 'bitcoin' }] }],
  token: 'poc:keys',
}
```

A successful response is an array of serialized key objects. Record only type, array length, and item type; never store or print the key material.

## 8. Electron fuse audit

Run the fuse reader on the extracted binary:

```bash
npx --yes @electron/fuses read --app /path/to/App.exe
```

`RunAsNode`, `EnableNodeOptionsEnvironmentVariable`, and `EnableNodeCliInspectArguments` disabled are good. `OnlyLoadAppFromAsar` disabled plus `EnableEmbeddedAsarIntegrityValidation` disabled is a **local tampering** finding, not a remote RCE: anyone who can write the install directory can drop `resources/app` and replace the app code. That is also the test-harness mechanism above, so report it as a separate hardening issue and do not present the harness swap as an attacker path. `GrantFileProtocolExtraPrivileges` enabled is another hardening note.

## 9. NFT event injection

A separate NFT view may expose a protocol handler whose `receive` function emits an attacker-chosen event name:

```js
const { method, args } = JSON.parse(e)
if (method && args && typeof method === 'string' && Array.isArray(args)) s.emit(method, ...args)
```

Grep the NFT bundle for listeners before calling it a vulnerability. State-only listeners (`solanaPrice`, `solanaAddress`, `locationChanged`, `ethereumBalance`) make it event injection limited to that view, not wallet access. Report the missing allowlist as hardening; escalate only if a listener reaches `openExternal`, wallet, keychain, or signing.

## 10. Local gRPC / HTTP helper services

A desktop app can ship a separate privileged helper (updates, drivers, or a local API) and talk to it from the main bundle with `@grpc/grpc-js` and `credentials.createInsecure()`. Treat the helper as a local privilege boundary, not as trusted app code.

1. Find the contract in the client bundle. The full method path (`/Krisp.AppService.InstallService/Execute`), message names, field numbers (`getPkgpath`, `setActiontype`, `serializeBinaryToWriter`), map fields, and enum values are all in the generated protobuf code inside the minified JS. `grpcurl list` fails when the service has no reflection; reconstruct a `.proto` from those definitions and call it with `grpcurl -plaintext -import-path . -proto install_service.proto -d '{"pkgpath":"C:/Windows/Temp/x.msi","actiontype":"INSTALL"}' host:port Service/Method`. Use forward slashes in the JSON path: a backslash path inside a single-quoted shell payload reaches `grpcurl` as `\W` and fails with `invalid character 'W' in string escape code`; write the payload to a `.json` file and use `-d @payload.json` when the path must keep backslashes.
2. Run the helper as the normal user first: `<helper>.exe --urls http://127.0.0.1:<port>`, capture stdout, and read the startup validation. A helper that rejects `InstallRoot must be located under Program Files` is validating its install root before serving. A .NET NativeAOT helper has no CLR metadata for ILSpy and can exceed Ghidra's auto-analysis budget; do not block on decompilation, go to the dynamic gRPC test and the string/xref inventory.
3. Test caller identity, not only the request body. Send the same request from an unsigned client outside the install root, then from a copy of that client inside the install root. If both return `{"status":-1,"message":"Invalid caller."}`, the gate is the caller's Authenticode publisher resolved from the TCP peer PID (`GetExtendedTcpTable`, `TcpCallerProcessResolver`, `ValidateCaller`), not the path. Do not report this as LPE. The service log normally prints `Caller name: ...` and `not trusted publisher for: ...` before the rejection; save those lines as the proof, and do not call a `createInsecure()` gRPC listener an LPE without them. A rejection that throws before writing trailers makes `grpcurl` report `context deadline exceeded` while the service log shows the rejection; read the server log and retry with a well-formed payload, do not treat the timeout as proof the listener is absent.
4. Record reachability. A per-user MSI may not install the helper at all; a console run exercises the gRPC logic but not the LocalSystem service DACL. Check the bundle's feature flag (`FEATURE_HELPER_SERVICE: 0`) and state that the service is default-off when it is.

## 11. At-rest crypto fallback

Search the main bundle for `secretKeyFallBack`, a 32-byte constant, `aes-256-cbc`, `DataEncrypt`, `fallBackMode`, `checkFallBackMode`, `storeSecItem`, and `decryptAES256`.

- Default-on fallback: the constructor sets `fallBackMode = true` and callers omit the third argument; `checkFallBackMode()` swaps in the constant when secure storage fails; `decrypt()` retries the constant even after storage works. List every store that constructs the helper.
- Prove it on the official install, not the portable copy: per-user MSI, fresh `--user-data-dir`, then read the startup log for `Encryption fallBack mode` for both key and IV. Hash the installed `app.asar` and compare it with the analyzed package.
- When the account has no real transcript or recording, prove the cipher with a synthetic sample: encrypt the same JSON with the hardcoded key/IV in two independent implementations (Python `cryptography` and Node `crypto`), require identical base64 output, then decrypt with the constant. State that the sample is synthetic; the startup log is the evidence that the app uses the fallback path.
- Determine the cipher before writing: `encryptAES256` uses `aes-256-cbc`, base64 for string stores and raw bytes for `.enc` buffer stores.
- Report it as a separate at-rest finding (CWE-321), AV:L/PR:L/C:H = 5.5 Medium, and say that local-access issues are often rated Low. Do not claim real recordings were decrypted unless you actually decrypted one; the confirmed runtime fallback plus the shipped constant is the proof.

## 12. Report

Lead with the boundary facts, then the candidate chain and the missing link. Separate:

- **Static proof**: origin allowlists, API object spread, unchecked handler, navigation controls.
- **Runtime proof**: extracted Electron test, marker file, localStorage result.
- **Unproven**: renderer compromise, wallet-unlocked state, full fund movement.

For this operator: Indonesian, casual, no em-dash, close with three or four numbered next actions.
