# SYMMIO and the Sherlock scope-drift scan, 26 Nov 2026

Full detail for the entries in SKILL.md. Durable documents live in
`C:/Users/TUF-GAMING/Documents/` (symmio-bounty-verdict, symmio-withdrawal-pass,
symmio-settlement-liquidation-pass, sherlock-scope-drift, superform-royco-intuition-gate).

## SYMMIO (Sherlock #5)

Live since 2024-08-08, last updated 2026-11-05. Critical max 808,808 USDC, min 80,000, payout
<= 10 percent of funds at risk; High USD 50,000 or up to 1 percent of damage; Medium 5,000;
Low 1,000; PoC every tier. Paid in USDC or SYMM, max 70 percent stable and min 30 percent
native token. 250 USDC native-Polygon deposit per report, refunded on close unless spam,
AI-generated or clearly out of scope. KYC not stated on the program page, so label unknown.

Economics: DefiLlama TVL USD 1,380,876 total (Base 574,780; Berachain 350,486; Arbitrum
316,447; BSC 56,996; Coti 37,849; Mantle 32,027; Sonic 11,256; Mode 1,035). 10 percent caps a
protocol-wide Critical at about 138k and a Base-only one at about 57k; 808,808 needs 8.08M at
risk. The page contradicts itself (min 80,000 floor vs the 10 percent cap). SYMM is USD
0.004361, market cap 3.64M, daily volume 12.4k, so a 30 percent token leg on an 80k payout is
5.5M SYMM, 0.66 percent of market cap and about two days of volume.

Scope pins: protocol-core develop 857312ca (2024-07-03), protocol-core version_0.8.4 bfd7bb23
(2024-10-23), duplicate of the first, perps-core main a7d4a20 (2025-06-12, package 0.8.4).
337 .sol files, 146 selected. perps-core main head 2026-10-06 (merge v0.8.5), branches 0.8.6,
fix/contract-audit-2026-10-14, fix/v0.8.6-hardening. The 2026-11-22 push is branch hardening,
not pinned source. `SYMM-IO/audits` is 404 (private), so prior art cannot be checked publicly.

Audits: Sherlock contests 85/108/144/427 plus Smart State, documented 0.8.1 through 0.8.5
(0.8.4 = Oct 2024, 0.8.5 = Feb 2026).

Withdrawal pass, negative. The docs' 12-hour model (initiateWithdraw, cooldownEndTime,
getWithdrawableTime, speedUp) exists ONLY in 0.8.5 (contracts/core, WithdrawFacet,
instantLayer), not in the pinned 0.8.4. In-scope 0.8.4 sets one per-address withdrawCooldown
only in deallocate (AccountFacetImpl.sol:63), deallocateForPartyB (:116) and
withdrawFromReserveVault (:132), checks it in withdraw (:29-32), has no reset path, and has no
unprivileged credit to free balances except own deposits. Bridge credits carry their own 12h
per-transaction timer and only the registered bridge can claim. Contest 577 had 76 reports
including #3, #6, #34, #41, #62 on withdrawal and cooldown; only M-1 (Muon settleUpnl DoS) was
accepted. Do not re-hunt withdrawal.

Settlement/liquidation pass, negative. Lane is structurally permissioned: settleUpnl needs
partyBStatus plus a Muon signature; every LiquidationFacet entry needs LIQUIDATOR_ROLE (grantRole
forbids it for any address holding partyA positions); disputes need DISPUTE_ROLE; the only
permissionless entry is forceClosePosition, price-bounded by the Muon high-low signature.
Two defects found, both DoS only, do not submit: (1) ForceActionsFacetImpl.forceClosePosition
verifies the settlement signature against quote.partyA (line 87) but calls
LibSettlement.settleUpnl(..., msg.sender, true) (lines 114, 123) while LibSettlement requires
quote.partyA == partyA (line 42), so settle-and-force-close reverts for every caller except the
quote's partyA; (2) LibLiquidation.liquidatePartyB computes value = A - remainingLf with
remainingLf = A - C + U, underflowing whenever U > C inside the NORMAL window (C < U < C + L - A
with A < L; example C=10, L=15, A=5, U=19). The window closes once the loss exceeds L, so it is
a transient revert. Contest 577 covers 10+ reports here (#11, #17, #20, #22, #33, #39-#42,
#45-#47, #52, #53), only M-1 accepted. VERDICT: close unless scope moves to 0.8.5/0.8.6.

Monitor: cron `fd6f1d7f135c` "SYMMIO scope & TVL watch", every 6h, no_agent script
`symmio_monitor.py` with state `symmio_monitor_state.json`; alerts on scope pin change,
lastUpdatedTimestamp, max payout, status, or TVL crossing USD 8M.

## Sherlock scope-drift scan

Script `opportunity-vetting/scripts/sherlock_scope_drift.py` (durable copy; the
scratch original was pruned), raw data
`E:/audit/sherlock-scope-drift-2026-11-26.json`, report in Documents. 41 programs: 30 with repo
pins, 11 address-only, 7 pins 404.

Drift is a disqualifier, not a lead. A pin behind HEAD means live code is not paid (SYMMIO:
1,224 ahead, live 0.8.5 out of scope). Use the scan to filter targets out, or to find programs
whose scope is "latest main" (Cantina style).

Biggest drift: SYMMIO 1,224; Mellow 729; IOTA 284; 40acres 205; Midas 109; Union 102 (pin 2023);
Seamless 64; Axal 54; Golem 54.

Scope near code, by payout: Aave V4 USD 2.5M (pin 2026-03-20, 26 ahead), Cap USD 1M (pin
2026-06-12, 0 ahead but 166 days stale), Scroll USD 250k (go-ethereum, not our stack), Tenor
USD 200k (pin 2026-08-28, 9), Puffer USD 100k (pin 2026-08-04, 11), USX USD 100k (pin 2026-03-30,
0), Vesu USD 50k (1), Alphix USD 30k (5). Address-only not worked: Veda USD 1M (13 addresses),
Moonwell USD 250k, Babylon/Paradex/Aero USD 500k each (Paradex blocked by Cairo toolchain).
GitHub compare caps files_changed at 300.

## Superform v2 / Royco / Intuition

- Superform v2 (Cantina): only asset is v2-periphery /src at latest main; v2-core NOT payable.
  Critical 20k-100k, High 5k-20k, 50% USDC Base + 50% $UP Base at 7-day VWAP, Medium
  discretionary $UP only, USD 20 fee, KYC, 199 findings in 209 days. Audits end 2025-11-30
  (Octane); 100+ commits since, but SuperVaultAggregator, ECDSAPPSOracle and SuperOracle have
  1, 0 and 0 commits since Dec 2025, so map the real fresh files first. No mainnet testing.
  TVL 11.58M across 13 chains, so the 100k cap binds.
- Royco (Immunefi): Critical 10% min 50k max 250k, 10 assets (srRoyUSDC, factory ETH/ARB/AVAX
  with all markets, Makina async strategy), USDC on Ethereum, USD 100 fee, KYC, PoC. TVL V2
  5.41M. Six audits, code frozen since 2026-09-24.
- Intuition (Immunefi): Critical 10% min 5k max 100k, 16 assets on Base and chain 1155
  (MultiVault 0x6E35cF57..., AtomWarden, TrustBonding, BondingCurveRegistry), USD 50 fee, KYC,
  PoC all severities. TVL not tracked by DefiLlama; measure on chain. Five audits through Oct
  2026 and a long known-issues list updated 2026-11-15 (default curve hookless 1:1, previous-epoch
  utilization ratios, fee threshold waivers).

## Follow-up gate sheet, Aave V4 / Tenor / Puffer (26 Nov 2026)

Document `C:/Users/TUF-GAMING/Documents/aavev4-tenor-puffer-gate-2026-11-26.md`.

- Aave V4 (Sherlock #300): max USD 2.5M, Critical USD 100k-2.5M (10% of funds, min 100k, needs
  at least USD 10k at risk), High 10k-25k, Medium 5k-10k, Low 1k-5k, paid in USD stablecoins.
  318 files, but only 34 selected, and they span BOTH sides: Hub (Hub.sol, HubConfigurator,
  HubStorage, AssetLogic, Premium, SharesMath, AssetInterestRateStrategy,
  AccessManagerEnumerable) and Spoke (Spoke.sol, SpokeConfigurator, LiquidationLogic,
  TokenizationSpoke, TreasurySpoke, AaveOracle, SpokeUtils, UserPositionUtils, EIP712Hash).
  Pin main cdacec50
  (2026-03-20), 26 commits behind HEAD 2026-11-11, repo pushed daily. Chains Ethereum, Avalanche,
  Base, Arc. TVL USD 776.8M. Spokes are governance-permissioned and trusted (a malicious Spoke is
  out of scope); only Hub invariant breaks pay. No mainnet testing, no automated scanning without
  manual verification.
  Pass 1 (26 Nov) on the 7 core files found no candidate. Artifact
  `E:/audit/aave-v4/pass1-2026-11-26.md`: 8 invariants mapped (liquidity backing, virtual
  shares, add/draw caps, premium conservation, health factor, target-HF liquidation, dust
  thresholds, deficit path); 5 hypotheses need tests (rounding drift in liquidation, Hub
  donations, payFeeShares receiver cap, deficit clearing all borrows, TokenizationSpoke).
  Remaining surfaces: TokenizationSpoke, TreasurySpoke, AaveOracle, PositionStatusMap.
- Tenor (Sherlock #407): max USD 200k, Critical 20k-200k (10%, min 20k), High 5k-10k, USDC.
  54 selected files from 414, mostly src/bundler adapters and src/callbacks. Pin 198bb45f
  (2026-08-28), 9 commits behind the branch head (2026-11-25). Chains Base, Mainnet, Arc. Nine
audits Apr-Nov 2026 including Sherlock Nov 2026. TVL not tracked by DefiLlama. VERDICT: negative,
no candidate. `git diff d3756dd..198bb45 -- src/` adds only LastFridayOfMonthCadence.sol, so every
bundler and callback file is byte-identical to the July 2026 Sherlock final commit (0 High, 0
Medium); the Nov 2026 review covers three files that are absent at the pin. Artifact
`E:/audit/tenor/pass1-2026-11-26.md`.
- Puffer (Sherlock #355): max USD 100k, Critical 25k-100k (10%, min 25k), High 10k-25k, Medium
  1k-3k, USDC. 53 selected files from 422 across mainnet-contracts and l2-contracts. Pin 5ebdeaa
  (2026-08-04), 11 commits behind HEAD 2026-10-13. TVL about USD 17.5M. 20+ audits (BlockSec,
  Cantina, SlowMist, Quantstamp, Creed, NM).

## Superform fresh-file map (26 Nov 2026)

Document `C:/Users/TUF-GAMING/Documents/superform-fresh-file-map-2026-11-26.md`. Base commit
8b8e5a0 (2025-12-01) to main: 255 commits, 274 files, but only 12 added and 1 modified in src.
Added: SuperVaultExecutor, SuperVaultBatchOperator plus their interfaces, UpOFT and UpOFTAdapter,
AbstractMorphoOracle, MorphoLendYieldSourceOracle, MorphoBorrowCostOracle, SuperformGasOracle, and
two ERC-4337 vendor files. Modified: SuperVaultAggregator (one cosmetic line). The three files the
team lists as focus (ECDSAPPSOracle, SuperOracle, SuperVaultAggregator) have 0, 0 and 1 commits
since the last audit, so the fresh surface is the executor/batch layer, the UP OFT cross-chain
token, and the Morpho/gas oracles, not the PPS oracle. Confirm the new files are deployed before
working them, because in-development features are excluded.

## Round 2 results (26 Nov 2026)

- Aave V4 pass 1 and 2: no candidate. Artifacts `E:/audit/aave-v4/pass1-2026-11-26.md` and
  `pass2-2026-11-26.md`. TokenizationSpoke mints ERC20 shares equal to Hub `toAddedSharesDown`
  and burns `toAddedSharesUp`, matching `Hub.add`/`remove` exactly (Hub.sol:210,234,456-473), so no
  share drift; TreasurySpoke is the owner-only skim path for untracked Hub liquidity. Remaining
  surfaces: AaveOracle, UserPositionUtils, PositionStatusMap, SpokeConfigurator.
- Aave V4 pass 3 also negative (`E:/audit/aave-v4/pass3-2026-11-26.md`): AaveOracle has no
  staleness check by design (external oracle trust), premium delta conserves premium debt
  algebraically, PositionStatusMap bit math and iteration are correct, and SpokeUtils/KeyValueList
  scaling is consistent with 1e26 = 1 USD. Static coverage of the 34 selected files is nearly
  complete; the only remaining Aave work worth doing is an invariant test of the liquidation
  rounding-drift hypothesis, not more reading.
- Aave V4 pass 4 and harness (26 Nov 2026): SpokeConfigurator and all four instances are clean
  (`E:/audit/aave-v4/pass4-2026-11-26.md`). The rounding-drift hypothesis is DISPROVED by both
  algebra and a Foundry fuzz harness (`E:/audit/aave-v4/rounding-harness`, 4 tests, 2000 runs
  each, all pass): `amountOut = floor(y*(A+1)/(S+1e6))` implies `ceil(amountOut*(S+1e6)/(A+1)) <= y`,
  so `remove` never burns more than the debited shares and the only possible drift is a surplus in
  the Hub's favor. Close Aave V4 for static work; no candidate after four passes.
- Superform escalation attempted (26 Nov 2026) and FAILED. Artifact
  `E:/audit/superform/gas-oracle-escalation-2026-11-26.md`. Upkeep undercharge only disables the
  auto-pause brake (`SuperVaultAggregator.sol:1292-1315`); it does not cause PPS staleness. Redeem
  requests are gated by `_validateStrategyState` (`SuperVaultStrategy.sol:1102-1106`), but the gas
  bug never sets `ppsStale`, so there is no code path to a user freeze. A keeper stopping is an
  offchain assumption the program excludes. Keep as Medium/Low, do not submit as Critical/High.
- Scope watch v2 built and run: script `C:/Users/TUF-GAMING/AppData/Local/hermes/scripts/scope_watch_v2.py`,
  report `E:/audit/scope-watch-v2-report-2026-11-26.md`, state `E:/audit/scope-watch-v2-state.json`.
  It diffs Cantina live (new listings, pot/fee/KYC/findings), detects scopes that say "latest main"
  or "at time of submission" (Superform is the only Cantina program with that scope), lists
  Sherlock new IDs, Immunefi launches in 30 days with max >= USD 500k, and DefiLlama protocols
  listed in the last 30 days above USD 1M matched heuristically against known programs. First run:
  15 new protocols, 12 unmatched, top NAVI Curator USD 10.1M, Valantis USD 7.9M, Vesper V2
  USD 7.8M, Swan DAO USD 7.5M, Mezzanine USD 6.6M. Matching is heuristic; verify coverage before
  treating an entry as uncovered. Cantina findings moved a lot in 8 hours (Morpho Midnight Adapter
  201 to 218), so competition is active.
- Scanner v2 top leads vetted 26 Nov 2026 (`E:/audit/scanner-v2-vetting-2026-11-26.md`): NAVI has a
  real HackenProof program (up to USD 300k, Sui Move lending_core + oracle, PoC, triage) but a
  reputation gate of 100 vs the operator's 60, and the USD 10M TVL is the cross-chain curator
  product, not necessarily the Sui scope. Valantis has no public bounty (Guardian audits only).
  Vesper's Immunefi listing appears closed and is absent from the 151 live programs. Lesson: TVL
  alone is not a filter. HackenProof and gate parsing were then added to the scanner: a targeted
  slug lookup tries base, base-protocol, first word and first-protocol, then parses reputation,
  PoC, total rewards and status from the page header. NAVI resolves to `navi-protocol` with rep
  100, PoC Required, $0 total rewards and active now. A full run takes about 1m42s because of the
  lookups; do not treat "unmatched" as an opportunity until the gate lookup has run.
- Weekly cron `14767f2cfc95` "Scope watch v2 weekly", Monday 09:00, no_agent, script
  `scope_watch_v2.py`, digest plus full report under E:/audit.
- Superform gas oracle: code-confirmed 1e9 undercharge on main 30027208. `SuperformGasOracle`
  returns Gwei with 0 decimals while `_scaleQuoteAmount` treats the pseudo-token answer as wei;
  default deploy price 1e6 Gwei. Impact is keeper/protocol revenue and the upkeep auto-pause never
  triggering, not user theft. Medium at best, and Medium pays discretionary $UP, so low EV. Do not
  submit as Critical. Artifact `E:/audit/superform/gas-oracle-validation-2026-11-26.md`.
  The later `BasefeeGasOracle` on a Nov branch documents the wei convention and calls the "Gwei"
  name a unit-confusion trap, which corroborates the intent.
- Morpho DoS hypothesis disproved: Morpho `SharesMathLib` uses VIRTUAL_SHARES 1e6 and
  VIRTUAL_ASSETS 1, so `toAssetsUp` never divides by zero. Artifact
  `E:/audit/superform/morpho-dos-disproved-2026-11-26.md`.
- Tenor: verified negative. Bundler and callbacks at pin 198bb45 are byte-identical to the July
  2026 Sherlock audit commit; only LastFridayOfMonthCadence was added, and the Nov 2026 review
  covers code not present at the pin. Artifact `E:/audit/tenor/pass1-2026-11-26.md`.


## Superform scope correction and gas-oracle candidate (post-pass, 26 Nov 2026)

The Superform pass-1 subagent reviewed `c3bbf04` (25 Nov 2026 feature branch), NOT the scoped
`main`. `gh api repos/superform-xyz/v2-periphery/commits/main` returns `30027208` (5 May 2026),
and at that sha `src/oracles/` DOES contain AbstractMorphoOracle, MorphoBorrowCostOracle and
MorphoLendYieldSourceOracle; the subagent's "Morpho absent" section is wrong for scope. The
branch's `BasefeeGasOracle` is a later replacement, not part of main.

Verified defect on main: `SuperformGasOracle` answers in Gwei (DECIMALS 0; deploy script default
1,000,000 Gwei) while the GAS_QUOTE to WEI_QUOTE consumer multiplies by the answer with no 1e9
factor, because both pseudo-token addresses have no code and `safeDecimals` falls back to 18.
Result: upkeep cost is under-quoted by 1e9. SuperVaultAggregator deducts `upkeepCost` from the
strategy and credits the keeper, so the loss lands on keeper/protocol revenue, not user funds.
Treat as Medium at best, with a real risk the program excludes it as gas/liveness; validate the
aggregator path, the concrete numbers, and the deployed feed before writing a report. Artifacts:
`E:/audit/superform/parent-verification-2026-11-26.md` and `pass1-2026-11-26.md` (the latter is
marked with a parent correction). Morpho oracles on main were read: debt conversions round up,
interest accrual replicates Morpho including fee shares, IRM failure falls back to raw values;
the earlier `getPricePerShare` zero-borrow-shares edge is disproved: Morpho SharesMathLib adds
VIRTUAL_SHARES 1e6, so `toAssetsUp` never divides by zero (see
`E:/audit/superform/morpho-dos-disproved-2026-11-26.md`).

## SYMMIO platform migration (5 Dec 2026)

The program moved to the new Sherlock Audit Engine on 3 Dec 2026 12:00 UTC. Old
`audits.sherlock.xyz/bug-bounties/5` 404s; the new page is
`https://app.sherlock.xyz/bug-bounty/programs/42` behind the Sherlock login (Clerk). The
public listing `app.sherlock.xyz/bug-bounties` still embeds the card JSON: 808,808 USDC max,
last_updated 2026-11-05, severities = critical only, deposit 25,000 cents (250 USDC),
ready true. bugbounty.fyi mirrors the 3 source assets (protocol-core develop + 0.8.4 pins),
and perps-core tags now run to version_0.8.6.7, so the live-vs-pin gap only widened.
Verdict unchanged: parked. The old monitor read the dead URL and silently rewrote its state
to nulls; `symmio_monitor.py` now watches the listing card, perps-core tags and the TVL 8M
trigger, alerting on a page update, payout/severity change, new release tag or TVL crossing.
The scope table itself still needs a logged-in check.


