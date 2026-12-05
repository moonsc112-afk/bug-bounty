# Verdict register, December 2026

Moved out of SKILL.md on 2026-12-04. USDT0 is replaced with the corrected close-out; the old entry carried a wrong single-DVN claim.

## Aera (Immunefi): PARKED 2026-12-03, 4 phases, no payable finding

Artifact: `E:/audit/aera/P0-AERA-2026-12-03.md`; scope JSON `E:/audit/aera/scope/aera-scope.json`.
29 smart contracts live on Ethereum/Arbitrum/Optimism/Base/Morph (all bytecode present). Source
pulled for 25 (Sourcify full match on Arb/Base, Blockscout on Eth/Opt); Morph source pulled in the 2026-12-04 re-pass.
Core: BaseVault guardian submit, Provisioner sync/async solver, PriceAndFeeCalculator. Leads to
test: per-user refund-lock overwrite, paused-period fee accrual, `convertUnitsToNumeraire` without
a paused check, fixed-price solver surplus, HWM reset. P1-P4 done: source 29/29, V1 and V2 fork harnesses, and the dormant V2 features activated on a Morph fork with owner/accountant impersonation. Epoch cap, dynamic premium, deposit and redeem cancellation behave as specified; no unprivileged bypass. Artifacts: `P1-AERA-2026-12-03.md` to `P4-AERA-2026-12-03.md`; tests in `E:/audit/aera/fork`. Weak remaining candidate: V1 paused-period fee accrual (manager-controlled). Re-open only if the V2 features are enabled on a live vault or the code changes.

2026-12-04 duplicate re-pass (the register was not consulted at P0): live reads show vault fee 0/0 and protocol fee 0/0 on all seven vaults (ETH gtUSDa/gtBTC/gpAAFalconX, Base/ARB/OP gtUSDa, Morph bgBTC V2), sync deposit disabled on gtUSDa USDC and gtBTC cbBTC, maxPriceAge 255s, and Morph V2 source now pulled from the public v3 repo. The request-lifecycle fork test PASSes: redeem direct exact, double-solve InvalidRequestHash, refund boundaries correct; deposit direct is blocked by the non-transferable unit hook. V2 drift updates do not accrue fees, latent while fee is 0. Later Morph-fork proof: the accountant can move the drift within the ±1% band and a colluding depositor extracts about 2% per cycle with no fee accrual; the program's out-of-scope prose excludes an untrusted accountant or solver and unsanctioned role collusion, so it stays not payable. PoC: E:/audit/aera/foundry/test/MorphDrift.t.sol. The paused-period fee candidate is dead at fee 0. No change to parked status; reopen only if fees or sync are enabled or the code changes.


## Symbiotic (Cantina): PARKED 2026-12-03, 4 phases, no payable finding

Artifact: `E:/audit/symbiotic/P0-SYMBIOTIC-2026-12-03.md`; scope JSON `E:/audit/symbiotic/scope.json`.
67 assets. Core/periphery/rewards/burners cloned at pinned commits (core 3b6add, Jan 2025) with
11 audit PDFs; the fresh surface is the address-only V2 set (VaultV2, UniversalDelegator,
WithdrawalQueue, adapters, Reactor), Sourcify source available. The pinned core is heavily audited
and old; do not re-audit it as fresh. P1-P4 done: sources pulled, queue/gate/e2e harnesses (5/5). No code bug found; remaining risk is adapter liquidity and adapter-reported `totalAssets`. Re-open only on new code or a live V2 vault.

Register-specific rules:
- Before recording "no source available" for a target, search the protocol's public audits repository and read its newest PDF. Audit reports supply function names, patch references, known-issue status and live-state coordinates even when the source repo is private; skipping that step parks a target on a false premise. Confirm the newest audited patches are present in the deployed ELF by grepping distinctive error strings, and treat acknowledged findings as coordinates for a NEW variant, never as findings themselves. When a PDF has no text layer, render its pages with `pymupdf` from the project venv and read the rendered images with vision analysis before closing the known-issues list; an unreadable audit is not the same as an absent audit.
- Record a verdict with its EVIDENCE PATH and the call/evaluation count, so a future session can
  trust the negative without re-running it.
- When the fresh-target survey yields no payable target, say so plainly and offer monitoring
  instead of forcing a weak one. A demo/preview contest, a post-audit Critical-only contest, or a
  points-based reward is not a substitute for a freshly deployed, unaudited, payable scope,
  spending a session on one is worse than reporting that the window is empty.
- An empty 30-day launch survey is not automatically an empty window: also check live payable
  programs outside the aggregator and watchlist that already have local source and an unfinished
  phase. A self-hosted program qualifies when its official docs state both a reward and a smart
  contract scope; verify those from the docs, not from an aggregator. Prefer that over forcing a
  weak fresh listing, because the code and the reconnaissance work are already on disk.
- Before starting a target whose source is not already local, check verified-source availability
  for its in-scope addresses and record `exact_match` status plus the bytecode-match result.
  A tree that does not byte-match deployment makes the target unauditable until verified source
  is obtained; do not spend a session deriving findings from it. If Sourcify returns 400 and the
  address is not a proxy, check Blockscout's smart-contract API before calling the contract
  unidentified, a scope can mix Sourcify-verified and Blockscout-only entries.
- When new code re-opens a parked target, extend that protocol's existing entry with the new
  surface's verdict; do not create a second entry for the same protocol. Search the register for
  the protocol name before inserting anything: long register files make an existing entry easy to
  miss, and a duplicate section leaves contradictory verdicts for the same protocol.
- A target whose listing is new but whose pinned code is old is not a fresh surface, note the
  code age in the entry so the next selection pass does not shortlist it again.


## Ostium (Immunefi): PARKED 2026-12-03, P0-P3, no payable finding

Artifact: `E:/audit/ostium/P0-OSTIUM-2026-12-03.md` to `P2-OSTIUM-2026-12-03.md`; fork tests `E:/audit/ostium/fork`.
16 contracts on Arbitrum, 11 proxies, source exact, 1.84M USD TVL. Audits: Zellic 2024/2025, ThreeSigma 2024, Pashov Jan 2026 (one high in trade-close settlement ordering, fixed). The deployed TradingCallbacks implementation 0x9214 is newer than public repo HEAD 8390ce4 (v1.5.0) and carries a decaying close fee absent from the repo and the audit. Close-fee math divides by an extra 1e2: max 1 percent of notional instead of the documented 100 percent. Protocol undercharge, not payable. Settlement ordering lag exists but is not exploitable: at the liquidation settlement the deposit is capped (maxDeposit 0, status RECLAIMABLE) and withdrawSettlementDelay is 2. Fork tests 6/6. P3 real close callback test (live Trading/Storage/Vault, open 10x long, deposit, withdrawal scheduled at the close settlement) shows pre-close price = close settlement price = next settlement price and claim = fair; the P2 lag was a mock artifact. Deployed diff adds only gov-only functions (PairInfos injectRolloverFees, PrivatePriceUpKeep order/price lag setters, Vault updateAccPnlPerTokenThreshold) plus the close fee. Pashov 2025 H-01/H-04/M-09 acknowledged. Fork tests 7/7. Re-open only if closeFee params, maxDeposit, or withdrawSettlementDelay change, or a new upgrade lands.


## Aster (Immunefi): PARKED 2026-12-03, P0-P1, no fresh surface

Artifact: `E:/audit/aster/P0-ASTER-2026-12-03.md`, `P1-ASTER-2026-12-03.md`; audits in `E:/audit/aster/audits`.
11 BSC contracts. AsterEarn Salus report at commit edeb7de covers Earn.sol and WithdrawVault.sol; deployed asBTC Earn is byte-identical to public repo HEAD 1472bad. USDF/asUSDF Halborn, USDF and asBNB PeckShield, asCAKE Salus. No fresh uncovered surface. Re-open only on a new implementation or new asToken.


## USDT0 (Immunefi): CLOSED 2026-12-04, no payable finding

Scope guard 42 EVM rules; six EVM legs and four extra chains verified negative; Stellar active and clean (peers to eight chains, OneSig 3-of-5 with the same signers as the EVM Safe); IOTA frozen (dead peers, rate limit 0). Tempo source is not public; audits GA-36/GA-58/OZ-17 report zero findings. Full correction and coverage: `references/usdt0-2026-12-04-correction.md`. Do not re-run the closed legs.

## Parked-target freshness check 2026-12-04

Four parked EVM targets were checked for new code or deployment before any reopen decision. All four stay parked.

- **Ostium**: TradingCallbacks proxy `0x7720fC8c8680bF4a1Af99d44c6c265a74e9742a9` on Arbitrum still points to implementation `0x9214159e33a48a252203fb47ba513b272b888f7d`, the exact implementation recorded at the Dec 3 pass. No upgrade. Reopen only if closeFee params, maxDeposit, withdrawSettlementDelay, or this impl changes.
- **Aster**: `astherus-contract/astherus-earn-contract` HEAD is still `1472bad` (2024-11-20), byte-identical to the deployed asBTC Earn. No new code. Reopen on a new implementation or a new asToken.
- **Symbiotic**: `symbioticfi/core` HEAD is `c273504` (2026-11-25), which predates the Dec 3 pass; no commits landed after the pass. The pinned audited core is still the old commit and the fresh surface remains the address-only V2 set. Parked.
- **Aera**: source was pulled from verified deployments, not a public repo; no repo drift signal exists. Reopen only if V2 features are enabled on a live vault or the code changes.

## Bounce.Tech (self-hosted docs bounty, HyperEVM 999): PARKED 2026-12-04, 6 passes, no payable finding

Artifact: `E:/audit/bounce-tech/VERDICT.md`, plus `PASS2-V130-REPORT.md`, `PASS3-FACTORY-UPGRADE.md`, `PASS4-EDGES-EXECUTE-REFERRAL.md`, `PASS5-FEE-BRIDGE.md`, `CORE-LEVERAGE.md`. Harness `contracts/test/BounceFork.t.sol` (3 tests) and `contracts/test/BounceEdges.t.sol` (10 tests), 13/13 pass at fork block 52,935,000.
Program: critical 10 percent of funds at risk, floor 15k USD, 10 USDC submit fee, Telegram only, KYC, ceiling about 25k on a live TVL of 252,950 USD (162 leveraged tokens).
Source: repo HEAD b4b39ba is v1.1.0 and does not match the deployed LT v1.3.0 (verified on HyperEVMScan, 19,524 bytes). Factory, GlobalStorage and HyperliquidHandler deployed source is identical to repo HEAD. The LT delta is 28 lines (4-arg mint with referral code, volume recording, try/catch rebates) and is part of the already audited PR #216 (Phage 3).
Verified negatives: atomic valuation identity 162/162 (`totalAssets = base + spot + accountValue(perpDexIndex)`); the earlier 18-LT mismatch was cross-call RPC skew. Registry 162/162 consistent. All 162 proxies 283 bytes sharing one implementation, storage layout unchanged, owner Safe 3-of-6, no timelock on `setLtImplementation`. `executeRedemptions` prepare/execute/cancel/duplicate correct. Precompile edges: negative `accountValue` clamped to 0, spot hold counted, dex routing correct. Streaming fee 2 percent x leverage (10 percent per year at 5x), dust banking holds. Fleet leverage notional/NAV within plus minus 25 percent of target for all 45 LTs with perp exposure (median -0.9 percent).
Dead leads: volume credited to the funded recipient is the Phage 3 L-03 fix, not a finding; a leverage drift of plus 49 percent was an artifact of using perp margin instead of NAV as the denominator.
Residual: HyperCore liquidation and bad debt, cross-block bridge settlement, 5x economics, ReferralsV2 in full (audited by Phage 3).
Reopen only on a new LT implementation version, new LTs in the factory, a new Factory or GlobalStorage deployment, or a program term change.


## Lido Lend (Immunefi, max USD 2M): PARKED 2026-12-04, P0-P5 exhausted, no payable finding

Final status after P5. Critical pays 10 percent of affected funds, max USD 2M, min USD 20k, and funds at risk are USD 2.325M, so Critical is available. The USD 2M is a reward cap, not a minimum TVL. The target is parked because every payable surface was swept without a candidate, not because Critical was unavailable.

Artifact: `E:/audit/lido-lend/P0-LIDO-LEND-2026-12-04.md`, `P3-LIDO-LEND-LANE1/2/3-2026-12-04.md`, `P4-LIDO-LEND-CRITICAL-LENS-2026-12-04.md`, `P5-LIDO-LEND-BADDEBT-2026-12-04.md`, `CORRECTION-FUNDS-2026-12-04.md`. Guard: `E:/audit/scope-programs/lido-lend.md` (36 rules, authorized).

Program: Critical pays 10 percent of funds directly affected, min USD 20k, max USD 2M; High max USD 100k; no KYC; PoC against deployed contracts on a fork. The USD 2M is a reward cap, not a minimum TVL.

Deployed commit 9c0ba345 byte-matches the Cyfrin checksums for 53 files: 0 Critical, 0 High, 8 Medium (4 resolved, 4 acknowledged), 27 Low, 21 Info. One market only, WETH/wstETH; factory emitted one MarketComponentsDeployed. Funds at risk on 2026-12-04: supply 1020.2186 WETH plus collateral 389.7658 wstETH at 1.250827857 WETH = 1507.7484 WETH, USD 2.325M at ETH 1542.11. Collateral was verified against all 8 borrower positions, not a token-balance donation; the earlier 152.14 wstETH figure in P0/P2/P3 was wrong and is corrected in `CORRECTION-FUNDS-2026-12-04.md`.

Verified negative: lane 1 hook/settle (16 hook, 14 reentrancy, 54 settle, 4 invariant); lane 2 activation/queue (89 activation, 47 queue, 113 scenario, 2+3 invariant at 256x16); lane 3 factory/ERC4626/oracle (55 factory, 92 ERC4626, 305 oracle unit, 11 oracle invariant). P5 bad-debt queue harness 2/2: full bad-debt liquidation clears debt and collateral, so no untracked bad debt; root gate blocks settle before liquidation. Live fork probe 6/6, including deposit and fallbackExit. 2M brute-force cases found no settlementSlice budget violation. No fresh candidate. The four post-audit oracles are undeployed; Chainlink missing answeredInRound and Usdy missing source timestamp are hardening only.

Reopen only on new code or a new market, the oracle adapters deployed to a live market, or a fresh lead. Do not re-run lanes 1-3.

## Rysk Finance (Immunefi): PARKED 2026-12-04, no payable finding

Program: max USD 150k, paid submission USD 50, KYC, PoC on a local fork, AI-authored reports banned. 27 assets (13 Ethereum, 14 HyperEVM): V12 core (Controller, MarginPool, Oracle, OtokenFactory, MMarket, MarginCalculator), physical-settlement vault, Lean Gamma AddressBook. Source verified via Sourcify; the core repo is private.

Verified negative: physical call partial exercise settles exactly (pool returns to baseline, redemption balance zero); one-collateral-per-oToken cap and zero-expiry rejection hold; OTC digest binds chainId, both parties, both assets, both amounts and nonce, batch anti-replay, ERC1271 limited to own balance; `ingresso_newUserPosition` is operator-only with no permissionless open. Residual: quote and confirmation fields are not cross-checked on-chain, so a malicious operator relayer could open a mismatched position; that is centralization and off-chain trust, not payable. The signed validUntil is also not enforced: an expired quote (validUntil = block.timestamp - 1) is accepted by ingresso_newUserPosition; PoC E:/audit/rysk/foundry/test/ExpiredQuote.t.sol PASS. Operator-trusted, not payable.

Artifacts: `E:/audit/rysk/PHASE1-H1-2026-12-04.md`, `PHASE1-H9-H3-2026-12-04.md`, `PHASE1-H5-2026-12-04.md`, `PHASE3-PRIVILEGE-2026-12-04.md`, `foundry/test/`. Reopen only on a new implementation, a permissionless operator relayer, or a scope change.

## Nado (HackenProof, Ink): C-1 deleverage proven, report drafted, submission pending rep 100

Target: `nadohq/nado-contracts` v1.7.0 (93ea94b), Ink 57073; program max USD 500k, rep 100, PoC required, no KYC. Live: Clearinghouse `0xD218103918C19D0A10cf35300E4CfAfbD444c5fE`, Endpoint `0x05ec92D78ED421f3D3Ada77FFdE167106565974E`, PerpEngine `0xF8599D58d1137fC56EcDd9C16ee139C8BDf96da1`; sequencer `0xA875966f05d2b4149CD889aAB7D93Fe8252C633A`.

- C-1: `ClearinghouseLiq.deleverageImpl` accepts a sequencer-supplied `priceX18` with no oracle bound and no underwater precondition; the `Deleverage` tx is unsigned and the verifier signs only the batch hash. PoC PASSED on fork block 62,881,134: long vQuote -771.97e18 -> +15,274.30e30, short +1,025.60e18 -> -15,274.30e30, short health -15,274.30e30, insurance 1,408,728.13e18. Report `C:/Users/TUF-GAMING/Documents/nado-C1-deleverage-report.md`; PoC `E:/audit/nado/poc/test/Deleverage.t.sol`. Submission blocked on rep 100 (account at 80).
- M-1: `BaseWithdrawPool.submitWithdrawal` marks `markedIdxs`/`minIdx` before the low-level transfer; a false return consumes the claim, funds stay in the pool, only owner `removeLiquidity` recovers. Harness PASSED `E:/audit/nado/withdraw-poc/test/WithdrawFailure.t.sol`.
- L-1: `TransferQuoteV2` reuses `TRANSFER_QUOTE_SIGNATURE` and leaves `feeX18` outside the digest; `VenueDeposit`/`VenueTransfer`/`WithdrawCollateralV2` share the gap. Low.
- Do not re-run the v1.3.1-v1.7.0 delta without checking the report/submission status. Reopen if a new implementation lands or the program changes terms.

## Orca (Immunefi, max USD 500k): PARKED 2026-12-05, no payable High/Critical

Deep hunt 5 Dec: xORCA multi-user/donation/index NEGATIVE (5 tests, 629 DV); positions bundle/locked/reward NEGATIVE (693 tests + 18-check deployed probe); Token-2022 hook reentrancy NEGATIVE at runtime; deployed .so byte-identical to live ProgramData `c422b22...`, dispatch 65/65, no deployed-only handler. Fee/metadata/migrate residuals negative/known; Sec3 2025-06-23 P1-L-01/P1-L-02 and OtterSec 2024-08-21 acknowledged, not re-reported.

Medium adaptive-fee finding HOLD: scope out-of-scope "Lack of liquidity impacts" and duplicate Sec3 2025-06-23 P1-L-02. Do not submit. Reopen only on a program upgrade or scope change. Artifacts: `E:/audit/orca/deep-veins/`, `submission/ADAPTIVE-GAP-M-01/`.

## Wormhole (self-hosted bounty.wormhole.com, Critical up to USD 500k): PARKED 2026-12-04, no payable finding

Artifact: `E:/audit/wormhole/engagement-status.md`. Source-only scope, HEAD `3b1f0d7`, NTT tag `v2.1.0`. Verified negative across five reviews: txverifier commit `8a3945d` (reorg cache, txHash provenance, relevance filter, zero-origin ALGO), notary `4725d90` (atomic Pop checks ReleaseTime), governor notional (max price, full VAA signing digest, validated flow cancel), NTT EVM approval/replay/rate limiter and NTT Solana replay PDA `(chain, id)`, Sui/Aptos VAA (active guardian set, quorum, increasing indices, digest consume). No PoC, no submission, 5000 W deposit avoided. Reopen only on new commits in txverifier/notary/governor, a NTT tag after v2.1.0, or new assets in scope.

## Metric (Immunefi, max USD 500k): PARKED 2026-12-04, multiplier lane known issue, no payable finding

Artifacts: `E:/audit/metric/P0-METRIC-2026-12-04.md`, `P1-METRIC-2026-12-04.md`, `P2-METRIC-2026-12-04.md`. Program live 10 Nov 2026, no KYC, runnable PoC. Scope: `Metricxyz/oracle-contracts` plus deployments on 10 chains. P1: build at solc 0.8.33, 562 tests pass, live Base MultiplierOracle `0x6c38...F166` version 1.1.0. P2: consumer exists (`MetricOmmPool.sol:757` calls `getQuote`), but `Metricxyz/Known_issues/README.md:31-36` lists `Multiplier oracle (ScheduledMultiplier)` as reported October 2026 with fix pending, and line 25 makes reports sharing its root cause ineligible. QuoteSafety fuzz 20,000 runs per test passes, including huge margin, huge multiplier, near-zero denominator, and 100 percent ratio deviation; no math invariant violation. No submission. Reopen only when the ScheduledMultiplier fix is deployed with published details, or a new component outside the known list appears.

## Origin Protocol (Immunefi, max USD 1M): PARKED 2026-12-05, no payable finding

Artifact: `E:/audit/originprotocol/P0-ORIGINPROTOCOL-2026-12-05.md`, `P1-ORIGINPROTOCOL-2026-12-05.md`, `P2-ORIGINPROTOCOL-2026-12-05.md`, `P3-ORIGINPROTOCOL-2026-12-05.md`, and `engagement-status.md`. P0 gate GO, no submission. Fresh scope added 3 Nov 2026: wOETH Master (Base `0xa033...`) and Remote (Ethereum `0xa033...`), CCIP adapters (`0x0357...`), Superbridge adapters (`0x0F12...`). Repo `originprotocol/origin-dollar` HEAD `9f8d470`; deployed implementations byte-match Sourcify for all four contracts. Live `checkBalance(WETH)` is 7,196 WETH, about USD 11.17M at ETH USD 1,552.09. No audit in `originprotocol/security` covers crosschainV3; docs audits map only crosschain v1 to Sigma Prime Feb 2026. Rules exclude documented cross-chain behavior, but allow a distinct implementation flaw; third-party bridge bugs excluded. P1: build exit 0 over 896 files, 2,293 unit tests pass, 106 fail only on missing `MAINNET_PROVIDER_URL`, 10 V3 Remote fork tests pass; adapter inbound review found no replay or auth bypass. P2: 7 tests pass (Master state machine, Remote allowance, mint failure); deposit/withdraw preserve `checkBalance`, adapter swap keeps pending, `adoptPendingMessage`/`processStoredMessage` deliver once, mint failure still acks. P3: public gist claiming a permanent NACK wedge was retested and disproved; `triggerClaim` retry succeeds, total 8 tests pass. No unprivileged trigger for NACK or short delivery. PARKED, no payable finding; reopen on new implementation, rule change, or a new unprivileged path.

## Alchemix v3 (Immunefi, max USD 150k): PARKED 2026-12-05, FluidLite pre-deployment candidate, no payable

Artifacts: `E:/audit/alchemix/P0-ALCHEMIX-2026-12-05.md`, `P1-ALCHEMIX-2026-12-05.md`, `P2-ALCHEMIX-2026-12-05.md`, and `engagement-status.md`. Repo `alchemix-finance/v3` HEAD `dab2c58` (3 Dec 2026). Fresh surface after latest audit (Nethermind, 2 Feb 2026): `MorphoBlueMarketStrategy.sol` (PR 64), `IporFusionStrategy.sol` (PR 66), async `EtherfiEETHStrategy`/`SFraxETHStrategy`, and Fluid lite ETH deploy (PR 67). Program max USD 150k, Critical min USD 20k, no KYC, PoC required, USDC payout. TVL USD 29.97M. Live Base Morpho strategy `0x688af26bb164fda2c9c87fcb9066e38ef28fc3ef` holds 224.955 USDC supplied with 556.528 USDC available liquidity. P1: source build lite exit 0 over 224 files; full via_ir build stopped after 20+ minutes. P2: five fork suites pass, total 240 tests, 0 fail: Morpho 31, Ipor 58, FluidLite 50, Etherfi 57, SFrax 44. `_expectedMarketBalances` matches `MorphoBalancesLib`; MYTStrategy/vault-v2 deallocate accounting is consistent; FluidLite price guard, fee gross-up, and Lido exit tested; async LST queue/claim tested. No payable candidate yet. Next: live edge cases for FluidLite/Ipor, then park.

P3 2026-12-05: FluidLite `0x45d4...` is deployed but `killSwitch=true`, `realAssets=0`, allocation 0, and absent from the vault's 8 adapters; Ipor has no deploy record. Code gap: `_deallocate` direct and the early return in the swap path pay idle WETH without `_requireAboveFloor`; when the live iETH price is below the lower bound, `_totalValue` clamps the leg up and a withdrawer exits at the overstated NAV. PoC `test_deallocate_direct_bypasses_price_floor` PASS. No payable finding until FluidLite is funded or attached. Artifacts `E:/audit/alchemix/P3-FLUIDLITE-FLOOR-2026-12-05.md` and `P3-ALCHEMIX-2026-12-05.md`. Parked 2026-12-05; reopen only if FluidLite is funded and attached or Ipor gets a live deployment.

## Extended (X10 Ltd, self-hosted security@extended.exchange, Critical up to USD 500k): PARKED 2026-12-05, no payable finding in public Solidity, engine private

Program: first-party email bounty, USDC on Ethereum, amounts at sole discretion, KYC/KYB, report within 24 hours of discovery, first report wins, confidentiality, no published scope asset list, SDK out of scope, "avoid repeated negotiations" means no real appeal. Policy page last updated about Sep 2026, before the chain migration. Artifact: `E:/audit/extended/VERDICT-2026-12-05.md`.

Stale label: the X post calls it Starknet perps, but the Starknet to Arc migration completed 22 Oct 2026. Arc is Circle's EVM-compatible L1 with USDC gas. The docs audit page still lists only ChainSecurity and Code4rena on the legacy Starknet code; no Arc audit is listed, and chainwatchdaily says the same.

Live surface, both ERC-1967 proxies verified on Blockscout: settlement `0x4445aacacc2de174b77b37eb27529ce0b36bc580`, implementation PerpSettlement `0xd64255A9F53C5E4438efeE479171eC1470BBfF1B`, Solidity 0.8.36, verified 27 Nov 2026, 26,865 char main source plus 35 files, imports ISP1Verifier, StateDiffDA, SettlementEffects, SettlementAccess; asset holding `0x89103959eef431bea308027b8a5073c5ddc867a2`, implementation `0xA70F1296869DA9D7CB69578123F21888E6dB2B62`. DefiLlama TVL USD 76.83M. Only Critical is worth hunting (unintended financial consequences); High is liveness and Medium is API performance, which miss the loss-of-funds gate.

Report-interception trap: bountiesalert.com/program/extended-exchange lists Critical USD 4k to 5k and a wildcard web scope with templated copy used on unrelated domains, contradicting the official page by 100x. Never submit there; it leaks the finding and kills first-report status.

Hunted 2026-12-05. Harness at `E:/audit/extended/harness`: 3/3 tests pass, including a live fork at block 27,299,131 (drpc archive) with the real proxy, roles and storage, and the verifier mocked. Pre-custody `DepositConsumed` leaves a local ticket refundable; withdrawal to the settlement parks unclaimable funds. Production probe: last 1,000 `OwnerWithdrawalSettled` events, 947 Forwarded, 50 Transferred, 3 Returned, 0 Parked; `parkedStakes(settlement, USDC)=0`; all pre-custody `DepositProcessed` are salt 0. No live loss, no payable finding. The public Solidity layer is thin; the $500k is in the private Rust engine. Reopen only if the engine source or scope appears, or the program publishes an asset list.

## Fira UZR (Sherlock #46): P0 2026-12-05, GO P1, 9 contracts

Artifact: `E:/audit/fira-uzr/P0-SCOPE-2026-12-05.md`. Scope 9 Ethereum contracts, old program #227. Market id `0xa597...340e`: loan USD0, collateral bUSD0, oracle `0x30Da...`, IRM `0xdfCF...`, ltv 88%, lltv 99.99%, whitelist vault. Live state: supply 445,887,641 USD0, borrow 420,342,033 USD0 (94.3% utilization); PermissionedSisuVault holds 445.9M USD0; single `permissionedAddress` `0x81ad...`. Oracle `price()` is 1e36 and both feeds are StaleOracleFeed `0xFDF9...` which always returns 1e8 and block.timestamp, so a 2.1% bUSD0 market discount (0.9786 vs USD0 0.9988, DefiLlama) is invisible and liquidation cannot track a depeg. Three audits on UZR (Sherlock Nov25, Spearbit Nov25, yAudit Dec25). Next P1: map bUSD0 mint/redeem and secondary market, audit dual LTV path (`enableLtv`, `liquidateExpiredUSL`, uslLiquidator zero) and the USLMigrator. Deposit 250 USDC, Critical min 200k. P1 2026-12-05: no payable finding, artifact `E:/audit/fira-uzr/P1-2026-12-05.md`. The 7-field read corrected lltv to 99.99% and whitelist to the U0R vault; the 1:1 oracle plus 0.9786 market price leaves no unprivileged borrow path unless bUSD0 falls below 0.88.

## Fira Protocol V1 (Sherlock #47): P0 2026-12-05, GO P1 priority 2

Artifact: `E:/audit/fira-v1/P0-SCOPE-2026-12-05.md`. Scope 41 entries: 37 EVM addresses plus four 32-byte market ids (`0xb315...` USDC/wstETH LLTV 87%, `0xca30...` BT/PT 89%, `0xc48c...` BT/PT 89%, `0x39d3...` USDC/cbBTC 88%), all verified. SisuVault holds 598,286,824 USDC against 595,673,235 shares; LendingMarket main market supply 607,931,525 USDC, borrow 8,211,268. Six audits including the Sherlock V1 contest Feb26. Next P1: SisuVault `reallocate`/caps/timelock, then Action facet storage and callback auth, expired FiraMarket accounting. Deposit 250 USDC, Critical min 50k. P1 2026-12-05: no payable finding, artifact `E:/audit/fira-v1/P1-2026-12-05.md`; the unauthenticated `swapCallback` needs a CouponToken holding floating FW, not proven reachable. P2 2026-12-05: AMM, token layer, LiquidityInjector, ActionAddRemoveLiqV3 reviewed, no payable finding, artifact `E:/audit/fira-v1/P2-AMM-TOKEN-2026-12-05.md`.

## Seamless Leverage Tokens (Sherlock #39): P0 2026-12-05, GO P1 limited

Artifact: `E:/audit/seamless/P0-SCOPE-2026-12-05.md`. Scope 22 entries, 16 unique (11 Ethereum, 11 Base), all verified. Manager proxies `0x5C37...` (ETH, impl `0x9D04...`) and `0x38Ba...` (Base, impl `0xF91...`); 10 live LeverageTokens on Ethereum, 1 on Base. Largest: WSTETH-ETH-25x with 2,724 wstETH collateral, 2,615 WETH debt, equity 108.9, ratio 1.0416. Pot only 100k. Next P1: LeverageRouter `onMorphoFlashLoan` auth, PricingAdapter price manipulation, RebalanceAdapter auction, management fee dilution. No published audit list. P1 2026-12-05: callback and pricing closed, no payable finding, artifact `E:/audit/seamless/P1-2026-12-05.md`; rebalance auction and Velora remain unread. P2 2026-12-05: **PoC PASS but dust impact**, `LeverageManager.rebalance` accepts arbitrary `tokenOut`/`amountOut` when a LeverageToken is below the pre-liquidation threshold; attacker paid 1 USDC unit and received the manager's 1,875 units (0.001875 USDC) from SIUSD-USDC-11x (ratio 1.0936 below 1.0941 threshold). Not payable at current balances. Draft: `E:/audit/seamless/FINDING-rebalance-drain-2026-12-05.md`, test `poc/test/SeamlessRebalance.t.sol`. Eligibility sweep 2026-12-05: WSTETH-ETH-25x $151.6k equity at ratio 1.0416 vs 1.0385 threshold, not eligible; sUSDS-USDT $222 not eligible; SIUSD $15.67 and RLP underwater are the only eligible, so no material target.


