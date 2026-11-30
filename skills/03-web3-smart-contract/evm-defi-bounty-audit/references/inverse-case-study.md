# Inverse Finance (Mantis): compact case facts

Program: Mantis, 99 listed assets with 96 in scope on Ethereum mainnet (the newest revision adds ALE v5 plus the sSwanUSD and DOLA/swanUSD markets); DebtConverter is explicitly out of scope. Payout requires loss of funds, a coded PoC with run instructions, and KYC. Rewards: critical 15k to 100k (10% of funds at risk), high 5k, medium 2k, low 300, paid in DOLA.

## Terminal platform ruling
JD-01 (permissionless slash overpay using dampened collateral value) was rejected as intended behaviour: jrDOLA absorbs post-drop bad debt by design, pessimistic valuation is intended, and the scenario depends on a market move the borrower cannot cause. Do not re-litigate this root cause. It does not cover the DBR-deficit path below, which is a different root cause.

## Code facts that survived verification
- `Oracle.getPrice` is permissionless and writes `dailyLows`; `viewPrice` applies a two-day low. `getFeedPrice` checks only `price > 0`, ignoring `updatedAt`, `roundId`, and `answeredInRound`. Informational without a loss chain.
- `Market.liquidate` uses the same `getPrice` for the health check and the liquidator reward, then pays collateral from escrow.
- Curve EMA: the save path packs the pre-update EMA, so `price_oracle()` does not move within one timestamp. A 10% pool swap moved `last_price` 6958 bps but the feed 0 bps. Sustained 30-minute manipulation moved the feed 3473 bps; collateral value at the manipulated price gave exactly the designed 12% bonus, zero excess, large negative net PnL after slippage.
- `forceReplenish` donation path: a donation raised the feed enough to pass the collateral check, but cost 16119 times the reward and was unrecoverable.
- ALE v5 is byte-identical to the local patched source; it only wraps Market deposit/borrow/repay/withdraw and receives no seized collateral. Leverage plus a false low produced zero excess over the 12% bonus.
- st-yCRV is a Yearn Vault v2 (not ERC4626) redeeming to yCRV via `pricePerShare`. yCRV cannot be redeemed to CRV. The manipulated pool holds 97.37% of yCRV liquidity; secondary venues are 2.63% and follow the main pool. No cross-market path exists.
- DOLA and DBR minting is limited to the Timelock and registered minters; Fed, PSMFed, FlashMinter and DolaSavings are gated by a 2-of-6 chair Safe, payments, or borrower debt. VaultFed was already removed as a minter.

## forceReplenish DBR-deficit path (submitted Medium)
`forceReplenish` is permissionless. It adds `amount * 5475 / 10000` to the borrower's debt and checks `collateralValue * (10000 - liquidationIncentiveBps - liquidationFeeBps) / 10000`, while liquidation starts at the collateral factor. Because the discount is always looser (savedola: cf 8700, inc 500, guard 9500), a position at its limit is pushed over in one call. A borrower at 8499 bps with 30 days of deficit is also pushed over: debt 3,635.11 DOLA against a 3,563.48 limit. The reachable band is roughly deficit times 0.5475 of headroom, and the deficit accrues about 8.2% of debt per month, so most leveraged borrowers without DBR enter the band within weeks. The same guard shape exists in all eight distinct verified Market source sets covering the 21 markets. The caller is paid the 10% replenishment incentive and can then liquidate, collecting the liquidation incentive. Submitted at Medium; the program's own criteria make Critical and High inapplicable because the protocol loses nothing and no yield is frozen.

## Controller, jrDOLA and feed facts
- BorrowController: staleness threshold exists on borrow only (24h most markets, 1h on four); the contract allowlist exempts EOAs and only ALE v5 is allowed; daily limits 25k to 5M DOLA; minimum debt 3k or 5k. A failed borrow reverts the whole transaction, so the decrement-before-checks pattern is not a griefing vector. ALE's leverage path needs an ECDSA permit from the borrower, so a contract cannot borrow through it.
- jrDOLA: WithdrawalEscrow redeems at claim-time NAV, so queued withdrawals cannot front-run a slash. `JDola.slash` caps at `previewRedeem(totalAssets - MIN_ASSETS)`. `totalAssets` subtracts DOLA-denominated revenue from sDOLA shares (unit mix, rounding nuisance only). Weekly revenue around 500 DOLA makes boundary-deposit yield sniping uneconomic.
- OneDolaFeedSwitch: in fixed mode returns 1e18 and sets `updatedAt = block.timestamp` while the underlying is above `borrowThreshold`; below it, borrowing is blocked and liquidations stay at 1.0 by design. ClampedPriceFeed only caps. ChainlinkCurveFeed reads Curve `price_oracle` EMA, not spot. ERC4626Feed multiplies the vault rate and is scale-correct for 18 and 6 decimal assets.
- Escrows: ConvexEscrowV2 and StakingRewardsEscrow pay only the market; claim is beneficiary or allowlist, and the allowlist redirect is intended for autocompounders. GovTokenEscrow delegates only for the beneficiary.
- Feds, PSM, FlashMinter: the flash minter pulls repayment from the receiver and burns it; PSM is 1:1 with fees and caps; no unauthorized mint path found.
- ALE internals: approvals are exact to the helper or proxy, but `_onFlashLoanLeverage` and the helpers read whole contract balances, so stray dust is claimable by the next caller. Informational.
- Long tail: Auction (9.4k DOLA, constant-product DBR sale, gov-only sweep), DebtRepayer (0 DOLA and 0 INV), Payroll (pulls from treasury), RepayRewardEscrow (dormant, lsINV supply 0), MultiDelegator (known delegator griefing), XinvVester (telescoping vesting math is correct), XinvManager (gov-gated). No payable finding.

## Outcome
One Medium submitted on the forceReplenish DBR-deficit path. Every other surface is a verified negative with the check that kills it, recorded in the engagement README and ledger. A null result on the rest is not a safety certificate.
