# Monolith / CoinDAO target notes

Program: Monolith Stablecoin Factory (Inverse Finance team), Ethereum mainnet. Scope: the two live factories, the two listed Lenders (invUSD `0xf8B3...`, swanUSD `0x4ed5...`), their Coin/Vault, the two InterestModels (`0x5b67...` original, `0x77fb...` V2), the CoinDAO factory `0x02a5...` and the shared CoinDAO implementations. The Gold USD market `0x0e53...` and other factory children are not in the asset list; the PSM has no in-scope deployed instance.

## Known-issue traps

- The page's accepted risks: staking emissions with no stakers are unclaimable by design; a deployer can control a new CoinDAO early with an up-front allocation of up to 5 percent. A 2 percent quorum/threshold finding (live swanUSD CoinDAO: `quorumNumerator 20`, denominator 1000, `proposalThreshold 200000e18`) is inside that accepted 5 percent and was not pursued.
- Seven audits are listed (yAudit, ChainSecurity, Sherlock contest, ChainSecurity re-audit, Sherlock AI, Nemesis, Zellic v12). The Nemesis NM-001..NM-008 and the Sherlock AI issues #1-#5 cover the core Lender traps: writeOff access, staleness unwind, sell/buy PSM accounting, interest reserve suppression, Vault pending interest. Do not re-report them as new.
- The CoinDAO internal Nemesis report (NM4-002) is not in the page's previous-audits table; the StakedGovToken exit-path finding was submitted on that basis.

## Submissions

- InterestModel zero-debt rate, Medium, `new`: original `0x5b67...`; the in-scope invUSD `0xf8B3...` deploy block reproduces the first-borrower overpay; the yAudit Low 4 prior-art risk is disclosed. V2 `0x77fb...` has the zero-debt guard.
- StakedGovToken `withdrawTo` unclaimed yield, Medium, `new`: `0xfdc6...`; plain `withdraw()` burns the stake before `notifyRewardAmount`, so the remaining stakers capture the exiting staker's share; High reclassification was requested through the hunter follow-up. The live loss is bounded by revenue accrued between distributions.
- The zero-debt live trigger is not reachable on the in-scope invUSD because its free debt is about 2.5k; the Gold USD child is out of scope; the sINV/feed chain is the verified negative below.

## Live state checked

- invUSD `0xf8B3...`: original InterestModel, collateral sINV `0x08d234...`, ERC4626Feed `0x522157...`, PSM USDS/sUSDS, `feeBps 0`, operator the Inverse Timelock, `totalPaidDebt` about 274.2k, `totalFreeDebt` about 2.56k.
- swanUSD `0x4ed5...`: V2 InterestModel, collateral wstETH, `WstETHPriceFeedCompounded 0x6148...`, PSM USDS/sUSDS, `feeBps 5000`, operator the RevenueRouter, `totalPaidDebt` about 456.6k, `totalFreeDebt` about 9.7k, `getFreeDebtRatio` about 93.96 percent, borrow rate about 0.5 percent and decaying.
- CoinDAOFactory `0x02a5...` has one deployment (swanUSD); governor, timelock, treasury vesting and staking rewards addresses are readable from `deployments(0)`.

## Verified negatives

- sINV -> ERC4626Feed -> invUSD: `totalAssets` is exactly `invEscrow.balance() + INV balance - lockedRevenue`; `previewRedeem(1e18)` matches `totalAssets * 1e18 / totalSupply`; the feed and `getCollateralPrice` match. A 10,000 INV donation moves the feed +4.3 percent but the net attacker position is negative; `buyDBR` leaves totalAssets flat; the xINV rate (`exchangeRateStored` equals `exchangeRateCurrent`) cannot be pushed down. Probe at `findings/poc/test/SINVFeedProbe.t.sol`.
- The sINV `setDepositLimit` missing increase check (guardian can lower the limit and DoS new deposits) and the RevenueRouter `setLocalReserveFeeBps` 5,000 bps cap versus the 1,000 bps comment are admin/governance surfaces, not user-triggered.
- Vault first-deposit MIN_SHARES and StakingRewards locked emissions: known or accepted. The InterestModel zero-debt rate is the filed Medium above, not a negative; the V2 model fixes it.

## Fork PoC pitfalls

- In the Monolith Lender, the Coin is a separate contract from the Lender. Read `lender.coin()` and assert balances on the Coin; calling `balanceOf` on the Lender reverts.
- Share-based debt rounds the borrower's debt up by about 1 wei. Assert with a small tolerance, not exact equality.
- The sINV deposit pulls INV, so approve INV to the sINV; the invUSD `adjust` pulls the sINV collateral, so also approve the sINV to the Lender.
