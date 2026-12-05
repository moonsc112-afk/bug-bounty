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

## Live fork proof on a deployed exact-out router

A local mock proves the ordering; a fork proof against the deployed bytecode proves the finding survives the live config. Run both before pricing it.

- Match the entry point to the pool family. `uniswapV3SwapExactOutTo(uint256 receiver, uint256 amountOut, uint256 maxConsume, uint256[] pools)` is the V3 entry. `unxswapExactOutTo(...)` is the V2/PMM entry and calls `getReserves()`; pointing it at a V3 pool reverts before the swap.
- Use a real pool from the router's hardcoded factory. The source token is implied by the pool side, not passed as `tokenIn`.
- Append commission words to the ABI calldata tail: first word is the commission token address, final word is `flag | (rate << 160) | referrer`. The commission flag for source-token commission is the long `0x3ca20afc2aaa...` constant; the 3 percent cap is `30_000_000` over `1e9`.
- Approve both the approve proxy and its implementation. `_APPROVE_PROXY()` returns the ERC1967 proxy, but `claimTokens` delegatecalls an implementation and the token's `transferFrom` sees `msg.sender` as that implementation, so an allowance only to the proxy address reverts `ERC20: transfer amount exceeds allowance`.
- Do not consume a `vm.prank` on a getter before the approval. Call the getter first, then `startPrank` for every approval, then `stopPrank`.
- Quote first with a high cap, record the returned consumed amount, fund the payer again, then rerun with `maxConsume` set to that exact amount. Assert `payerBalanceBefore - payerBalanceAfter > maxConsume` while the call succeeds. A single high-cap call does not prove a cap bypass.
- Log the consumed and paid amounts. A passing boolean is not evidence a reviewer can price.

Do not use a mock pool or a hand-created pool for this live pass; the point is to exercise the deployed router's token, factory and approval-proxy configuration.

## Multi-chain replay on live exact-out routers

A cap bypass that passes on one chain is not automatically reproducible on the next. Replay it chain by chain with the deployed router, the chain's real pool family, and the chain's own approve proxy.

- Scan the deployed runtime for both the entrypoint and the callback selectors before forking. A router listed as exact-out can expose the Uniswap V3 entrypoint and `uniswapV3SwapCallback` while the only liquid V3 pool on that chain is a Pancake pool that calls `pancakeV3SwapCallback`; the call reverts before any quote. Treat the chain as blocked, not as a finding.
- Resolve the spender, not the getter. `_APPROVE_PROXY()` can return an ERC1967 proxy; `claimTokens` delegatecalls an implementation and the token sees that implementation as `msg.sender`. Trace the delegate target and approve both the proxy and the implementation that actually calls `transferFrom`. The implementation address is chain-specific.
- Match the pool side to the source token. For a USDC/WETH pool where USDC is token1, `zeroForOne` is false and the pool word carries the high-bit flag; for a USDT/WBNB pool where USDT is token0, it does not. A wrong flag selects the wrong source token and silently prices a different swap.
- Reuse the same quote-then-cap-equal sequence on every chain and assert the payer balance delta, not the returned consumed amount. Record per-chain consumed and paid values so a chain with different decimals or liquidity cannot be mistaken for a different bug.

Working shape: `test/LiveMaxConsumeMultiChain.t.sol`, with one test per chain and `_run(rpc, router, token, pool, amountOut, poolFlag, dealAmount, approveProxy, approveImpl)`. Keep a failing chain in the artifact with its selector or revert evidence; do not drop it from the table.

## Reentrancy on older live exact-out builds

- A deployed exact-out can lag the audited repository and lack `nonReentrant` while local HEAD has it. Read the deployed source and its modifiers; do not infer live behavior from HEAD.
- To measure the difference, copy the entry contract into a test-only variant with the guard removed, or compile the verified deployed source. Run the same malicious pool against the guarded and unguarded versions.
- A reentrancy through a mock pool commonly corrupts `TempStorage.amountConsumed` or another internal accumulator while the user still receives the requested output. That is state corruption, a wrong return value, or a revert, not loss of funds.
- The malicious pool is part of the caller's own route and can already keep the input. To make a reentrancy finding, prove a victim asset delta with a victim-chosen trusted pool or token, or a shared router balance the reentrant call can actually spend. If neither exists, drop the lead.
- Do not submit a "missing nonReentrant" note based only on a modifier diff. The guard is a mitigation, not an impact.

## Working test shape

`test/exactout/V3ExactOutHarness.t.sol` with `testMaxConsumeBypassedByFromCommission`, and `test/exactout/PocExactOutEthCommission.t.sol` with `testMaxConsumeBypassedByFromCommissionV2`. For the guard-difference check, pair a guarded and a no-guard variant in `test/exactout/ReentrancyHarness.t.sol` and assert the guarded call reverts and the no-guard call only corrupts the returned accumulator.

For the live proof, add `test/LiveMaxConsumeFork.t.sol` with a high-cap quote followed by a cap-equal rerun, and run it against the deployed address on a fork. Keep the local harness and the fork test as separate artifacts; the local test proves ordering, the fork test proves config.

Run:

`forge test --match-path 'test/exactout/*' -vv`

Expected for the bypass test: transaction succeeds, output is correct, and `consumed > cap`.
