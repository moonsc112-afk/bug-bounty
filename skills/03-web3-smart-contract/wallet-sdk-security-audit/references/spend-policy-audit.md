# Spend policy and egress guard audit

Applies to an agent-operated wallet or MCP server that ships a client-side policy: rolling budgets enforced from a hash-chained ledger, host / recipient / contract allow and deny lists, per-payment caps, an approval flow. The policy engine is part of the money path and is usually the least-reviewed code in the repo.

## Harness: drive the real entrypoint with a mock custodian

1. Build and run the repo's own suite first (`npm ci` with the npm version the lock was written for, `npm run build`, `npm test`). A red suite changes what a refusal means.
2. Write one policy JSON per scenario in a temp dir. Start a mock custodian on `127.0.0.1` that records every `POST /wallets/<id>/send` and answers `{success:true, tx_hash:"0x..."}`; answer `GET /wallets/<id>` with a wallet address.
3. Spawn `node build/index.js` over stdio with the policy and the mock API in the environment (the client's policy, ledger and API variables; chain id; credentials). Send `initialize`, `notifications/initialized`, then N `tools/call` requests with distinct ids.
4. **Pair responses by `id`, not arrival order.** A poll loop that filters `id >= 100` and pairs by array index reports the wrong call as refused once responses interleave.
5. Treat `tx_hash` in the response as forwarded; otherwise keep the exact refusal text. Count what the mock received and which selector reached it, which is the ground truth.
6. One child per policy, N calls per child. Process start costs seconds on Windows; a child per test case is too slow.
7. Before calling a suite timing failure a bug, run a trivial call through the same spawn path and measure it. Node spawn on Windows can exceed a 3-second assertion, and the baseline reproduces the same number.

## Egress lists must bind every hop

- Check `hosts.deny` and `hosts.allow` on the agent-supplied URL **and** on every redirect hop. A guard that validates once and then follows redirects inside its fetch is bypassed by an allowed host that 302s to a denied one.
- Reproduce with a public redirector: `https://postman-echo.com/redirect-to?url=<urlencoded target>`. `httpbin.org` answers 403 from this network and is not a reliable redirector.
- The direct call is refused with "The endpoint was not contacted"; the redirect returns 200 with the target's body. With `hosts.allow`, the direct call is refused as not in the list and the redirect still reaches the target.
- The quote tool can report the host of the initial URL while the answer came from the redirect target, so the agent sees the wrong attribution.
- The fix belongs inside the fetch: a per-hop callback that re-checks the policy, or a final-URL re-check before returning a body.
- Apply the same rule to any SSRF allowlist, approved-destination list or per-host budget.

## Priced shapes and grants

Build calldata by hand (`0x` + selector + left-padded words) so each case is one shape.

- Priced movers and approvals: verify over-budget, denied recipient, denied token contract, truncated calldata (selector only), and `recipients.deny` as an aligned argument word.
- Unknown calldata: refused unless the contract is listed or `unknown_calls: "allow"`. A transfer-shaped call to a non-token contract with amount 0 is forwarded when the policy has no budget or `per_host` entry, and it executes that contract's code.
- Multicall (`multicall(bytes[])`, `multicall(uint256,bytes[])`): refuse a wrapper around any call the policy prices, and refuse nesting. The deny-address scan compares aligned 32-byte words only, so an address packed into a `bytes` argument is not seen. That limitation is often documented; do not report it as new.
- Token-level operator grants (`setApprovalForAll`, `authorizeOperator`, `setOperator`) must be refused as unbounded under a policy.
- Protocol manager grants (`Compound allow(address,bool)`, `Morpho setAuthorization(address,bool)`) often live in the account-word table instead: unpriced, zero reservation, forwarded when the manager is not denied. With a budget but no `recipients.allow`, one call hands over the position with no ledger line, and `list_payments` returns `entries: 0` right after. Report as a policy gap, quote the config, and state that `recipients.allow` binds it while `recipients.deny` alone does not.

## Ledger claims

- Two processes, one ledger, budget 0.5, two 0.4 payments started together: exactly one may reach the custodian. Repeat several trials; the lock plus re-read is the claim.
- A ledger whose last line has no newline must refuse the next spend with an integrity error. Appending would join the lines and the new entry would vanish on later reads.
- A ledger truncated while no server runs restores budget. Treat it as a documented known limit unless the docs claim otherwise.

## x402 helpers

Run the exported pure helpers with a hostile 402 corpus: string `requiredDecimals`, non-integer amount, contradictory `PAYMENT-REQUIRED` header and body, oversized `accepts`, window clamps above and below, unknown Solana mints, uppercase and mixed-case recipients, `upto` without a facilitator. It is fast and separates parser bugs from transport ones.

## Triage

- A redirect-hop egress bypass is access control and data exposure, not loss of funds. Say so.
- An unbudgeted manager grant is loss of position only when the operator holds a position and has no `recipients.allow`.
- A documented limitation (`Known limit` row, code comment) is not a finding. Quote the documentation and move on.
