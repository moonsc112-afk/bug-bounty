# Scope shape, bridge config, and exhaustion

Use this when a source-only EVM target looks clean but the program is still open, or when a role-holder contract is not in the named asset list.

## Build the scope-shape matrix before deep audit

List four columns:

1. Named assets in the program page.
2. Proxies and implementations behind those assets.
3. Role holders that can move funds, mint, burn, pause, or upgrade.
4. Each holder's relationship to the named assets.

A role holder is not automatically in scope. If it is absent from the named assets, record it as a scope question, not a finding. Typical example: a Minter proxy holds `MINTER_ROLE` and `BURNER_ROLE` but is not listed as a token or factory. Read its public selectors and role gates, then stop until the program confirms scope.

## Read current role state, not historical grants

Do not list `RoleGranted` events as current holders. Grants can be revoked.

- Pull `RoleGranted` and `RoleRevoked` for the registry from the explorer logs API when the RPC limits `eth_getLogs` to small ranges.
- For every pair, call `hasRole(role, account)` at `latest`.
- Report active pairs only, and note the deployer grants that were revoked after setup.

A historical grant list that includes a revoked deployer admin is a false scope expansion.

## Live deployments omitted from the scope tab

When the program prose says scope covers "every live deployment" but the Scope tab is an explicit list, treat the tab as the payable set and the prose as a claim to test.

1. Enumerate deployment records in the repo (`deployments/addresses/**`, `contractAddresses.BoringVault` or the equivalent). Deduplicate by `(chain, address)`.
2. Diff against the extracted scope set. Keep records on chains the program lists; a deployment on an unlisted chain is not a gap.
3. For each unlisted address, read `eth_getCode` and `totalSupply()`, then fetch the explorer's `/api/v2/addresses/<addr>/token-balances` and the latest `transactions?filter=to` timestamp.
4. Value holdings with the explorer's `exchange_rate` only as an order-of-magnitude estimate. Label it stale-prone.
5. Report unlisted live vaults as a scope question with a table: address, symbol, estimated value, last activity. Do not submit a finding on one until the program adds it in writing.

A vault that is live, funded and active but absent from the tab is not payable even when the prose says all live vaults are covered. The gap is still worth surfacing because it is the only remaining surface that can become payable without a code change.

## Nitro bridge configuration invariants

For an Arbitrum Nitro bridge, `Bridge.activeOutbox() == address(0)` is normal outside an execution. Do not report it as a frozen bridge. In `AbsBridge.executeCall` the gate is `allowedOutboxes(msg.sender)`, and `_activeOutbox` is set only around the call.

Check:

- `allowedOutboxes(outbox) == true`
- `allowedDelayedInboxes(delayedInbox) == true`
- `Rollup.bridge()`, `inbox()`, `outbox()`, `sequencerInbox()` match the published addresses
- `Outbox.bridge()`, `rollup()`, and `OUTBOX_VERSION()`
- Gateway counterpart matrix in both directions: router, ERC20, custom, WETH
- The proxy owner is an upgrade executor or timelock, not an EOA

A configuration mismatch can be a finding. A centralization fact, such as a single-key executor, is not.

## Tier 3 testnet-only stored XSS check

Do not send payloads to a production explorer, docs site, or landing page without written authorization.

1. Deploy a minimal ERC20 on the testnet with a benign HTML name, for example `<img src=x onerror=document.title='PROBE'>`.
2. Read the explorer token API and confirm whether the name is escaped (`&lt;img...`) or raw.
3. Load the testnet token page and check DOM `img` count and `document.title`.
4. Record the testnet token address and the result.

Missing CSP, version disclosure, and a non-hydrating testnet frontend are observations, not payable findings.

## Exhaustion gate

Before a second pass on a parked target, require one of:

- new role holders or role state
- new verified source or a new deployment
- a new program scope line that names a previously out-of-scope asset

If none exists, park the target. Re-running closed leads produces duplicate effort and no report.

## Report separation

Keep three buckets separate:

- payable finding: third-party loss, unauthorized mint or burn, or a program-defined impact
- hardening: caller's own funds, admin-only path, defense-in-depth
- observation: missing header, version disclosure, functional bug

Submit only the first bucket. Do not submit hardening as a payout claim.
