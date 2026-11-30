# Yearn payout map and supply-floor class

## Programs and routing
- **Immunefi Yearn**: 47 assets. Critical 20k-200k, High 5k-20k, Medium 1k-5k USD. PoC required. Payouts in USDC, DAI or YFI. Base `Vault.vy`, `TokenizedStrategy.sol` and `BaseStrategy.sol` are covered here. Duplicates are not new.
- **Sherlock Yearn**: all contracts listed on `yearn.fi/v3` plus yRoboTreasury. Critical only, 200k USDC max, payout capped at 10% of funds at risk, 1-hour exploit window. Base contracts are covered on Immunefi, so do not submit the same base bug to both.
- Flex core and allocator findings go through Mantis. Findings whose root cause is Yearn shared code go to the Yearn programs, not Flex.

## Asset selection
Fresh surfaces, in rough order of value: Vault V3.1.0 and Factory, Tokenized Strategy V3.1.0, Accountant, Auction/AuctionFactory, Splitter, stYFI suite, yCRV Boosted Staker. Confirm the exact deployed version before auditing. The repo can be newer than the live implementation; pull the verified source from Blockscout/Etherscan, compile the matching tag, and compare runtime bytes with the CBOR metadata stripped.

**Tokenized Strategy V3.1.0 asset identity.** The Immunefi asset named `Tokenized Strategy V3.1.0` is the shared implementation `0x310f5Db015E9d6E542fd41bd4542640790791e76` (`apiVersion() = "3.1.0"`, `FACTORY() = 0x310aC28ACF5E514abDbFF9Ab25e21f1bfe22bcAC`, `asset() = 0x0000000000000000000000000000000000000001`), not a strategy or vault. Strategies whose `apiVersion()` is 3.1.0 delegatecall to it; a live example is the yvUSD strategy `0x31c92Fe1DEF31e0a280f5a1BB7b30b4BB4B072A0` with supply above 1e3. Select the implementation in the form and name the affected clone in the report. Do not select a clone as the asset: the implementation is the in-scope code, and the PoC executes it through a delegatecall harness.

## Immunefi submission mechanics
- The program-name confirmation field is exact and case-sensitive. Use the program's internal `project` value, not the page title: `Yearn Finance`, not `Yearn Finance Bug Bounty`, and not the Sherlock `Yearn`. The dropdown must show the same program. If the form rejects the name, re-select the dropdown and copy its text; do not cycle through variants.
- Submission fees and credits apply. A fee is charged per report; valid reports, duplicates of valid reports, and private known issues earn credits back, while invalid, out-of-scope, self-duplicate, and public known issue reports do not. Submit only private/new root causes; never spend a fee on a public audit finding.
- Testing is local fork only. Mainnet and public testnet probing violate the program rules. Reports are English, asset-specific, with impact and PoC; automated scanner dumps and severity or asset misrepresentation are prohibited.
- F-1 severity wording: request High for permanent freeze of unclaimed yield, state Medium as the conservative fallback when no live strategy is in the vulnerable state, and do not claim Critical.

## Supply-floor dead-share over-mint (verified in Tokenized Strategy 3.1.0)
- `_accrue` mints dead shares to `DEAD_ADDRESS` when `_totalSupply(S) < MINIMUM_SUPPLY` (1e3), using `_convertToSharesFromTotals(profit, supply, oldTotalAssets, Math.Rounding.Up)`.
- Rounding up means any positive profit, even 1 wei, mints at least one whole share. At a high share price one dead share is worth far more than the profit that triggered it, so the mint confiscates holder value rather than unsolicited profit.
- Permissionless trigger: transfer 1 wei of asset, call `deposit(previewMint(1))`, then `redeem(1)` in the same block. Capital is recovered, attacker PnL is zero, cost is gas. Repeat once per block until supply reaches 1e3; up to 99.9% of assets can be permanently frozen.
- Reachability: `report()` is exempt from the floor, and `_totalSupply()` excludes unlocked buffer shares. A strategy with a small external supply and a large reported profit/windfall reaches the state. Check `totalSupply`, `unlockedShares`, `totalAssets`, `profitMaxUnlockTime`, `lastTotalAssets` on live strategies. A live strategy with supply above 1e3 is not currently vulnerable; the bug is latent for a new strategy launch.
- Severity: permanent freeze of unclaimed yield is High; if the frozen assets are principal, Critical. With no live strategy in the state the team may rate it Medium.
- Mitigation: `Rounding.Down`, or cap the dead mint by the profit value instead of share granularity.
- PoC pattern: live-accounting mock strategy, queue a reward, call `report()`, skip `profitMaxUnlockTime + 1`, then the 1 wei trigger. Assert dead shares minted and the holder's loss, and add a control at supply exactly 1e3 that mints nothing.

## Vault 3.1.0 surface already cleared
- `paused` is writable only by `EMERGENCY_MANAGER`; `_max_deposit` returns 0 before the hook and `_redeem` asserts first, so max-uint, custom-queue and hook paths do not bypass it.
- `deposit_hook`/`withdraw_hook` callbacks are the last statement after all state writes, and every value-moving entrypoint shares `@nonreentrant("lock")`; a hook reentering deposit/mint/withdraw/redeem reverts. Hooks are role-gated, so a malicious hook is an admin risk, not a permissionless High.
- The `_assess_share_of_unrealised_losses` guard (`users_share_of_loss < assets_needed`) fixes an overcharge/underflow; 3.0.4 reverts on the same input. Do not report it as a regression.

## Audit-known dispositions (do not re-report)
- stYFI `Voter._vote` decay bypass: Electisec Aug 2026 finding 2.6.1, Medium, developer response says intentional because YBC members are trusted. The mechanic is real (individual vote decays, YBC aggregate is submitted at `PRECISION`), but it is prior art, not a new Critical.
- `YBCElection` no-quorum: Electisec 2.9.1, Informational, developer says quorums are intentionally omitted. Do not re-report as a governance takeover.
- `BonusDistributor.finalize_period` zero-EMA 5x: yAudit May 2026 Teams report 2.7.1 describes the zero-revenue scenario (`prev_ema_revenue = 1` saturates the growth cap) and the constructor-cap brick. The 5x is the intended 80% cap after the constructor fix; known/design, not a new High.
- Vault 3.1.0 hooks/pause, Accountant, Auction/AuctionFactory, Splitter, and the YBC reward path: cleared negatives with byte-identical deployed code and passing PoCs. Do not reopen without a new code delta.
- yCRV Boosted Staker: no High. Deployed source matches `yearn/yearn-boosted-staker@4414d8e0`; 90k-call invariant campaign and Slither found no High/Medium.
- yvUSD `USDCToUSDS` (Sky LitePSM) and `MorphoCompounder`: source review found no High; PSM fee math, `_freeFunds`, `_totalConvertedInAsset`, and management functions are consistent. A focused fork audit of the two 3.1.0 strategies is still open.

## New Medium candidate from the teams suite
- `DiscretionaryFundingDistributor.refund` lacks `msg.sender == approvals[idx].team`, unlike `FundingDistributor.refund`. Any address can reduce any team's cost by paying the refunded token 1:1, rewriting `team_costs` and `global_costs`. PoC reduces `global_costs(4)` by `1000e18`. Medium access-control/accounting; no direct theft because the caller pays. Draft: `submission-dfd-refund.md`.
- `Team.return_funding` is permissionless and pulls the refund token from `msg.sender`, not from the team. A test must deal the token to the funder and approve the Team contract; the team keeps the claimed funding.

## Open leads to verify, not claims
- Refund-to-bonus farming: claim funding, have a third party return it, cost falls, `team_profits` rises, and the bonus rises. At the pinned block all five teams have period 4 revenue 0, so profit stays 0; re-test in a period where revenue exceeds cost and the bonus pool is funded. It is only a High if the bonus multiplier exceeds the refund cost.
- yvUSD 3.1.0 strategy stack: focused fork audit of `USDCToUSDS` (`0x31c92...`, `0xcaDf...`) and `MorphoCompounder` (`0x0e29...`) remains open.

