# Inverse Finance (Mantis) — full verdict detail

## Inverse Finance (Mantis, Ethereum) — JD-01 rejected; sDola JIT Low filed; otherwise exhausted

Artifacts: `E:/audit/inverse/findings/inverse-coverage.md` (90-asset scope extraction + full
static verdict map), `JD01-report-en.md`, `Laporan-Temuan-Inverse-Finance-JD01.pdf`.
Repos: `E:/audit/inverse/FiRM` (branch `dev` @ 78272d8), `JuniorDola` (cac656c), plus 20 others.
Scope extracted from the Mantis RSC payload: 89 in-scope, DebtConverter is the only out.
Ale v5 deployed == FiRM dev `ALEV2.sol` byte-identical; JDola deployed is POST maxDbrPrice fix.

CONFIRMED (Medium, TWO fork PoCs PASS): **JD-01** — `FiRMSlashingModule.slash()`
nets bad debt against `Market.getCollateralValue` (pessimistic 2-day-low `viewPrice`), then
`Market.repay()` reduces debt WITHOUT seizing collateral; slash is permissionless so the
borrower self-calls. PRIMARY PoC: `FiRM/test/slashing/JD01Light.t.sol` (dip only 32.5% on
CF 8500, >15% suffices on CF 9200 markets): borrow 3000, repay to 100, withdrawMax repeatedly
to 0.0616 WETH, dip+recover, pessCV 97.77 < debt 100 < cap 100, juniors pay 2.22 DOLA,
collateral intact. SECONDARY: `FiRM/test/slashing/JD01.t.sol` (98% dip, juniors pay 2905 DOLA).
Fuzzing: 500 runs PASS, observed slashed 541.97 DOLA on 1000 DOLA debt, so `maxCollateralValue` caps `pessCV`, NOT the payout (corrected earlier wrong claim of a 100 DOLA cap). Net-profit PoC `FiRM/test/slashing/JD01NetProfit.t.sol` PASS: DOLA/WETH/escrow balances unchanged, debt drops by exactly the junior payout, net worth gain equals payout.

**FINAL VERDICT (2026-11-23): REJECTED by the platform.** Team reply: slash() intentionally covers only debt above collateral value; absorbing bad debt after a price drop is jrDOLA's role and junior depositors earn revenue for it; pessimistic-oracle low valuation is intended; the scenario needs a market move the borrower cannot cause; the pattern was reviewed before. Submission `cmwqr8chg000a08jrhjxgm52w` status `rejected`. Three follow-ups were sent (net-profit, escalation with developer comments, and a hunter acknowledgement); all failed to change the call. Do NOT re-report JD-01 or re-argue this mechanism on this program: the owner has explicitly classified it as intended. The developer comments in `FiRMSlashingModule.sol` ('avoid unliquidateable debt used to drain jDOLA depositors', 'want positions liquidated before repaying bad debt') were presented and still rejected, so an intended-behaviour rebuttal from source comments has no traction here. Historical fork PoC without mock could not be produced: on 21 Aug 2026 (block 25798000) `viewPrice` was dampened only 3.8%, far below the >15% needed at CF 8500; other scanned blocks showed ratio 10000.

**New-surface re-pass (2026-11-23, after rejection):** all 9 `src/` commits since Oct 2025 were checked. Fresh surfaces `StakingRewardsEscrow` (CEI + nonReentrant + onlyMarket pay + onlyBeneficiary/allowlist claim, tokens immutable and validated at constructor), `StakeDaoEscrow`, `DynamicFeeCurveFeed`, `ClampedPriceFeed`, `FeedSwitchV2`, `PTDiscountedNAVFeed`, ALE ad-hoc approvals, `Curve coin-0 wind-down feed`, `DBR helpers` are all already in the verified-negative list above. Additional permissionless helpers read and closed: `DbrHelper.claimAndSell` (escrow bound to msg.sender via `INV_MARKET.escrows`, sell/repay amounts derived from claimed DBR, cleanup sweeps leftovers; no cross-user value), `DbrDistributor` (claim/stake/unstake gated by `onlyINVEscrow` post-check that re-validates market + INV collateral + escrow ownership, reentrancy guarded), `ERC4626Helper` (market-bound vault/underlying, share balance checked before deposit; permissionless wrap/unwrap moves caller's own funds only), `PendlePTHelper` (callData selector allowlist, market-bound PT/YT, `user` vs `recipient` flows consistent, ALE-gated paths distinct), `Fed.takeProfit` (permissionless but sends profit to `gov`, not caller; no attacker gain). `sDOLA-earn` commit 9a20e44 is frontend only. Factory contracts are NOT in Mantis scope. NO NEW FINDING from this re-pass. The sDola JIT Low is a later filing under the same program: its gross +9,814 DOLA is net
negative after the attacker's DBR cost, so it was filed as Low with the net disclosed, status
`new`. The GovernorMills quorum memo (24,000 INV = 3.3 percent; 2-day timelock; Guardian can
cancel) stays an unsubmitted Low draft; do not submit it. Otherwise treat Inverse Finance as
fully exhausted unless a new audited-relevant contract ships.

Verified-negative surfaces (do not re-derive): Market EIP-712 permits (domain binds chain +
market, nonce inside hash, typehash distinct); BorrowController rolling limit + edge-case DBR
mint (economically neutral); Oracle 2-day-low dampening; ALEV2 ad-hoc approvals + NM-002 fix
deployed; balance-based helpers/escrows sweep full balances (donation residual only);
ERC4626Feed/ClampedPriceFeed/DynamicFeeCurveFeed/PTDiscountedNAVFeed conservative rounding;
FeedSwitchV2/OneDolaFeedSwitch guardian-gated with live staleness 82900 s on sSwanUSD;
StakingRewardsEscrow/StakeDaoEscrow CEI + nonReentrant; INVEscrow xINV donation is expensive
griefing only; JDola slash unit math and MIN_ASSETS buffer correct; XinvVester linear vesting
incremental math correct; PSM USDS is 18 decimals and currently empty; sINV xy=k auction
consistent; Auction has no shares so the JDola ratio-cap rationale does not apply.

