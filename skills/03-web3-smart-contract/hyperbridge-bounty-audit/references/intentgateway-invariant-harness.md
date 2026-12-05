# IntentGatewayV2 invariant harness

Use this when auditing `IntentGatewayV2` / `ExtrinsicIntents` settlement on the Hyperbridge commit.

## Baseline commands

`IntentGateway` Foundry tests need a fork RPC because `MainnetForkBaseTest.setUp()` calls `vm.envString("MAINNET_FORK_URL")`.

```bash
cd evm
MAINNET_FORK_URL=https://ethereum-rpc.publicnode.com forge test --match-contract IntentGateway -vv
```

Expected on the tested commit: 7 suites, 311 tests passed. Cold via-ir compile can take several minutes; run detached with a log if the cell limit is short.

## S2-13 current-code reproduction

`IntentGatewayPredispatchHarvestPoC.sol` seeds a residual token balance on the shared `CallDispatcher`, places an attacker order with a one-token predispatch bait, and confirms the whole dispatcher balance is swept into the attacker commitment before `cancelOrder` returns it.

```text
[PASS] testPredispatchHarvestsDispatcherBalance() (gas: 247179)
```

This is S2-13 from the SRL audit and is marked `Risk accepted`. It is a negative-ledger entry, not a submission. Check the live `CallDispatcher` balances before claiming impact; they were zero for ETH, USDC and USDT at the time of review.

## Stateful invariant harness

Use `MainnetForkBaseTest`, deploy `IntentGatewayV2` behind an `ERC1967Proxy`, and target a handler contract.

Rules that made the campaign useful:

- Pass token addresses and any configuration through the handler constructor. Do not expose `setTokens` or another public config setter: the invariant fuzzer targets every public function and will overwrite the token addresses, causing `place`/`fill` to revert en masse.
- In `place`, set `order.nonce = gateway._nonce()` before calling, then reconstruct the same order after the call for the commitment.
- In `fill`, read `gateway._partialFills(commitment, 0)` and bound the requested output to the remaining amount. Derive the solver input quote with `IntentQuoteTestUtils.inputs(order, outputs)`.
- In `cancel`, roll past `order.deadline`, then call `cancelOrder` as the order user.
- Wrap expected invalid order shapes in `try/catch`, stop the prank in both branches, and keep a ghost counter for caught failures. Never catch the invariant assertion itself.

The core invariant for a single-token same-chain order:

```solidity
if (active) assertGe(token.balanceOf(address(gateway)), gateway._orders(commitment, 0));
```

Also assert a partial fill never releases more than `_orders` and that a finalized order cannot be filled or cancelled again. Use ghost counters for `placed`, `filled`, and `cancelled` so a green run with zero actions is rejected.

## Campaign flags

Forge 1.9 rejects `--invariant-runs` and `--invariant-depth`. Use environment variables:

```bash
FOUNDRY_INVARIANT_RUNS=256 FOUNDRY_INVARIANT_DEPTH=10 \
MAINNET_FORK_URL=https://ethereum-rpc.publicnode.com \
forge test --match-contract IntentGatewayInvariantTest -vv
```

A 10 x 30 smoke run should print `calls: 300` and a zero or near-zero revert count. Confirm the final log prints the requested `runs: N` rather than Foundry's default 256 x 500. The general constructor/ghost pattern lives in the `foundry-audit-harness` skill; this file is the IntentGateway-specific adapter.

## Audit cross-check

Before calling a settlement mismatch new, compare the SRL findings:

| Finding | Status |
|---|---|
| S3-2 same-chain partial fill over-release | Mitigated in current code; per-index `_partialFills` |
| S2-12 fee-on-transfer over-credit | Mitigated; balance delta credit |
| S2-13 predispatch harvest | Risk accepted; still present |
| S2-14 excess native stuck | Mitigated; unspent native refund |
| S2-15 duplicate output legs prematurely finalize | Mitigated; per-index tracking |
| S0-10 protocol fee rounds to zero | Risk accepted |

No new unprivileged loss path was found in the settlement review. The live gateway held about 13.7M USDC and 5.8M USDT, but the live relayer was set to the admin EOA, so source-spoof and unauthenticated GET paths were not open.
