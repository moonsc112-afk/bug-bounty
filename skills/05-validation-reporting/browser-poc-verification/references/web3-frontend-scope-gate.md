# Web3 frontend fund-theft chain with an asset-scope gate

Use when a target is a DeFi frontend that talks to an injected wallet and the claimed impact is loss of funds. This reference belongs to browser PoC verification: it decides whether the host is payable before a PoC is built, then reuses the fake-wallet provider from `web3-wallet-differential.md`. It is not a smart-contract audit and not permission to probe an out-of-scope host.

## Provenance

Derived from one first-person Medium writeup by w0lf3ense published November 2026 and the public Immunefi program snapshot fetched 30 November 2026. The writeup names no report ID and the platform closure reason is not in public records, so the USD 100 fee, the USD 0 bounty and the social-engineering label stay author claims. The policy text and the technical shape are the verified parts.

## Step 1: program gate before any request

1. Fetch the program's own page or `https://immunefi.com/public-api/bounties.json` and save a dated snapshot.
2. Extract four blocks separately: in-scope asset list, explicit out-of-scope subdomains, Primacy of Impact flag, and the reward rows for the asset type.
3. Read the payout sentence for a user-action condition. In the Royco snapshot:
   - only `dawn.royco.org` is in scope for websites and applications;
   - `app.royco.org` and `terminal.royco.org` are named as strictly out of scope;
   - frontend and off-chain components are excluded;
   - critical web and apps pays USD 10,000 only for loss of funds without user action;
   - Primacy of Impact applies to Critical websites and applications, with the primacy assets added 16 January 2025.
4. If the target host is explicitly excluded, stop. Record it as a learning pattern, not a payable target. In this snapshot Primacy of Impact did not override the explicit subdomain carve-out.

## Step 2: unauthenticated write surface

The writeup reports `POST /api/v1/market/create` with chainId, marketType, name, txHash and description. The market ID is derived from a public txHash, there is no authentication and no ownership check, and the primary key gives first-writer-wins behavior. Treat this as the author's PoC shape, not a verified live endpoint. Inventory equivalent create endpoints on the in-scope host: who may write, how the object ID is derived, and whether a later legitimate writer can overwrite the value.

## Step 3: renderer and CSP check

Look for a markdown pipeline with raw HTML enabled, for example react-markdown with rehype-raw and no rehype-sanitize or DOMPurify. Check whether the CSP has a script-src directive, whether the field is persisted, and whether every visitor of the object renders it. A payload that only fires in the attacker's own session is a self-XSS lead, not a stored finding.

## Step 4: wallet-origin differential with a fake provider

Reuse `web3-wallet-differential.md` steps 1 through 6.

1. Inject an EIP-1193 provider with `context.addInitScript` before navigation and announce it over EIP-6963, so a CONNECT button that only listens for provider discovery still works.
2. Record every `request({method, params})` on `window`. Return synthetic values for accounts, chain id, signatures and `eth_sendTransaction`. Forward read-only methods such as `eth_call` to a public RPC of the target chain.
3. For an approval flow, intercept the site's JSON-RPC POSTs and answer the allowance selector `0xdd62ed3e` with max uint, plus a synthetic successful receipt. Otherwise the UI stops before the signing click.
4. Plant the payload only on an authorized test object in the in-scope host. Capture the rendered DOM immediately before the wallet click, then read the recorded transaction parameters.
5. Decode calldata with `cast sig` and `cast calldata-decode`, and compare recipient, token, amount and deadline against the captured UI text.
6. Never use the operator's key, seed phrase or real funds. A real MetaMask recording, if a program demands one, stays with the operator.

## Step 5: evidence and verdict

Build a claim-versus-actual table with one row per link in the chain:

| Link | Evidence needed |
|---|---|
| Unauthenticated write | raw request and response, for example 201 with the payload stored verbatim |
| Raw render | rendered object on a clean client, payload unescaped in the trusted origin |
| Script execution | observable effect attributable to the planted canary, not a page's own example payload |
| Wallet call | recorded `eth_sendTransaction` method and params from the shim |
| State change | synthetic hash or a testnet transaction hash, with the account and amount used |
| Scope | dated policy row naming the host and the user-action condition |

Label a payable candidate only when the host is in scope, the impact does not require user action, and the evidence shows a state change or fund movement in scope. Otherwise label it a learning pattern and keep it out of the submission draft.

## Pitfalls

- Do not call a Web2 frontend bug a smart-contract finding.
- A wallet confirmation prompt is not by itself proof of social engineering and not by itself proof of impact.
- A Sepolia test object with an unverified label is not the same as a verified mainnet object. The author's own lesson is to PoC on the exact in-scope asset.
- A policy snapshot is current as of its fetch date, not proof of the rules at the time of an older report.
- Do not probe an out-of-scope host to manufacture a result.

## Sources

- `C:/Users/TUF-GAMING/AppData/Local/hermes/reports/x-mixed-drop-2026-11-30.md`
- `https://api.fxtwitter.com/bountywriteups/status/2127340515121410057`
- `https://medium.com/@w0lf3ense/how-i-found-a-critical-stored-xss-on-royco-proved-on-chain-fund-theft-and-got-0-after-4-months-0369d03bdc64`
- `https://immunefi.com/public-api/bounties.json`
- `references/web3-wallet-differential.md`
