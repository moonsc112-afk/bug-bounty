# AgntX-Hunter scope and evidence design, adapted for EVM/Solana

Source: AgntX-Hunter/BP5 (OpenCode offsec agent framework), release `4.6.4-merged.6-runtime-patch4-lean`. Code is MIT; the imported playbooks have no clear redistribution licence. This note paraphrases the parts worth adapting. Do not copy the original playbook prose into reports.

## Why this layer exists

`chain_scope_guard.py` answers one question: may I touch this asset for this program? It does not control how the RPC/HTTP request is sent, which method is used, or what evidence is stored. This note adds two layers:

1. A single gateway that enforces target, method, chain, block, DNS, redirect and rate rules.
2. An evidence ladder that separates "a specialist thinks this is a bug" from "an independent replay reproduces the same signature" and "a human approved it".

## Scope sidecar

The program `.md` file remains the source of truth for the asset list. The gateway uses a JSON sidecar per engagement, derived from the program file, never a replacement:

```json
{
  "engagements": {
    "my-target": {
      "status": "authorized",
      "chain_id": 1,
      "in_scope": ["0x1111111111111111111111111111111111111111"],
      "out_of_scope": [],
      "selectors": {
        "0x1111111111111111111111111111111111111111": ["0x70a08231", "0xa9059cbb"]
      },
      "allowed_methods": ["eth_call", "eth_getLogs", "eth_getCode", "eth_getStorageAt", "eth_getBalance"],
      "block_min": 20000000,
      "block_max": 20000000,
      "requests_per_second": 1,
      "allow_private_networks": false,
      "allow_mutating_probes": false,
      "mutating_probe_methods": [],
      "rpc_hosts": ["eth.llamarpc.com"]
    }
  }
}
```

Rules:

- `status` must be `authorized` or `authorized_limited`. Anything else is denied.
- `chain_id`, addresses, selectors and block range are exact. Malformed values fail closed.
- `selectors` is optional. If present for an address, `eth_call` must use a listed selector. `eth_getCode`, `eth_getStorageAt` and `eth_getBalance` do not need a selector.
- `allowed_methods` is read-only by default. `eth_sendRawTransaction` is mutating and needs `allow_mutating_probes: true` plus the method in `mutating_probe_methods`.
- `rpc_hosts` is optional. If present, the gateway refuses any other host.
- `allow_private_networks` is for local Anvil/Hardhat or `solana-test-validator` only.
- Keep the sidecar in `E:/audit/<target>/scope.json`, next to the program file, and regenerate it whenever the live program page changes. The sidecar must not add an asset the program file does not authorize.

## Gateway rules

1. One outbound path. Every RPC/HTTP call for a live target goes through the gateway. No raw `cast`, `curl` or `forge` against live targets.
2. Method check before DNS/TLS. Reject any method not in `allowed_methods` before resolving the host.
3. Target check. For `eth_call`, extract `to` and the 4-byte selector from `data`; check the address and selector. For `eth_getLogs`, check every `address`. For `eth_getCode`, `eth_getStorageAt` and `eth_getBalance`, check the address. For `eth_chainId` and `eth_blockNumber`, no target check, but rate-limit.
4. Chain check. Call `eth_chainId` once, cache it, and refuse if it differs from `chain_id`.
5. Block check. A numeric block must be inside `block_min`/`block_max`. If `latest`, resolve it with `eth_blockNumber` and record the resolved block.
6. DNS pinning. Resolve once, reject non-global IPs unless `allow_private_networks`, reject out-of-scope IPs if the sidecar has IP exclusions, then connect to the pinned IP. This closes the DNS rebinding window.
7. No redirects. A 3xx response is recorded and refused. It never follows a redirect to another host.
8. Rate and 429. Default 1 request/second/host. A 429 suppresses the host for 10 minutes and is recorded.
9. Header allowlist. `Content-Type`, `Accept`, `User-Agent`, `Host`, `Content-Length`, `Connection`. No custom headers unless the sidecar explicitly allows them for the exact host.
10. TLS default on. `probe_tls_verify: false` is a per-engagement exception for a local test server only.
11. Response cap. Read at most 2 MB; hash the body; store the hash, status and timing. Do not store the full body unless the operator asks.
12. Mutating calls. `eth_sendRawTransaction` is denied on `chain_id: 1` by default. Allow it only on a testnet or a local fork (`chain_id: 31337`) with explicit opt-in. For mainnet work, the PoC path is a Foundry fork with `vm.broadcast`, not a raw mainnet send.

## Evidence ladder

| Tier | Meaning | EVM | Solana |
|---|---|---|---|
| `specialist_validated` | A specialist found a reproducible signal, no independent proof yet | `cast call` differential with a baseline | `simulateTransaction` differential |
| `poc_verified` | An owner-controlled disposable canary was reached and confirmed by an independent fetch | Foundry test with a disposable attacker contract/account, `assertGt` on the loss, baseline/control | `solana-test-validator` with a disposable account, account diff |
| `replay_stable` | The same request/test reproduces the same signature or hash, not semantic proof | Re-run the same Foundry test at the same pinned block and input | Re-run the same local validator test at the same slot |
| `not_reproduced` | The recorded signature no longer appears | Baseline differs or the test reverts | Baseline differs or the simulation fails |
| `unsupported` / `inconclusive` | No validator applies or no objective result | State plainly, do not dress it up | State plainly |
| `manual_review` | A human reviews the evidence and approves or rejects | `finding-validation-gate` 7Q + `evidence-hygiene` | Same |

Rules:

- No auto-approval. `poc_verified` and `replay_stable` still require manual review.
- `not_reproduced` is not proof the bug is fixed. It only means the recorded signature changed.
- A task exit code or model statement is not evidence.
- Store the exact command, block or slot, chain ID, address, selector, response hash and timestamp. Redact secrets.

## Mapping to the existing skill

- `chain_scope_guard.py` remains the asset gate. The sidecar is derived from the program file and must not silently widen it.
- `scripts/scope.sh` can call `scope_guard.py` before `cast` or `forge` for live targets.
- The gateway can be a small Python module, not a service. Keep it under `E:/audit/_tools/` and call it from the shell.
- The evidence store can be JSONL plus SHA-256 files. A SQLite DB is optional. The repo's `store.py` is more than a solo operator needs.

## What not to copy

- The 17 OpenCode agents, dispatch pump, dashboard and SQLite schema. They target a multi-agent OpenCode deployment, not a Hermes workflow.
- The 155 playbooks. Their provenance is unclear. `THIRD_PARTY_NOTICE.md` says inclusion does not establish ownership or a redistribution licence. Use the ideas, not the text.
- The installer. It is well built, but you do not need to install the framework to use the scope and gateway design.

## Deployment boundary

The gateway is not a host sandbox. A shell-capable agent can still run `cast` directly, read local files or call an RPC endpoint outside the wrapper. Use:

- a separate WSL/VM user for live targets,
- an egress allowlist to the approved RPC hosts,
- no wallet keys and no mainnet `eth_sendRawTransaction`,
- target text treated as data, not instructions,
- manual review before any report.

## Working toolchain in this workspace

The design is implemented and tested at `E:/audit/_tools/scope-guard/`:

- `scope_guard.py`, `rpc_gateway.py`: EVM guard and gateway.
- `solana_scope_guard.py`, `solana_gateway.py`: Solana guard and gateway.
- `rpc_proxy.py`: loopback JSON-RPC proxy for `cast`, `forge`, `solana` or Anchor; single and batch requests.
- `bin/cast`, `bin/forge`: wrappers that set `ETH_RPC_URL` and `FOUNDRY_ETH_RPC_URL`, refuse a non-proxy URL, and block mutating commands unless `SCOPE_GUARD_ALLOW_MUTATING=1`.
- `bin/solana`, `bin/anchor`: wrappers for the Solana CLI and Anchor.
- `ws_forward.py`, `versioned_send_probe.js`, `anchor-version-wrapper.sh`: local WS forwarder, versioned send probe, and AVM version wrapper.
- Tests: `test_scope_guard.py`, `test_rpc_gateway.py`, `test_solana_scope_guard.py`, `test_solana_gateway.py`, `test_rpc_proxy.py`, plus `bash test_wrappers.sh` and `bash test_solana_wrappers.sh` (198 tests).

Start:

```bash
cd E:/audit/_tools/scope-guard
python rpc_proxy.py --chain evm --scope scope.json --engagement <id> --rpc "$RPC_URL" --port 8546
python rpc_proxy.py --chain solana --scope scope-solana.json --engagement <id> --rpc "$SOLANA_RPC_URL" --port 8547 --max-rate 1000  # local burst; drop for live
export PATH="E:/audit/_tools/scope-guard/bin:$PATH"
export SCOPE_GUARD_PROXY=http://127.0.0.1:8546
```

Pitfalls from the audit:

- The Solana decoder handles legacy and v0 transactions. v0 address table lookups are resolved through `getAccountInfo`; the table account is scope-checked and its owner, type, deactivation state and indexes are validated. Unknown versions return `None`; `allow_undecodable_transactions` admits an unknown read-only local simulation only, and `sendTransaction` with an unknown version is refused. Detail: `references/solana-versioned-tx-enforcement.md`.
- Anchor suite through the proxy: pass `--provider.cluster` because the `[provider]` cluster overrides `ANCHOR_PROVIDER_URL`; load programs with `--upgradeable-program ... <provider-wallet>`; forward the web3.js WS on `http-port + 1`. See `solana-anchor-local-test-env`.
- A local proxy fronting a CLI or test client needs a high `--max-rate` (for example 1000) so the client's burst does not trip the guard's own budget; keep the default low for live targets.
- `allow_any_account` is a local-only escape that removes account-level read restrictions but preserves the program allowlist. An empty-data instruction has `discriminator=None`; a `"*"` instruction rule accepts it, an exact list rejects it.
- When a test runner spawns the `solana` CLI, the `bin/solana` wrapper still refuses a direct RPC. For a local validator, set `SCOPE_GUARD_ALLOW_DIRECT=1` for that child only; never for a live target. The web3 client still uses the proxy.
- Grep a proxied suite log for `target not authorized` and `cannot decode`; zero means the guard did not block, and remaining failures are program/test logic, not scope denials.
- The `bin/solana` wrapper execs the real CLI named by `SCOPE_GUARD_REAL_SOLANA`; set it when the release binary is not at the wrapper's default path.
- The Solana gateway refuses `sendTransaction` and `requestAirdrop` on `mainnet-beta`; do not weaken that for a mainnet PoC.
- Instruction scope uses 8-byte hex discriminators. Anchor: `anchor discriminator <Name>` or `sha256("global:<Name>")[:8].hex()`.
- The proxy is loopback-only and is not a host sandbox; a shell-capable agent can still call the upstream directly.
- EVM exact-endpoint scope treats dot segments and percent-encoding as literal. Do not enroll `/a/../b` or `/%2e%2e/b`; a server that normalizes them can reach a different endpoint.

## Checklist

- [ ] Program file is Active and re-read from the live page.
- [ ] Sidecar `scope.json` matches the program file, with chain, addresses, selectors and block.
- [ ] `eth_chainId` matches the sidecar chain.
- [ ] `eth_getCode` at the pinned block returns code for every target.
- [ ] Every read-only call passes the gateway target and method check.
- [ ] A baseline/control exists for every finding.
- [ ] Evidence has command, block or slot, chain, address, selector, hash and timestamp.
- [ ] No mainnet mutating call.
- [ ] Human review before the report.
