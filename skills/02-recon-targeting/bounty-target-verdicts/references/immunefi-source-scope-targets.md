# Immunefi source-scope target verdicts

Use this when an Immunefi (or Cantina) program lists source repositories or directories instead of a fixed address table. The paid surface is the listed file set, not the whole repo.

## Program recon rules

- Read the live scope page and record the exact listed files and directories. A repo with 60 contracts may pay for only 11 peripheral files; do not audit the core because the repo contains it.
- Record the paid commit or tag, not the default branch. Source-scope programs often tell you the tag is a fresh commit whose `contracts/` tree matches the audited tree.
- Read the known-issues repository before auditing. A report that shares a root cause with a listed known issue is not payable even when the code path is different.
- Resolve chains from the program page and the repo deployment file separately. When they disagree, treat the program page as authoritative and ask for written clarification before spending time on the extra chains.
- Get TVL from DefiLlama and compare it to the reward formula. A high TVL does not help when the paid surface is peripheral and the core is out of scope.
- When deployed value-moving functions are absent from repo HEAD and every available audit report, treat that drift as the priority P3 surface. Confirm the deployed implementation by exact bytecode or Sourcify, grep each audit corpus for the function name, and only then spend time on the live-only functions. WHY: the public repo and audits can describe an older release while the payable bug sits in code that only exists on chain.

## Target verdicts

### Superform v2

Status: PARKED, latest verified session. Evidence: `E:/audit/superform/findings/vault-edge-audit/REPORT-F-VA-01.md` and `VALIDATION-NOTE.md`.

F-VA-01 is a real High-impact accounting error: `skimPerformanceFee()` charges `(PPS - HWM) * totalSupply`, so a late depositor pays a performance fee on profit earned before entry. Unit tests and a live Base fork reproduce it, but the skim is manager-only, so it is not a strictly permissionless trigger. Secondary-manager takeover candidates were also role-gated. No permissionless principal-loss finding was confirmed. Re-open only on a new commit, a fee-model change, or a program ruling that a routine manager skim qualifies when the victim is an ordinary depositor.

### Metric OMM

Status: PARKED negative, latest verified session. Evidence: `E:/audit/metric/P0-GATE-SHEET.md`, `P1-SCOPE.md`, `P2-RECON.md`, `engagement-status.md`.

Scope was four repositories: pool-contracts, periphery-contracts, oracle-contracts, and Primacy of Impact, on Ethereum and BSC. Pool and periphery built after local library repair. Baseline tests: 343 pool, 262 periphery, 562 oracle. Three independent lanes were negative: 23 pool tests plus 5 invariants (90,000 calls), 18 periphery tests plus 15,000 fuzz runs, and 7 oracle auth tests. No permissionless principal-loss candidate. Known issues already cover SwapMath, liquidity adder, multiplier oracle, stop-loss watermarks, quoter partial fill, factory caps, and the 80-bin limit. Re-open only on a new paid commit or a scope change.

### Strata

Status: ACTIVE, latest verified session. Evidence: `E:/audit/strata/P0-GATE-SHEET.md`, `P1-SCOPE.md`, `P2-RECON.md`.

TVL about USD 32.6M on Ethereum. The program pays only listed files: TrancheDepositor, TwoStepConfigManager, CDOComponent, cooldown contracts, RoundingGuard, UD60x18Ext, all oracles and all governance. The core StrataCDO, Accounting, Tranche and Strategy are not in the asset table. Do not spend P3 time on the core except as context. Full build needs Hardhat dependencies; source review is unblocked.

### Pendle Boros

Status: GO CONDITIONAL for live-only surfaces. Evidence: `E:/audit/pendle-boros/P2-RECON.md`, `engagement-status.md`, and the candidate folders under `findings/`.

The paid surface is the deployed Router, MarketHub, Market, AMM and FIndexOracle set on Arbitrum. Repo HEAD `78403bf` is older and omits value-moving functions that exist on chain, including `cashInstantWithdraw`, `executeCashSwap`, OTC bond lock and release, `withdrawFromBox`, and `DepositBox`. Do not re-audit the stale repo's covered core first.

Primary candidate, cash swap cooldown bypass: `executeCashSwap` accepts `minAmountReceived = 0` with a no-op router, so `cashInstantWithdraw` leaves the cash in the user's cash swap box and `withdrawFromBox` pays the root without the 900 second cooldown. `CashSwapBadDebt.t.sol` passes 2/2 at pinned L2 block `528029901`; instant withdrawal `107.932265199252436610 ETH`, bad debt `70.248006908875735744 ETH` after a 10 day 50 percent average floating APR path, control equity `+37.684258290376700866 ETH` with zero bad debt. No validator key substitution; the live `DEFAULT_ADMIN_ROLE` holder is the liquidator. Evidence: `findings/cash-swap/REPORT.md`, `SUBMISSION.md`, `HUMAN-VERIFICATION.md`.

Gating unknown: the off-chain relayer policy for `withdrawFromBox` on the cash swap box. If it refuses, the finding degrades to a cooldown control bypass and the bad debt impact cannot be submitted. The 50 percent rate path also needs human review against the realistic-market clause.

Fallback candidate, OTC bond reserve: `lockOTCBond` moves cash to a shared cross-account reserve outside `enteredMarkets`; `liquidate` only settles the owner's markets. `REPORT-VERIFIED.md` passes 4/4 at L2 block `528020050`, but the release uses a test validator key substituted into the live validator storage slot. Fallback only.

Rank 3 CLO gate is negative: `_isPositionReduceOnly` dropped the old book-size and new-order-side checks, but CLO status is privileged, resting orders do not move funds, and fills re-check margin and CLO. Review: `findings/clo/REVIEW.md`. Rank 4 distributor has no verified source and about USD 40.5k custody; leave it parked until decompiled.

### Twyne

Status: NOT EVALUATED. Scope is 17 listed assets, including intermediate credit vaults, the vault manager, the factory and the Euler oracle router. TVL is small; the program pays 10 percent of funds affected with a USD 10,000 critical floor. Read the two audit reports and the known-issue clauses before committing.

## Verdict discipline

A negative target is not "no bugs"; it is a coverage ledger with the exact surfaces and test counts. A CLOSED verdict needs an evidence path. An ACTIVE target needs a paid-surface map and a known-issue exclusion list. Do not re-audit a parked target without a new commit, a new deployment, or a scope change.
