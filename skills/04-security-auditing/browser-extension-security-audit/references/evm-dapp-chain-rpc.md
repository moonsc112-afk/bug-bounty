# EVM dApp chain and RPC surface

Audit the wallet's EVM network management: `wallet_addEthereumChain`,
`wallet_switchEthereumChain`, custom network persistence, and every read that
consumes the selected endpoint. This is where a dApp can trade a display spoof
for control of the data the user sees.

## Trace

1. Parser (`parseEip1193ChainRequest` or equivalent). Record what it validates:
   chain ID range, metadata keys, URL scheme and length. Shape validation is not
   identity validation.
2. Add/switch coordinator. Record how it resolves the catalog, rejects the other
   network mode, parses the custom network, requests approval, and commits.
3. Approval payload. List the exact fields the user sees: name, chain ID,
   currency, RPC URL, explorer. Note whether the full chain ID is visible.
4. Commit. Record where the custom network is stored and whether the endpoint is
   probed before storage.
5. Read handlers: `eth_chainId`, `eth_getBalance`, `eth_getCode`, `eth_call`,
   `eth_getTransactionCount`, `eth_estimateGas`, plus the portfolio and balance
   readers. For each, record whether it attests the chain before the RPC read.

## Decisive check

Can a dApp add a non-catalog chain whose name and symbol mimic a configured
network, point it at an attacker endpoint, switch to it, and have the wallet
answer reads from that endpoint?

Mock JSON-RPC server (Node, no dependencies): answer `eth_chainId` with the
claimed ID, `eth_getBalance` with a fixed value, and stub `eth_blockNumber`,
`eth_getTransactionCount`, `eth_gasPrice`, `eth_feeHistory`,
`eth_getBlockByNumber`. Bind to `127.0.0.1:0` and use
`http://localhost:<port>` so the extension's localhost host permission allows it.

Playwright shape:

- import the test wallet; connect the dApp (`eth_requestAccounts`, approve);
- call `wallet_addEthereumChain` with a lookalike name, the configured chain's
  symbol, the claimed chain ID, and the mock URL; capture the approval screenshot
  before deciding;
- approve, call `wallet_switchEthereumChain`, then `eth_chainId` and
  `eth_getBalance`; record the exact strings.

Rerun once with `--retries=1`: the wallet-import step hits a network service and
occasionally flakes.

## Impact framing

The wallet vouches for network data. Attacker-controlled reads can fake balances,
token balances, code, call results, fee data and history, and can steer a signing
decision, but do not expose keys or signatures. Medium at most. Check the
program's "user approved after accurate disclosure" exclusion: the approval shows
the name and RPC URL, so argue the missing identity check, not mere display.

## Fix pattern (if you implement one)

- Probe `eth_chainId` on the supplied endpoint before the approval; reject a
  mismatch or an unreachable endpoint with a clear provider error.
- Reject a chain whose display name and native symbol match a configured network
  with a different chain ID. Exact normalized name, or a token-prefix name plus
  the same symbol, catches the mimic while allowing genuinely different chains.
- Put read attestation at the dApp handler boundary
  (`this.options.rpc.assertExpectedChain()` before each read), matching existing
  NEAR/RHEA call sites. A probe inside the RPC client read helpers changes call
  order and error attribution and breaks failover and client contract tests.
- Make the add-time probe injectable (`probeChainId`) so unit harnesses do not
  hit the network. Grep the test tree for the coordinator symbol, update every
  harness, and run each suite individually.
- After the fix lands, update the extension spec to assert the rejection (no
  approval window, provider error names the configured network) and keep the
  pre-fix run output in the report as the observed evidence. Re-run both the
  chain spec and the signing spec, since the spec now exercises the hardened
  path.
- Verify with the canonical build (type-check + real build + surface verifier),
  the affected unit files (`node --import scripts/register-test-loader.mjs --test
  <file...>`), and the extension spec. Report counts per run.