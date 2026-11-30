# Exact-out and hard input-cap audits

Use when auditing exact-output or max-input swap routers: Uniswap V2-style pairs, Uniswap V3-style pools, aggregator exact-out entries, or any API that exposes `maxConsume`, `amountInMax`, or `maxSpend`.

## Procedure

1. Pull the verified source for the deployed exact-out address, read `version()`, and diff it against the repository HEAD. The deployed build can be older than HEAD; audit the deployed path and state the version difference. Do not assume the local exact-out tree is the live build.
2. Map every input-cap check and every post-swap source-side charge:
   - `maxConsume` / `amountInMax` check
   - from-token commission
   - trim or surplus fee
   - source-token refund
   - tax or balance-delta adjustment
3. Trace the ordering. A cap checked before a post-swap charge does not cap the total spend.
4. Write a focused PoC with the cap set to the exact quoted input and a source commission of 1 percent. Assert that the call succeeds and that the returned or observed consumed amount is greater than the cap. Add a partial-fill test that must revert.
5. Search the bundled audit PDFs and public disclosures for the exact symbol and code path before rating the finding. A Low finding about returned accounting can overlap a missing cap check; disclose the overlap and do not present it as unrelated prior art.
6. Test the post-fix source as well as the deployed source. An audit fix that updates the returned `consumeAmount` can still leave the cap check before the commission. Cite the original finding, name the exact line the fix missed, and call the result an incomplete-fix variant, not clean novelty.

## Dedup and known-issue gate

A public web, GitHub, or gist search is not a complete duplicate check. Before paying a per-report fee, search the program's private findings list for the affected function and cap. On Cantina the findings list is auth-gated; `GET https://api.cantina.xyz/api/v0/bounties` returns the public bounty JSON and asset groups without auth, but `/api/v0/repositories/<repoId>/findings` returns 401 `auth_token_missing` without a signed-in session. If the list cannot be searched, mark `submission_ready: false`, tell the operator the exact search terms, and wait for their result. Do not describe a public-clean search as "no duplicate".

When a bundled audit already reports the same post-swap accounting, treat a fixed status as a dedup bar unless the residual defect is a distinct guard bypass with a distinct impact. Quote the original finding and state the difference; do not price the fee as a clean finding.

## Rule

A hard input cap must include every source-side charge and must be checked after all post-swap charges. A pre-swap-only check is a cap bypass even when the output amount is correct. The missing check is a higher-quality finding than an inaccurate returned value, but classify it by the actual impact, not by the desired severity.

## Foundry harness notes

- Mock the V3 factory at the router's hardcoded `_FF_FACTORY_ADDRESS` and return the mock pool from `getPool`. The router's callback check will otherwise fail.
- A mock pool for exact-out must call `uniswapV3SwapCallback` with one positive input delta and one negative output delta, then transfer the output token to the recipient.
- Set `_MODE_DIRECT` in `pools[0]` explicitly. The low bits default to legacy mode, which routes through the approve proxy and usually reverts in a local harness.
- Append commission data to the ABI calldata tail, not into the ABI tuple. The decoder scans backward from calldata end. Build the final word as `flag | (rate << 160) | referrer`, and the preceding word as the commission token address.
- Test both V2 and V3 implementations. They can share the same ordering bug through different helper functions.
- Capture the observed `consumeAmount` from the low-level call and compare it with the exact cap. A bare `assertTrue(ok)` does not prove the bypass.

## Reentrancy on older live exact-out builds

- A deployed exact-out can lag the audited repository and lack `nonReentrant` while local HEAD has it. Read the deployed source and its modifiers; do not infer live behavior from HEAD.
- To measure the difference, copy the entry contract into a test-only variant with the guard removed, or compile the verified deployed source. Run the same malicious pool against the guarded and unguarded versions.
- A reentrancy through a mock pool commonly corrupts `TempStorage.amountConsumed` or another internal accumulator while the user still receives the requested output. That is state corruption, a wrong return value, or a revert, not loss of funds.
- The malicious pool is part of the caller's own route and can already keep the input. To make a reentrancy finding, prove a victim asset delta with a victim-chosen trusted pool or token, or a shared router balance the reentrant call can actually spend. If neither exists, drop the lead.
- Do not submit a "missing nonReentrant" note based only on a modifier diff. The guard is a mitigation, not an impact.

## Working test shape

`test/exactout/V3ExactOutHarness.t.sol` with `testMaxConsumeBypassedByFromCommission`, and `test/exactout/PocExactOutEthCommission.t.sol` with `testMaxConsumeBypassedByFromCommissionV2`. For the guard-difference check, pair a guarded and a no-guard variant in `test/exactout/ReentrancyHarness.t.sol` and assert the guarded call reverts and the no-guard call only corrupts the returned accumulator.

Run:

`forge test --match-path 'test/exactout/*' -vv`

Expected for the bypass test: transaction succeeds, output is correct, and `consumed > cap`.
