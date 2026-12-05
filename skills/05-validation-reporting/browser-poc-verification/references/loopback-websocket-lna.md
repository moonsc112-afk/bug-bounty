# Loopback WebSocket LNA/PNA qualification

Use when a report claims that a public `https://` page can connect to a
`ws://127.0.0.1:<port>` or `ws://localhost:<port>` service: a desktop bridge,
local monitoring agent, updater, or companion app. Also use it when a local PoC
connects but the report has not shown that a browser origin can.

## What the browser enforces

Chromium's Local Network Access (LNA, formerly Private Network Access) gates a
public secure context's request to loopback and private IP ranges. For a
WebSocket this means the handshake is blocked before the server's protocol
frames. A server that sends `Access-Control-Allow-Origin: *` or a Socket.IO
`corsOrigin: "*"` does not override the browser check: CORS is not the gate.

The block is browser-side. It does not make the local service safe. A local
process, a malicious application, or a browser launched with the check disabled
can still connect.

This is a browser-control test against a local mock, not an exploit run. Keep
the listener empty, never point it at a live target service, and keep any real
exploit chain in the cloud sandbox.

## Qualification procedure

1. Pin the browser build and launch flags. Open `chrome://version`, capture the
   command line, and record the exact version in the evidence file.
2. Stand up a protocol-compatible mock on the target port when the real product
   needs an entitlement, login, or profile gate. Match the protocol the client
   expects: for Socket.IO, answer the Engine.IO open packet, the namespace ack,
   and at least one server message. A bare TCP listener cannot distinguish a
   protocol negotiation failure from an LNA block.
3. Test four configurations: Playwright Chromium and the installed Chrome, each
   headless and headed. Send an attacker-controlled `Origin` header on the
   WebSocket handshake.
4. Classify the default result. Typical outcomes are a fast `close:1006` in
   headless and a handshake that waits for a permission prompt and times out in
   headed mode. Both are blocked, not server errors.
5. Do not trust CDP permission grants by themselves. A grant call can return ok
   while the connection remains blocked, and a set-permission call can return an
   invalid-parameter error. Neither is proof that the page can reach loopback.
6. Prove the cause with a feature flag. Relaunch with
   `--disable-features=LocalNetworkAccessChecks`. If the same page then receives
   the server's first frame (for example a `server_identity` message), the
   default result was LNA. The flag is a test condition, not an attacker
   capability.
7. Re-test after browser updates. The feature name and prompt behavior change;
   a result from one build is not a permanent claim.

## What to write

- State exact builds and flags: "Default Chromium build X and Chrome build Y
  block the handshake; with `--disable-features=LocalNetworkAccessChecks` the
  same page connects and receives Z."
- Do not write "any website", "drive-by", or "cross-origin without
  interaction" when the default browser blocks the handshake.
- Keep the local-client impact separate: a local process or a browser with the
  check disabled can reach the service. That is the residual exposure the
  report can defend.
- If the real app is gated behind an entitlement, say the mock substituted for
  the service and the protocol frames match; do not present the mock as the
  product runtime.
