# OKX DEX Router EVM target verdict supplement

Use before re-opening OKX Labs on Cantina.

## Program shape

- Asset: `DEX-Router-EVM-V1`; scope points to the repository `DEPLOYMENT.md`.
- `DEPLOYMENT.md` includes both the main router table and the Exact-Out Router Deployments table.
- The exact-out Ethereum address reports `version() = v1.0.4-toB-commission`; the repository checkout used for the later pass was exact-out `v1.0.9-multi-funding-mode` and core `v1.0.10-rfq-anti-arbitrage`. Read the deployed version before assuming HEAD is live.

## Publicly known, do not submit

A public gist reports a `CommissionLib` toB ERC20 full-balance drain and a public `smartSwapByInvestWithRefund` path. Treat it as public prior art and do not file it as a new finding. The local core source's `_processCommission` path uses a nominal `_sendToken`, so re-verify the gist's full-balance mechanism against the exact deployed function before reusing it in any claim. Separately, a router residual can be sent to the last referrer when a tiny toB commission is encoded; that is the same public class.

## Verified negative / low-value surfaces

- Core `TokenApprove`, `TokenApproveProxy`, transfer modes, `ExtraDataLib` boundaries, V2/V3 callbacks, commission validation, and the normal native/commission paths did not yield an unprivileged loss-of-funds path.
- Adapter review reached `DynamicRoute` (auth replay is a griefing/DoS surface, not loss) and confirmed zero balances on the Titan and Ekubo adapters. Blockscout source retrieval for `TitanPropAmmAdapter` and `EkuboV3Adapter` failed, so their verdict is pending, not negative.
- Adapter-only reports need scope confirmation because the deployment table lists routers, not adapter addresses.

## Residual candidate

Exact-out `maxConsume` is checked before source-token commission is added in both V2 and V3. A source commission can push actual spend above the caller's cap. This is a Medium candidate, but it overlaps the incremental audit Low titled "Returned Input Consumption Excludes Source-Token Commission"; disclose the overlap and expect triage to merge or downgrade it. Local PoCs: `test/exactout/PocExactOutEthCommission.t.sol::testMaxConsumeBypassedByFromCommissionV2` and `test/exactout/V3ExactOutHarness.t.sol::testMaxConsumeBypassedByFromCommission`.

## Re-open rule

Re-open only after a new deployment or a new source version that changes the commission, exact-out cap, or adapter surface. Check `version()` on the live exact-out router and diff the new source first. Do not re-run the same core/router sweep without new code.
