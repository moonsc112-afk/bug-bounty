# Approval-window race probe

Use when a wallet extension's Critical class is "summary versus signed transaction" and
the static binding checks pass. This recipe drives the real approval window with a real
dApp origin and a funded local chain, then separates a true divergence from a request
replacement.

## Preconditions

- A built MV3 dist and the Playwright Chromium build the repo pins.
- Import the test wallet through the UI, not by writing vault commands. The provider
  only exposes accounts after onboarding completes. Typical path: `Import wallet` ->
  `12 words` -> mnemonic -> account import / Zcash restore with a block height ->
  password + confirm -> `Import Wallet` -> `Got it`.
- Fund the derived address on a local chain. A zero-balance account is rejected with
  `Insufficient funds for the transaction and network fee` before any approval window
  opens, so the transaction path is never exercised.

## Build a chain-enabled profile first

A repo's default E2E profile can disable the chain you need. A Zcash regression build had `window.ethereum` present but the service worker ignored EVM requests, so no approval window ever opened. Read the build script's `ENABLED_CHAIN_FEATURE_FLAGS` / profile and build a dedicated profile that includes the target chain. Prove `eth_chainId` and `eth_accounts` round-trip before testing approval.

- `chrome.runtime` exists only on `chrome-extension://` pages. Send `WORKER_RPC` seed or unlock commands from a separate extension page, not from the dApp page.
- If patching the dist bundle is fragile, intercept the service worker's JSON-RPC with `context.route(/^https?:/, ...)`: for bodies with `jsonrpc: "2.0"` and an `eth_*`/`net_*`/`web3_*` method, forward to Anvil and fulfill the response. This covers balance checks without editing the bundle.

## Redirect the wallet's RPC to the local chain

Two layers must be redirected, in this order:

1. The built-in default RPC in the dist bundle (for Ethereum, the publicnode URL in
   `assets/*.js`) to `http://localhost:8545`.
2. The runtime RPC registry that can override the default at startup (a JSON endpoint
   such as `/v1/rpc-endpoints?scope=multichain`). If that fetch succeeds, its managed
   list wins and the balance check still reads mainnet even though the default was
   patched. Point the registry URL at a dead localhost port, or abort the route, so
   the fetch fails and the extension falls back to the patched default.

Patch only the dist copy and record it as test-harness drift; leave source untouched.
Run `anvil --chain-id 1 --host 127.0.0.1 --port 8545`, then fund the derived address:

```
cast rpc anvil_setBalance <derived-address> 0x56BC75E2D63100000 --rpc-url http://127.0.0.1:8545
```

## Drive the flow

1. Fulfil a local dApp page at `http://localhost:<port>/...` with `context.route`.
2. Open the popup at `chrome-extension://<id>/index.html` and wait for
   `GET_BACKGROUND_INITIALIZATION_STATE` to report ready.
3. Run the UI import sequence. After `Got it`, confirm the popup shows the dashboard,
   not a lock screen. If it is locked, fill the password and click `Unlock` before
   continuing.
4. Open the dApp page and call
   `window.ethereum.request({method: 'eth_requestAccounts'})`.
5. Capture new pages with `context.on('page')`. The approval window is a separate page
   at `.../index.html#approval?requestId=<uuid>`. Poll `body.innerText` every 100 ms
   into a timeline. Click `Connect` on the connect window.
6. Send two `eth_sendTransaction` calls with distinct `to` and `value`, about 150 ms
   apart. Wait roughly 3 s before clicking so a replacement has time to settle.
7. Record every approval page's requestId and text. Click `Confirm` on the visible
   window.
8. Verify the signed transaction with
   `cast tx <hash> --rpc-url http://127.0.0.1:8545` and compare `to`, `value`,
   `chainId`, and `nonce` against the summary that was on screen.

## Interpret

- Same requestId, text changes from payload A to payload B: in-place summary mutation.
  This is the payable shape. Prove the signed transaction matches B while the user
  approved A.
- A new requestId opens and the first page never renders or closes: request
  replacement. The first request is canceled and the second is shown. That is a
  self-DoS/UX race scoped to the origin, not a summary-to-payload divergence, because
  the user sees and signs the second summary.
- If a different origin can cancel another origin's approval, check the cancel call's
  scope (`cancelPendingApprovals(origin, family)` is normally origin-scoped). Without
  a cross-origin cancel there is no victim.
- A displayed summary that matches the final signed transaction is a negative, even
  when another request was canceled.

## Pitfalls

- `context.pages()` includes the dApp page. Filter to `chrome-extension://` and
  `approval`, or the dApp page is mistaken for the approval window.
- The approval page exists with empty text before React renders. Sample over time;
  a single read at page-open records nothing.
- Headless Chromium opens approval windows fine; headed mode is not required.
- A patched default RPC that appears ignored is usually overridden by the runtime
  registry. Block the registry fetch before concluding the patch failed.
- Do not report a canceled first request as a signing bypass. The finding needs an
  in-place summary mutation or a proven click-on-A/sign-B, not a request that merely
  disappeared.
- The approval fragment is commonly `.../index.html#approval?requestId=<uuid>`, not
  `#/approval`. Match `#approval`, `#/approval`, `/approval` and `approval.html`, and
  filter to `chrome-extension://` so the dApp page is never mistaken for the window.
- Do not make the helper that returns `{ task }` async. `page.evaluate` then resolves a
  Promise wrapper instead of the object, so `task` is `undefined` and every settle
  reads `NO_VALUE`; keep the wrapper synchronous and put the timeout race inside the
  browser-side promise.
- A concurrent send pair can yield one approval window plus a `4001` rejection, and a
  chain switch during approval rejects the stale transaction. Treat this as defensive
  unless the same requestId's displayed summary mutates in place.
- Start the chain-switch probe in a fresh browser context. A prior failed broadcast can
  leave a blocked send queue that masks the next probe with a queue error instead of
  exposing the approval behavior.
