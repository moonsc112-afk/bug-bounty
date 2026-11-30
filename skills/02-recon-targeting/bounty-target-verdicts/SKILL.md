---
name: bounty-target-verdicts
description: "Use when picking a bounty target: check past verdicts."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [bug-bounty, audit, target-selection, verdicts]
    related_skills: [audit-competition-hunt, new-feature-bug-hunt, bugbounty-target-selection]
---

# Bounty target verdict register

## When to Use

Load this before choosing or starting a bug-bounty / audit-contest target, and before re-auditing
any surface of a previously examined protocol. It records what has already been verified-negative
so a session is not spent re-deriving the same dismissals.

Consult this BEFORE spending a session on a target. Each entry lists surfaces already
verified-negative with evidence, so they are not re-audited. Re-open an entry only when the
target ships NEW code touching that surface (check commit dates, not listing dates).

For Pendle Boros, see `references/pendle-boros.md`; its cash-swap candidate is blocked on an
off-chain relayer attestation, not ready to submit.

For live-only source-scope target notes, see `references/immunefi-source-scope-targets.md`.

Companion skills: `audit-competition-hunt` (acquisition/build/campaign procedure),
`new-feature-bug-hunt` (freshness verification), `bugbounty-target-selection` (rep gates).

## Parallel (Immunefi) - CLOSED 2026-11-24, no payable finding

Closed. Do not reopen without a new deployment or scope change. Local evidence, if any, is under `E:/audit/parallel/`.

## NEAR Intents (HackenProof, 2 programs x $300k): PARKED, 5 passes, no Critical

Artifacts: `E:/audit/near-intents/NEAR-INTENTS-TRACE.md` (full 5-pass evidence),
`ftv-review.txt` (extracted ToB audit), `survey_launched30.json`.
Repos: `E:/audit/near-intents/intents` (Windows); WSL `Ubuntu-24.04`
`~/audit/near-intents/{omni-bridge,btc-bridge,mpc}`.

Do not re-audit these, each was closed with evidence:

- **defuse engine core** (`contracts/defuse`): signature -> verifying_contract -> deadline ->
  key ownership -> nonce verify+commit chain is complete; `Deltas::finalize()` enforces global
  token conservation (greedy two-pointer matcher, leftover => `UnmatchedDeltas` => whole tx fails).
- **defuse payload/signature layer**: 7-standard dispatch maps curves correctly, per-standard
  digests give domain separation; WebAuthn implements the W3C steps incl. challenge binding.
- **BTC light client**: the deprecated `verify_transaction_inclusion` v1 internal-merkle-node
  weakness is real but the bridge calls **v2** (`satoshi-bridge/src/btc_light_client/mod.rs:240`).
  U256 carry algebra post-fix #683 is correct; ETH2 merkle depth/index come from fork constants,
  not attacker input; Dogecoin AuxPOW shift-wrap is gated by `#[trusted_relayer]`.
- **omni-bridge NEAR**: `fin_transfer_as_dao` is DAO-role-gated; `TokenDeployer` restricts
  bind_token/log_metadata; the `locked_tokens` fix is coherent across bound/deployed/pre-bind states.
- **omni-bridge EVM** (core, Wormhole, Hyperliquid, BridgeToken, SelectivePausable): chain id +
  nonce + accounts bound into the signed payload; slither on Box = 65 contracts / 64 detectors /
  **2 informational** (one a false positive). `SECURITY.md` lists known issues H-01/H-02/L-01..05.
- **omni-bridge Solana**: signature params bind the ACTUAL on-chain mint+recipient keys,
  malleability checked, serialization complete, nonce bitset atomic. The `used_nonces`
  `init_if_needed` front-running edge is **refuted at Anchor-source level** (see lesson below).
- **omni-bridge Aptos/Starknet**: both fin/init/deploy paths sound; Starknet reverses keccak
  endianness and uses 251-bit nonce words correctly.
- **near/mpc**: `threshold-signatures` is a CRATE inside mpc (standalone repo 404s). Five audits.
  ToB-NEARFTV-4 (HIGH, vote spoofing) is **fixed soundly** via `assert_caller_is_signer()`
  (signer == predecessor). A full scan of mutating API methods found **no sibling gap**, the 5
  unguarded ones are permissionless-by-design; `clean_invalid_attestations` protects in-use nodes.

Why parked: mature code (5 MPC audits, SECURITY.md on two legs), every money path consistently
guarded. Odds of a solo Critical are low relative to the effort.

## Aero / dromos-labs metadex (Sherlock 437, $500k Critical): EXHAUSTED, both repos closed

Detail `references/aero-metadex.md`; artifacts `E:/audit/aero/{AERO-TRACE,SLIPSTREAM-LANE}.md`.

- `metadex-public` (`V3/src`, 44.5k LOC) @ `2ce1816`, PARKED after 4 passes: relay, pools,
  voter/vpm, metarouter, leaf/migration, factory closed; slither 8 false positives; 409,600
  invariant calls, 0 violations.
- `metadex-slipstream-public` (CL, 15.6k LOC) @ `f99f209`, source == ChainSecurity final commit
  `cf1ae46` == VERSIONS 1.1.0, no post-audit delta; Base `clPoolImplementation 0x1642…E89f8`
  byte-identical to the compiled repo. Six lanes closed 2026-11-27: gauge/reward accounting, seam
  to LeafVoter/VRM, `rewardGrowthInside` monotonicity (3 x 20k fuzz, harness in `test/`), Arc and
  Robinhood native paths, fee modules/hooks, LpMigrator, lens quoters and role matrix. The only
  live mechanism found is CS #033, Risk Accepted.
- No residual surface. Re-open only on a new commit in either repo, a new deployment or chain, or a
  new audit report that changes the known-issue set.

## Inverse Finance (Mantis, Ethereum): JD-01 rejected; sDola JIT Low filed; otherwise exhausted

Full detail: `references/inverse-finance.md`. Artifacts: `E:/audit/inverse/findings/`,
`JD01-report-en.md`, `Laporan-Temuan-Inverse-Finance-JD01.pdf`; repos under `E:/audit/inverse/`.
JD-01 (permissionless slash nets bad debt against pessimistic collateral value, juniors pay)
had two passing fork PoCs and was still REJECTED: the team classifies the mechanism as intended
(jrDOLA's role, pessimistic oracle intended, reviewed before). Do not re-report or re-argue it.
A post-rejection new-surface pass over all `src/` commits since Oct 2025 found nothing. The
sDola JIT Low is a later filing under the same program; its gross +9,814 DOLA is net negative
after the DBR cost, so it was filed as Low with the net disclosed, status `new`. The
GovernorMills quorum memo (24,000 INV = 3.3 percent; 2-day timelock; Guardian can cancel) was submitted 28 Nov 2026 as `cmwznudt1001208k1dx46kali`, status `new`.
Otherwise treat Inverse as exhausted unless a new contract ships.

## Exactly Protocol (Cantina, Optimism + Base): PARKED 2026-11-23, no payable finding

Program: `exactly-bug-bounty`, top reward $25k Critical (10% economic damage, needs about $250k loss), High $5-10k. 54 contracts, self-triaged, $50 deposit refundable for legitimate reports, KYC required, PoC mandatory for High/Critical. Busy competition (60-67 submissions in 11 days). Full evidence: `E:/audit/exactly/verdict-exactly-2026-11-23.md`, fork PoC `E:/audit/exactly/poc/` (6 tests pass at Base block 61058483), scope guard `E:/audit/scope-programs/exactly-cantina.md` (54 active rules).

**The shortlist claim that Oct 2026 commits were fresh functional code was wrong.** `8ac093a1` (15 Oct setup wARS), `13d99979` (19 Oct upgrade auditor/debt roller, deploy flash loaner), `80c28e11` (22 Oct tokenized stock setup) and `86b3a641` (28 Oct deploy stock markets) changed only deployment JSON, hardhat config, `.openzeppelin` state and changesets. No `.sol` source. `Market.sol` last changed 21 Apr 2026, `Auditor.sol` 15 Sep 2026 (NatSpec only), `InterestRateModel.sol` 22 Oct 2025. The features behind the deployments were audited by ABDK: Non-Collateral Markets (17 Sep 2026, PR #815 `6c022f3`, 0 Critical/Major/Moderate) and Flash Loan Adapter + Inverse Price Feed (19 Oct 2026, `371e41a` fixed in `9bf6024`, 16 Minor only). Both PDFs are linked from the program page as known issues, so CVF-1..6, adjustFactor 0, inverse-price staleness and FlashLoanAdapter leftover sweep are all known and non-payable.

**Lead `ProposalManager.checkLiquidity` was tested and retracted.** It ignores `nonCollateral` (source unchanged since 1 Oct 2025, selector `0xcd36d9fc` present in Base `0xB92E0A6E...` bytecode) and passes for a wARS-only or empty account on Base fork block 61058483. But `Auditor.accountLiquidity` gives wARS zero borrowing power, a real floating borrow at Base USDC reverts `0x15d58176` (`InsufficientAccountLiquidity`), `ExaPlugin.collectCredit` forwards `msg.sender` as borrower so there is no caller bypass, and `preExecutionChecker` never calls `checkLiquidity`. Impact stops at a failed card transaction or over-broad server authorisation; griefing and best practice are excluded. The observation is also published in ABDK p.26. No value can be stolen, frozen or borrowed unbacked. Do NOT re-report.

Other rejected angles: PriceFeedInverse/PriceFeedwARS staleness and inverse error (ABDK CVF-3/CVF-5), FlashLoanAdapter no return check (CVF-1, client says both callers repay exact amount), DebtRoller vs Auditor markets() tuple order (admin/governance), `adjustFactor=0` freeze (admin-only), `deploy/mocks/Assets.ts` missing live-network guard (config/test file). Remaining untested corner: inverse USD/ARS feed under extreme peso move, but that is ABDK CVF-3/CVF-5 so expected payout is low. Reopen only on a new implementation or scope change after 23 Nov 2026.

## LOVEH (AEREDIUM) and RAAC: surveyed 2026-11-21, no finding

Artifact: `E:/audit/targets-2026-11-21-verdicts.md`. Repos: `E:/audit/loveh/LOVEH` @ `6daa861`,
`E:/audit/raac/repo` @ `97587ed`.

- **LOVEH**: the only genuinely fresh (repo created 2026-11-04), unaudited, immutable lending
  codebase found (core 1,035 LOC, no owner/admin/pause/upgrade). Build green, all functional tests
  and 10k-run fuzz pass; the single failing test is a gas-budget assertion (`borrowableOf` 42k >= 30k
  cap), not a functional bug. Slither 16 results all LOW/INFO; the flagged `withdraw` reentrancy is
  closed by `nonReentrant` + set-aside/restore of fee accounting. Money paths read clean.
  Deep pass 2 added two harnesses at `test/`: `LovehConservation.t.sol` (512x300 = 153,600 calls,
  0 violations on `U+L==D+F` and token backing) and `LovehBorrowable.t.sol` (10,000 fuzz runs
  proving the docs' promise that `borrowable` is accepted and `+1` refused). Algebraic dismissals
  in `E:/audit/loveh/DEEP-HUNT.md`: the liquidation cap can never deliver more than
  `repaid*incentive`; `_writeOff`'s fee leg cannot underflow because `loans - deposits <= feeOwed`
  follows from the accounting identity. FINAL deep run: repo invariant suite 2 suites x 1,000,000
  calls = **2,000,000 calls, 0 violations**, taking the campaign to ~2.16M fuzzed calls with no
  finding; a stateful price source cannot desync anything because `_price()` is called once per
  function. The only failing test is a gas-budget assertion that PASSES in the repo's own committed
  `reports/lv2a/test.log` (compiler/EVM-version difference, not fund-safety). DO NOT re-fuzz;
  see `E:/audit/loveh/DEEP-HUNT.md` before touching this target again.
  **Pays only 10,000 AERX airdrop points with unspecified conversion, not a real payout.**
- **RAAC**: Aave V3 fork, ~6,345 LOC in 19 files. Guardian-funded $100k pool, but Critical-only and
  >20% of total funds, ~30 prior audits, an attached 1.2MB audit report whose findings are invalid,
  and many exclusions. RAAC's own math additions (`rayPow`, `rayMulDown`, 7-term `rayExp`) checked:
  `rayExp` under-approximation needs an impossible exponent at the admin-bounded max rate. No finding.
  Audit PDF is auth-gated and could not be read.
- **Do not re-survey**: Immunefi/Cantina/Sherlock had zero new contests; Proofline's
  "Tidal Bridge v2"/"Lumen DVT" are DEMO data (preview page, contradictory dates).

## Hastra (self-hosted + HackenProof-style, up to $100k): surveyed 22 Nov 2026, no finding

Artifact: `E:/audit/hastra/hastra-recon-pass1.md`. Repos: `E:/audit/hastra/eth-vault` @ `6bebe3b`, `E:/audit/hastra/sol-vault` @ `8c75c34`, `E:/audit/hastra/provenance` @ `c6396e3a` (shallow sparse: x/marker, x/feegrant, x/ibchooks, app). Audits read: OtterSec Aug 2026 (16 findings, all Low), Sherlock Mar/Apr 2026 (15 findings, 4 Medium), OtterSec Solana summary.

Do not re-derive these surfaces without new code:

- Known issues explicitly Ack'd and excluded by policy: NAV timing / yield-sandwich (`OS-HES-ADV-01`), frozen-redemption lock (`OS-HES-SUG-01`), reward-distribution MEV and EVM/Solana semantic drift (Sherlock themes). Yield-timing arbitrage is itself an out-of-scope impact in the central policy.
- EVM V2 role split and cap: `initializeV2` one-shot, EPOCH_ADMIN/REDEEM_OPERATOR separation, per-epoch claim cap, `firstCappedEpoch = 3`. Local harness proved pre-cap epochs can overclaim vs declared `totalRewards`, but it needs a malicious EPOCH_ADMIN root (privileged-role misuse, excluded). Post-cap claims are blocked.
- NavEngineV2: V2 dropped V1's TVL-difference guard and uses a 5% rate-delta guard + cooldown; a 5% NAV step moves StakingVault share price 5%, 20 steps reach ~1.98x under a 2e18 cap. Requires UPDATER EOA `0xD5a287...`; no public key leak found. `initializeV2` has no caller check but `_initialized = 2` on all three mainnet proxies.
- Stale-NAV idea is already public: gist `hadramaut/33cb0ffa...` (14 Nov 2026) contains a Foundry PoC for stale NAV dilution on both V1 and V2. Treat as duplicate.
- Role state: TimelockController `0x4Acd...` (24h delay) holds admin/upgrader/EPOCH_ADMIN; proposer is SafeProxy `0x8D358...` (4-of-7). Pauser/freezer EOA `0x8571De...` is not a Safe owner. Ops EOA `0xA8C3CF...` was revoked on YieldVault but still holds StakingVault REWARDS_ADMIN and calls `distributeRewards` hourly (301 of 400 recent txs); this is the documented FACD operator layout, not a leftover.
- Verification: `forge test --offline --summary` = 26/26 across 8 harness suites. Static linter warnings (`unsafe-typecast` in NAV engines) are guarded false positives. No finding eligible under the "loss of funds without privileged misuse" rule.

Provenance Cosmos (in Hastra scope): the 17-18 Nov 2026 fresh commits (`MaxSupply` enforcement, ibchooks v2 error ack, trigger module removal, feegrant fork bump) were reviewed statically. Go tests were offloaded to Simular Box (`cb-eb5b8f648241`, Go 1.27.3) because this host has no Go and Docker sbx's 30 GB overlay filled during linking. `go test ./x/marker/... -count=1` passed `x/marker`, `x/marker/keeper`, `x/marker/simulation`, `x/marker/types`; only `x/marker/client/cli` failed due to sandbox egress denial to `http://0.0.0.0:...` (environment, not code). No finding. Follow-up on `x/name`, `x/sanction`, `x/registry`, `x/metadata`: no functional commits since 15 Oct 2026 (only lint/dependency bumps); static review found authority gating and signer binding intact; Box test run passed every keeper/types/cli package, with only integration suites failing from the same `egress denied: 0.0.0.0` sandbox restriction. Do not re-audit these six modules without new functional commits.

## GMTrade / gmsol-labs/gmx-solana (Immunefi, $100k): surveyed 22 Nov 2026, no finding

Artifact: `E:/audit/gmtrade/RECON.md`. Repo `3e0a4115` (21 Nov 2026), Rust/Anchor 0.31.1. Cloud build on Docker sbx: `cargo check --workspace` PASSED after installing `libudev-dev` (41 s, only unused-dependency warnings); full SBF build not attempted because Solana CLI/Anchor were absent and disk was low.

Verified-negative surfaces (do not re-derive without new commits): `complete_gt_exchange_v2` validates owner by CPI, rent receiver against recorded exchange value, token targets as owner ATAs, and vault as GT-bank ATA; `close_gt_exchange_v2` validates owner/store/vault/receiver/PDA seeds; new `claim_rent` requires the rent receiver to sign and derives the collector PDA from that signer. Pass 4 closed the creative price-impact/virtual-inventory hunt: sub-unit exponent threshold is ~1e-6 USD (irrelevant); VI grouping validates decimals but not token mint identity (MARKET_KEEPER-gated, excluded); VI penalty is skipped when local pool impact is positive, which is the acknowledged cross-market/partial-mitigation risk and matches GMX V2, so not novel. No commits touched swap math since September. Oct 9 2026 Zenith audit reviewed separately; its VI-adjacent L-7 is acknowledged.

Pass 3 verified GLV shift (`only_order_keeper` gate, oracle-time check, vault-balance invariants before/after) and EVM proxy scaffold (24-line greeting-only `initialize`; program ID `Dodg22E8...` is undeployed on mainnet, `getAccountInfo` returns null). No finding.

Pass 2 also verified: keeper execution-fee clamp (`max_execution_lamports`, `saturating_sub`) and `ExecuteIncreaseOrSwapOrderV2` ordering; README known issues already exclude the common keeper/price-impact vectors. Full `anchor build` on Simular Box succeeded after installing Rust 1.100.0, Solana CLI 2.1.21, Anchor 0.31.1, `pkg-config`/`libssl-dev` and clearing stale Go caches: 9 `.so` + 9 matching IDLs. Only non-fatal unused-dependency warnings and an SBF stack-offset note on `Account::try_from` remain.

## Stake DAO (Mantis, new program 16 Nov 2026) - fork pass verified-negative

Artifact: `E:/audit/stakedao/STAKE-DAO-FORK-TRACE.md`. Tests: `E:/audit/stakedao/fork/StakeDaoForkTest.t.sol` and `E:/audit/stakedao/fork/StakeDaoForkEdgesTest.t.sol`.
Fork `eth-mainnet.public.blastapi.io` block 26,474,953, Foundry 1.9.0, `forge test -vv` = **10 passed, 0 failed** across 2 suites.

Do not re-run these six without new code or config: delegation unstake invariant
(`amount + delegatedOut <= balance`), expired-delegation capacity release,
`withdrawEarly` penalty formula (2500 bps max, 56-day delay, 7 days elapsed ->
2187 bps and routed to PenaltyForwarder), `claimable()` vs `claim()` equality
after checkpoint, fresh staker gets no retroactive epoch, and `deposit()`
accounting. Later pass also closed multi-epoch rounding (two holders at 1:2
within 0.1%, total claims <= deposits), stale BoostMarketplace
`committedBalance` after a seller unstake and withdraw (documented limitation,
fill reverts atomically so no payable loss), and `claimWithPermanentEpochSkip`
forfeiting earlier epochs plus its startEpoch validation. Source read via
Blockscout verified sources: vlSDT, FeeDistributor (USDC and SDT),
PenaltyForwarder, vlBoost, BoostMarketplace; compiler 0.8.28.

Later pass added `StakeDaoForkNewEdgesTest.t.sol`: claim while later epochs are still empty
does NOT forfeit their future rewards, and a 25-epoch checkpoint gap stays fully accounted
(only wei-level floor dust) after repeated `checkpointToken()`. Full suite is now **12 passed,
0 failed** across 3 suites. Scope guard rechecked 23 Nov 2026: `in_scope_total: 0`,
`out_scope_total: 9`, 0 parse errors, 0 conflicts. Do not re-run these twelve tests without new
code or config. Remaining unused surfaces (`scheduleUnstakeDelayUpdate`,
`applyUnstakeDelayUpdate`, `scheduleMaxPenaltyUpdate`, `applyMaxPenaltyUpdate`,
`setOperatorAuthorization`, `kill`, `recoverToken`) are owner/operator-gated and therefore not
unvetted payable paths.

Program-level blockers remain OUTSIDE the code: Mantis page says Mantis-only
submission, Critical/High only, >= $10k demonstrated loss; docs.stakedao.org/bug-bounty
(modified 20 Nov 2026) still lists Medium/Low and email submission. Scope is
named by product families, not addresses, so address-book addresses are NOT
authorized for PoC. Guard file `E:/audit/stakedao/programs/stakedao.md` has an
empty In Scope and 9 explicit exclusions; `--explain` denies every address tested.

## Zircuit Finance (self-hosted, up to $100k USDC Critical) - CLOSED 23 Nov 2026, no finding

Artifacts: `E:/audit/zircuit-finance/workflow/` (scope, requirements, spec, checks,
check-results, report-draft marked NOT SUBMITTED, trace, lessons). Source:
`E:/audit/zircuit-finance/src/tree/contracts`, no git metadata; source came from a Blockscout
Ethereum verification bundle and Base implementation bytecode was NOT matched against it.

Static pass closed six candidates before any PoC was built, so do not re-derive them without
new code: asymmetric `nonReentrant` on `VaultToken.processWithdrawals` has no reentrant callback
path (`this.send` is guarded and `fulfilled` is written before the external call); compose refund
failure only delays the refund because `composeFrom` receives the tokens and LayerZero retains the
message for retry; `cancelWithdrawal` native refund is self-griefing since only the initiator can
call it; `reportDelta` dust touches NAV, which the program explicitly excludes; the fee-on-transfer
assumption needs an asset not currently in scope; `tx.origin` as refund address sends only excess
native fee to the executor while tokens still go to the user. `forge build --offline` green, lint
warnings only.

Dynamic phase closed 23 Nov 2026 with no finding. Final verdict: `E:/audit/zircuit-finance/ZIRCUIT-FINAL-VERDICT.md`; verified source and four harnesses in `E:/audit/zircuit-finance/sourcify-base/`.

Source provenance was corrected before any claim. The original tree came from an Ethereum Blockscout verification bundle and does NOT byte-match the Base implementations: all five core contracts differed at the dispatcher, lengths differed, and CBOR metadata source hashes differed. Correct source was found on Sourcify chain 8453 with `exact_match` for AccountingReceiver `0xbfaebf5e...` (matchId 33931798), StrategyManager `0x2f17b8f1...` (33459198), UnderlyingOFT `0xb2e30c33...` (36045267), VaultComposer `0xfea5ce04...` (40428350), and Vault `0xfefa9a81...` (38036585). Recompiling that source produced executable bytecode identical to onchain after stripping the 43-byte CBOR tail. All dynamic work used the Sourcify source.

Dynamic results, do not re-derive without new code:

- Core Vault + UnderlyingOFT accounting: 500,000 invariant calls, 0 violations, ~8,500 successful calls per handler.
- VaultComposer withdrawal queue: 500,000 invariant calls, 0 violations; double-process and cancel-after-fulfill revert; rounding favors the vault.
- Compose handler on a Base fork at block 61,083,824 with the real endpoint `0x1a44076050125825900e736c501f859c50fE728c` read from composer ERC-7201 storage: deposit compose credits shares, non-endpoint caller reverts. Caveat: `vm.prank` was used, so endpoint-internal validation was not exercised.
- AccountingReceiver + StrategyManager: deploy/free/report paths each exercised ~1,000 times; GUID replay reverts.
- Negative NAV delta: 20 percent drop gives `mint = false`, `delta = 20e6`, OFT burned from the vault, `underlyingByStrategy` follows NAV, and recovery mints it back. NAV is explicitly out of scope, so this is not reportable.
- Combined after harness fixes: 4 suites, 10 tests passed, 0 failed, four 500,000-call invariant campaigns (about 2M calls total).

Harness trap worth reusing: `IFactory.getDeployedOrRevert` takes `(ContractType,string,string,uint32)` and `ContractType.STRATEGY_MANAGER == 5`. An earlier harness used a wrong three-argument signature, so most handlers reverted early and its accounting invariants were partly vacuous. Fixed and re-run with call-count evidence. Check call counts before trusting any invariant result.

Do not re-audit unless new implementation bytecode appears at those five addresses or the scope changes.

## Enzyme Onyx (Immunefi, scope pinned 2026-10): recon verified-negative, 3 passes

Artifacts: `C:/Users/TUF-GAMING/Documents/onyx-sync-redeem-dan-aliran-dana-2026-11-23.md`,
`onyx-proxy-live-dan-hook-ace-2026-11-23.md`, `onyx-hook-dan-stale-price-2026-11-23.md`.
Proxy list: `C:/Users/TUF-GAMING/AppData/Local/hermes/onyx-proxies.json`.

Do not re-derive without new code or a published live address:

- `SyncRedeemHandler` has NO published deployment. It appears twice in scope pinned to commit
  `d8a522d6`, one entry pointing at a private 404 repo, and appears in NO onyx-sdk deployment
  manifest across 7 networks. ChainSecurity QA exists for it. Third-party notes call its live
  address UNKNOWN. Treat as 'Latest audited', not a fork target. Other hunters already
  falsified cross-user redemption, reentrancy, and exit-fee paths on it.
- SDK deployment addresses (Shares `0x4fdb...`, SyncDepositHandler `0x3039...`, queues
  `0x78fc...`/`0xbdbb...`) are UNINITIALIZED implementations: name/symbol/owner/getFeeHandler/
  asset all return zero. Real state lives in beacon proxies from `SharesFactory`
  `ProxyDeployed(address)` logs (40 collected). Always fork the proxy, never the manifest address.
- Chainlink ACE validators at pinned commit `7b48d243` are thin wrappers with `onlyShares` +
  `runPolicy` and empty function bodies; extractors are `pure` with no external calls. Direct
  reentrancy via these files is not payable, and the only external call (`runPolicy` -> Chainlink
  PolicyEngine) is a third-party dependency. Also NOT attached to the funds checked: the
  Hashrock fund's `addDepositHandler` added a `SharesMintHandler` proxy with `getPreMintHook()==0`,
  and live SyncDepositHandler proxies `0x84f298...`/`0x3d7e18...` have `postDepositHook==0`.
- Stale-price lead CONFIRMED read-only but NOT payable: live prices are 3.36 and 2.28 days old
  while SyncDepositHandler `maxStaleness` is 86,400 s, and the direct deposit path validates the
  timestamp while `DepositQueue.executeDepositRequests` discards it. Execution is
  `onlyAdminOrOwner`, a trusted role the program excludes. Re-open only with a path where a
  non-privileged caller can trigger execution or manipulate the price update.

- Stale-price lead FINALLY CLOSED as non-payable: `updateShareValue` in `ValuationHandler.sol`
  is `onlyAdminOrOwner`; all observed calls on Hashrock (1) and XPrime (3) valuation handlers
  came from the same owner EOA `0x427Dc1b1...`, which is also the fund owner. A ChainSecurity QA
  note on `CreWorkflowConsumer` retry pushing stale values concerns a third-party Chainlink
  component and was not observed on these funds. Do not re-open without new code.
- Arbitrum: 58 fund proxies from SharesFactory, but all nine ACE validator factories emitted
  only `ImplementationSet` and ZERO `ProxyDeployed`, so no ACE validators are deployed there.
  Base remains UNVERIFIED: its Blockscout API returns 403/503, explorer endpoints serve HTML,
  and public RPCs cap eth_getLogs at 10-1000 blocks (publicnode wants an archive token).
  Artifact: `C:/Users/TUF-GAMING/Documents/onyx-chain-lain-dan-update-harga-2026-11-23.md`.
- Overall: seven passes produced no payable finding. Park Enzyme Onyx until new code, a real
  ACE hook installation, or a published `SyncRedeemHandler` address appears.

## Flex (Mantis): ALREADY WORKED, submission filed 22 Nov 2026

Artifacts: `E:/audit/flex/findings/` (FX01/FX02/FX03 drafts, PDF reports, Mantis payloads,
`submission-receipt.md`, `coverage-negatives.md`, `all-poc-fresh.log`). Repos pinned:
`flex-contracts` @ `ac0835f`, `flex-allocator` @ `1055ddc`.

Do NOT reopen Flex as a 'new shortlist target'. A High submission already exists:
`cmwr9uq58003207ldaoozaelx`, asset `cmwm61wsf001008l662ofvn8n`, status `duplicate`, closed 23 Nov 2026 against `cmwn2yr5s003808l5mjpdian0` (nonce aliasing reviewed; allocator vaults will not hold two strategies on one Lender). Do not re-argue.
FX01 `_maxLoss` unusability and FX03 APR oracle wrap are Medium/Low; FX02 multi-strategy
exit shortfall was escalated to High with a measured 299,877 USDC cross-depositor loss
(`ExitRouterCrossDepositorLossPoC.t.sol`, block 25,043,786, gas ~1.99e9).

Twelve more candidates are falsified in `coverage-negatives.md`, including FX01 funds-loss
escalation, `disableHealthCheck` persistence, `_harvestAndReport` underflow, leverage zapper
zero-buffer (published M-06), Infinifi/Locked yvUSD cooldown seams, SwapExecutor reentrancy
(no in-scope router path, whitelist empty at 10 deployed zappers), and DebtInFrontHelper.
Scope is repo-only with no on-chain address list; guard file `E:/audit/flex/scope-programs/flex.md`.

## CapyFi (Immunefi): initial recon, not yet hunted

Artifact: `C:/Users/TUF-GAMING/Documents/capyfi-recon-awal-2026-11-23.md`. Guard:
`E:/audit/capyfi/scope-programs/capyfi.md` (9 in-scope EVM addresses, 0 parse errors,
0 conflicts; the Coinspect oracle `0xfba2712d...` is correctly denied).

Program pays USDC, max $1M, PoC + KYC required, arbitration, no rep gate. Scope has 9
Ethereum addresses plus Capyfi App and two Primacy-of-Impact placeholders. All 9 verified;
7 are CErc20Delegator proxies whose six distinct CErc20Delegate implementations have
IDENTICAL source (sha256 prefix `309e4e40f07c6960`, solc 0.8.10), so there is no
version-diff surface. Code last pushed 2025-07-28, two audits July 2025 (Coinspect,
OpenZeppelin), so this is NOT fresh code. Already acknowledged/excluded: CAPY-02 stale
oracle check, hardcoded `blocksPerYear`, Whitelist admin powers, caUXD fixed-price drain
(fixed). Remaining lead is active Comptroller configuration vs `ProdConfig.sol` and whether
the whitelist is actually wired into cTokens (Coinspect found it unwired at audit time).
- Follow-up 23 Nov 2026 CLOSED these three: read state via **Unitroller** `0x0b9af1fd...`, NOT
  the Comptroller implementation (which returns zeros). Live CF: caUSDT/caUSDC 0.85 vs
  ProdConfig 0; caLAC 0.6 vs 0.5; 13 markets total, only 9 in scope. Whitelist active only on
  caRPC and caLAC (`0x302a893b...`), absent on the other five; `CToken._checkWhitelist` skips
  when unset. All `fixedPrice` are 0 so CAPY-01 is gone; caRPC custom feed `0x5da9a0bc...`
  is 3.36 days stale but acknowledged CAPY-02 and third-party/centralization, both excluded.
  Markets are non-empty, so first-minter inflation is not live. Correction: CapyFi DOES pay
  Medium $5,001-$10k and Low $1k-$5k. Artifact:
  `C:/Users/TUF-GAMING/Documents/capyfi-konfigurasi-whitelist-oracle-2026-11-23.md`.
  Park CapyFi unless code/config/scope changes.

## Robinhood Chain (Cantina): ACTIVE CANDIDATE, fresh code, recon started 23 Nov 2026

Artifact: `C:/Users/TUF-GAMING/Documents/shortlist-target-baru-2026-11-23.md`. Guard:
`E:/audit/robinhood/scope-programs/robinhood.md` (3 EVM rules on chain 4663, 0 parse errors,
0 conflicts; the L2 bridge addresses from Robinhood docs are correctly denied).

Program: started 2026-09-08, $30 deposit, KYC to join, 155 findings at review time.
Critical up to $1M (proposed maximum, Robinhood sign-off pending). Chain 4663, EVM/Arbitrum
Nitro, explorer `robinhoodchain.blockscout.com`. Scope: tokenized stock contracts
(StockFactory `0x4783C67b...`, AccessControlsRegistry `0xe10b6f6b...`) and JustInTimeFunding
`0xd4A91E50...`. JITFunding holds >$34.5M across >50 tokens with 404,666 transfers, so funds
are real. Source verified and saved at `C:/Users/TUF-GAMING/AppData/Local/hermes/JITFunding.sol`.
First-pass read of JITFunding: nonce/expiry checked before transfer, EIP-191 hash binds
address(this)+chainid+account+asset+amount+nonce+expiry, signer needs AUTHORIZER_ROLE,
emergency withdrawal goes only to immutable vault. No obvious bug there; focus next on the
stock contracts' mint/burn/seize/pause/multiplier authority and role state.
All other Nov-2026 "fresh" listings checked and rejected: Beanstalk (UI-only commits),
SYMMIO/Midas/Reserve/Euler/Uniswap/Polymarket (audit/CI/docs/proposal commits or stale repos).
See the separate SYMMIO entry below: its repo push was branch hardening, and the program itself
was vetted as PARKED on 26 Nov 2026.
Live contest window is empty for Solidity: Base Everest already worked, Revert v4lend judging
ended 3 Nov, BattleChain in judging.
- Follow-up 23 Nov: source mapped for StockFactory (UUPS, TOKEN_DEPLOYER_ROLE deploy,
  FACTORY_UPGRADER_ROLE upgrade), Stock (mint/burn/pause/multiplier/metadata all role-gated;
  `adminBurn` intentionally bypasses pause and blocklist), AccessControlsRegistry (IBeacon,
  pause/upgrade/block role-gated). Verified EIP-1967 slot of StockFactory proxy points to the
  published implementation; registry `implementation()` returning the Stock implementation is
  EXPECTED because registry is the beacon, not a misconfiguration. 100 stock tokens deployed;
  sample is live with supply and no pause. 17 active role grants verified with direct
  `hasRole` calls; deployer's admin and beacon-upgrader roles were revoked after setup.
  Remaining leads: non-privileged path to `adminBurn`, and overwriting a pending multiplier
  schedule to exploit `uiMultiplier()` switch. Both still need an unprivileged trigger.
  Artifact: `C:/Users/TUF-GAMING/Documents/robinhood-authority-proxy-role-2026-11-23.md`.
- Three leads CLOSED 23 Nov: no unprivileged path to `adminBurn` (ADMIN_BURNER is an EOA;
  only two MINTER holders are unverified minimal proxies); Foundry fork harness
  `E:/audit/robinhood/fork` with `forge test --fork-url https://robinhood.drpc.org -vv` =
  **4 passed, 0 failed**, proving schedule overwrite discards the earlier pending multiplier,
  past effectiveAt reverts, and non-role callers cannot update; Chainlink's Robinhood equity
  feeds ALREADY include `uiMultiplier()` per official docs, so the third-party clubytech claim
  that Morpho drops the multiplier contradicts Chainlink and is unverified. Artifact:
  `C:/Users/TUF-GAMING/Documents/robinhood-tiga-lead-2026-11-23.md`. Do not re-run these three
  without new role holders, new verified source, or Morpho oracle config evidence.
- Latest: Sourcify has NO match for either minter implementation (chain 4663); arbitrary-EOA
  `eth_call` to `mint` and `hasRole` on both proxies reverts. Morpho Blue `0x9D53d5E3...` has
  43 createMarket txs, five with Robinhood stock collateral, but all four unique collateral
  tokens have uiMultiplier == 1.0, so the Chainlink-vs-clubytech multiplier contradiction
  cannot be settled with live data; Morpho is third-party and out of scope. Role state
  unchanged: 20 grants, 3 revokes, 17 active, last event block 111,198,347. Artifact:
  `C:/Users/TUF-GAMING/Documents/robinhood-tindak-lanjut-2026-11-23.md`.
- Monitoring installed 23 Nov: AAPL `0xaF3D76f1...` has live uiMultiplier 1.00109 but is NOT
  in any of the 43 Morpho markets; all five stock-collateral markets use multiplier 1.0.
  Cron job `a1233f454e19` "Robinhood Morpho multiplier watch" runs every 6h with monitor
  script `rh_morpho_multiplier_monitor.py` (deterministic JSON baseline `[]`), so the agent
  only wakes when a non-unity multiplier stock token enters a Morpho market. Artifact:
  `C:/Users/TUF-GAMING/Documents/robinhood-monitor-morpho-multiplier-2026-11-23.md`.

## Klima Protocol v2 (self-hosted docs bounty, Base): SUBMITTED 2026-11-21

Artifact: `E:/audit/klima-protocol-v2/NOTES.md` (PASS 1–12), submission bundle `E:/audit/klima-protocol-v2/bundle/` (17+ files, MANIFEST.sha256), scope guard `E:/audit/klima-protocol-v2/scope-programs/klima-v2.md` (6 active rules, 0 parse errors, report addresses all authorized with disclosed deviation: program page has no address book, rules derived from official deployment manifests).

**SUBMITTED (one finding, H2):** `deallocateKvcm` (KvcmStakingFacet.sol:231-294) drops the raw class allocation instantly with no rate-limiter/zkMe/maturity gate, while the AAM RETIRE quote reads that raw allocation (QuoterRouterFacet.sol:407-415); an existing large allocation holder can drop → retire cheaply (measured 76.77% discount, 2500 t for 1819.85 kVCM vs 7834.17 kVCM formula price) → re-allocate exactly, fully reversible. Asserted PoC `test/fork/H2Atomic.t.sol` 3/3 PASS on pinned block 60,030,512; deployed bytecode pin verified. Prior-art check 2026-11-21: repo created 2026-10-19, single commit, no audit PDF/known-issues file, no public writeup for this mechanism. Negative control (negative-control fork, deallocate mock-reverted) FAILS as expected. Gate: fresh 1 t UCR retirement from payout wallet ≤30 min before email to security@klimaprotocol.com.

Verified negatives, do NOT re-derive without new code: H1 forward-swap discount factors all zero live (feature off); H3 coupons dormant; H6 supply oracle = V2 (not V1); R5 marketplace `fillListing` validates caller unitPrice (fork-tested, wrong price reverts 0xfbfe3e2a); dead-code `_settleExpiringMaturityRoll` → `cleanUpAllocationsForMaturity` unreachable (QA note, not payout); ghost-drop lead on matured/redeemed locks REFUTED empirically (30 matured locks, 24 REDEEMED, all deallocate attempts revert `KvcmLockAllocationNotFound` 0xe33fc5cb); all slither results filtered to FPs by direct source reads. Class vault deposit/withdraw, CarbonLedger migration, OperationsFacet lifecycle reviewed clean by a second-opinion pass.

Residual surfaces CLOSED 2026-11-23 (all clean, evidence E:/audit/klima-protocol-v2/bundle/evidence/fresh-facets-review.md + residual-checks.md): K2StakingFacet, KvcmLPStakingFacet and RiskyYieldFacet were deep-reviewed by three read-only subagents, 0 fund-loss findings (symmetric share/balance accounting, role gates, nonReentrant, live module parity, sequential yield guards). ProtocolSupplyOracleV2 has NO cache/heartbeat (pure live reads, UUPS impl bytecode 4378 B == repo artifact); flash-loan-funded retirement works with same-tx repayment (appendix/FlashLoanH2.t.sol PASS); PoC reproduces identically at fork blocks 60,031,000 and 60,035,000 (a far later block only fails the test's 70% drop threshold because new allocations raised the class total to 966k). QA-only note, NOT a second report: RMLPRewardsFacet.sol:221 zeroes ryPosition.shares without decrementing lpRYieldGlobal.totalShares (reachable via claimLPRewards by an active LP staker); yield under-distribution, no attacker profit, principal safe. Category 15 deque keeper-lapse liveness closed: live roll lag 0, not attacker-triggerable.

## OnRe (Immunefi, Solana): ACTIVE CANDIDATE, recon started 23 Nov 2026

Artifact: `C:/Users/TUF-GAMING/Documents/sweep-dan-onre-recon-2026-11-23.md`. Guard:
`E:/audit/onre/scope-programs/onre.md` (one Solana mainnet rule, 0 parse errors, 0 conflicts;
devnet ID correctly denied). Program ID `onreuGhHHgVzMWSkj2oQDLDtvvGvoepBPkqyaubFcwe`,
max $100k USDC, PoC all severities via solana-program-test/anchor-bankrun/LiteSVM, KYC at
payout, no rep gate. Six audits, latest OtterSec 29 Jul 2026; known issue `update_offer_fee`
10000bps-vs-1000bps already fixed and boss-gated, do not re-report.
Fresh surface: Sep 2026 commits changed 8 source files (70+/41-) around redemption requests,
offers and excluded-owner lists, AFTER the last audit. Repo `onre-finance/onre-sol` cloned to
`E:/audit/onre/onre-sol`. Source build was FIXED with cargo-build-sbf 4.6 + `--force-tools-install`; the source-built .so
passed 54/54 tests on both v1.54 and v1.58 builds. The earlier live-binary dump also passed 54/54
but is only a baseline. Source-build hashes never matched the live dump, so use the 1 Oct 2026
on-chain upgrade timestamp (after the 21 Sep source commit) as scope evidence, not hash equality.
Do not re-run the 54-test suite without a source-built .so.
LiteSVM fuzz harness `programs/onreapp/tests/redemption_fuzz.rs` added 23 Nov 2026: 4 tests
(12 duplicate-ID, 10 re-cancel, 8 wrong-fulfill-order, 40-ID lifecycle) all PASS against the
source-built v1.58 .so. Request-ID duplication, re-cancel and fulfill ordering are therefore
verified-negative; do not re-test them without new invariants.
OtterSec Jul 2026 (commit 8aceb86) had 16 findings, none Critical/High. Still ACKNOWLEDGED and
therefore duplicate-prone: ADV-01 stale exclusion cache, ADV-07 daily compounding NAV gap,
SUG-01 withdraw_configurable_vault missing boss auth, SUG-02 old/new interface drift,
SUG-03 per-partial fee rounding confiscation, SUG-05 external ONyc deflating circulating supply.
Immunefi also lists `update_offer_fee` 10000bps-vs-1000bps as an explicit known issue.
Artifact: `C:/Users/TUF-GAMING/Documents/onre-fuzz-dan-known-issues-2026-11-23.md`.
Second harness `programs/onreapp/tests/fee_excluded_fuzz.rs` (4/4 PASS, 23 Nov 2026):
fee rounding differs from a single full fulfill by at most one unit per partial call; vault
stays solvent; one-unit fulfill at max fee REVERTS because the SUG-00 zero-output guard landed,
so the extreme SUG-03 confiscation path is mitigated. Excluded-accounts Vec works, duplicates
are rejected, ATA count is exact, and the excluded-balance cache is verified stale until a
permissionless refresh (matches acknowledged ADV-01). Both surfaces are verified-negative for
NEW payable impact; do not repeat without a new invariant. Remaining untested angle: Prop AMM
sell fee with `minimum_sell_haircut_onyc`.
Artifact: `C:/Users/TUF-GAMING/Documents/onre-fee-dan-excluded-2026-11-23.md`.
Final OnRe pass 23 Nov 2026: prop_amm suite 48/48 PASS after adding minimum-haircut and
settle-buffer tests. Minimum haircut rejects dust, fee lands once in fee vault, failed dust does
not move sell count. All accrual callers reviewed: take_offer v2, permissionless v2, prop buy,
prop sell and redemption use canonical/main offer; settlement after a main-offer change accrues
from the new offer with the (gross_yield - apr) formula. ADV-05 patch is consistent. OnRe is now
CLOSED as a target until a new deploy or source change: every reachable issue is either an
Immunefi known issue, an OtterSec resolved item, or an acknowledged excluded impact.
Artifact: `C:/Users/TUF-GAMING/Documents/onre-prop-amm-dan-adv05-2026-11-23.md`.

## Merkl (Angle Labs, self-hosted `security@merkl.xyz`): 4 findings SUBMITTED 20 Nov 2026; addendum status with operator

Artifacts: `E:/C-relocated/Users/TUF-GAMING/.gemini/antigravity/scratch/merkl-bug-bounty/report.txt`/`.age`,
`MERKL_VALIDATION_GATE.md`, `addendum_body.txt` (original, 2 Low), `addendum_body_ops_only.txt` (revised, notes only),
`E:/audit/scope-programs/merkl.md` + `merkl-guard-results.md`. Repo audit HEAD `cdce25d`; rechecked 2026-11-28: 2 new upstream commits (`bb1de28`, `93ebd3d`, 26 Nov) adding/updating ONLY st0x Jumper reward JSON files, zero `.sol` changes, so no new attack surface and no new bug. Re-open only on a contract-code commit or a Merkl reply; no production testing.
Submitted: F-01 Medium (wrapper retains unburnt tokens on allowed-recipient claims, live Base/Mainnet),
F-02 Low (PublicWrapperBase non-exclusive if branches, live TokenTGEWrapper), F-03 conditional Low
(Aave `ATOKEN_REVISION <= 4` rounding, third-party trigger), F-DEEP-01 Medium (predeposit wrapper tokens
burnt on transfer into DC while `creatorBalance` credits a phantom balance).
Gate result: all four pass the 7-question gate; Gate 0 negative controls 3/3 pass (fix patched in, PoC fails,
source restored byte-clean). Addendum's two severity-labelled items were KILLED at Q3/Q4 (no live instances;
holder-only privileged action) and recast as ops notes in `addendum_body_ops_only.txt`.
Do not re-audit these closed surfaces with evidence:
- XEF `0x4399aad9...`: partner (Xeffy) wrapper, unverified, out of scope (third-party). `totalLocked()` equals
  the XEF balance held by the wrapper to the wei (1,011,804.4265), `totalReleased()==0` = mid-cliff, so the
  "locked > mXEF supply" anomaly is fully backed, NOT a bug.
- ERC-4626 zero-share rounding in the vault wrapper: zero-share threshold = share price in asset-wei,
  manipulation cost scales linearly with total shares = economically impossible.
- AaveDebt Ink wrapper: debt-clip/consume pattern by design (repo's own `test_Success_NoDebtPullsNothingAndBurnsWrapper`,
  `test_Success_ClaimHigherThanDebtOnlyPullsTheDebt`); F-03 needs a third-party Aave revision, which the
  official scope excludes as a third-party-protocol issue.
- 18 pre-refactor 5458-byte instances: only semantic delta vs HEAD is the `amountToTransfer` refactor;
  no extra bug, but remediation must cover them.
- Code4rena 2025-11-merkl (`b7bd0e6`, 604 LOC core) M-01..M-03/L-01..L-05 and C4 2023-06 Angle
  H-01..H-03/M-01..M-07/L-01..L-07: read the DO-NOT-REPORT list in `MERKL_VALIDATION_GATE.md` before
  re-opening anything. `tokenWrappers` was OUT of C4 scope; current immutables postdate the audited commit.
Official scope is CLASS-based (named contracts + repo path), not an address list: in scope = audited deployed
DC/Distributor, deployed tokenWrappers (deprecated excluded), app/studio/API, reward computation; out =
third-party protocols/vendors, privileged access, DoS, known/prior-audit, non-production code, best-practice
without impact. Re-open only on a new repo commit or a Merkl reply; no production testing.

## BrainChain (self-hosted, security@usebrainchain.com / GitHub advisory): SUBMITTED 23 Nov 2026, 2 LOW

Operator confirmed the email was sent to security@usebrainchain.com with the v3 report and SUBMISSION_BRAINCHAIN.zip attached. Exact send time and date: [TOFILL], no receipt captured. The program states a 22 Nov 2026 23:59 UTC deadline; do not claim timeliness until the operator pastes the delivery receipt or GitHub advisory ID. Unblocking condition: receipt or advisory ID. Do not re-open the hunt before a reply, a new commit, or a fresh deployment.

Artifacts: `E:/audit/bc-analysis/brainchain-result/` (laporan v3 PDF, patches, PoC + fixed-behaviour tests, email draft, SUBMISSION_BRAINCHAIN.zip), `E:/audit/bc-analysis/x402_api_audit/` + `api_sweep/` (raw HTTP evidence), `E:/audit/bc-api-tests/` (testnet/mainnet x402 probes), `E:/audit/bc-tools-audit/TOOLS_AUDIT.md` (MCP + worker source trace). Repo `usebrainchain/brainchain` @ `aca6c5f`, TaskBoard = tag v3.5.0 and 17 other deployed contracts = HEAD, byte-verified 18/18. Scope guard: `E:/audit/brainchain/scope-programs/brainchain.md`, active, 0 parse errors, 0 conflicts, ZERO chain rules by design because the official scope is repo-path + service URLs, not an address book. `--explain` denies every deployed address tested; the source/address-book conflict is disclosed in the file, so no on-chain target was treated as guard-authorized.

CONFIRMED, two LOW logic findings, both reproduced on deployed sources with passing Foundry tests (`ScratchAuditFindings.t.sol`, sha256 b1bf1eec…, 3/3 PASS):
- `ProposalBonds.expire()` returns the bond although an in-window keep exists, once a later out-of-window decision about the same call supersedes it: settle(K1) reverts StaleDecision, settle(K2) reverts BadDecision, expire() sees only K2 and refunds. Bond belongs to the proposer, no third-party funds. Live `count()==2`, both closed, not exercised.
- `WorkerStaking.release()` is not scoped to the slasher that placed the hold: a second listed slasher frees another board's hold, worker withdraws mid-task, slash burns 0. Live has one slasher only, so it needs an admin action first.

Both are hardening/credit tier by the program's own table (no third-party funds lost, no working exploit taking or locking money). Additive patches + fixed-behaviour tests: 9/9 pass, repo suite 396/396 still green on the patched tree, total 407/408 where the single failing test is our own pre-fix repro (reverts NotHeld as expected). Patches apply cleanly with `git apply --check`.

Dedup Q5 DONE: round 1's 10 paid bugs are tool/docs bugs (brainchain-mcp market-open flag, bond tool, verify formatting, CLI process handling, Node version floor etc.), listed on https://docs.usebrainchain.com/bug-hunt; none concerns ProposalBonds or WorkerStaking contract logic. The bug-hunt brief explicitly routes contract, brain API and x402 desk reports to the private channel, so these are not duplicates.

Verified-negative, do not re-derive without new code: 14 in-scope contracts read in full, slither clean, repo suite 396/396, ~480k reviewer invariant calls, Medusa 6.92M calls / 33/33 properties, both-chain event reconciliation (13.6k logs) with zero anomalies, live config matches docs. The x402/brain API read-only sweep rejected invalid bodies, fake payment payloads and mismatched challenges. Tools audit: a 12-lead trace of brainchain-mcp 0.23.1 and brainchain-worker 0.21.1 found no attacker-controlled path from brief, result or tool args to pay/sign/key/shell; payee, asset and network are pinned by `ours()` and the x402 policy, amount is capped by `maxPrice`/`limits.take`, key files are mode 600 with no echo, the worker strips key vars and scans output before upload. Prompt injection cannot redirect funds or keys. Evidence `E:/audit/bc-tools-audit/TOOLS_AUDIT.md` and `REA_REPORT.md`.

## Partial recon negatives

Pass-1 leads in `references/partial-recon-negatives.md`: USDT0, Cap, Hyperlane Mailbox, BlazePhoenix
contracts and web/MCP/SDK. Do not re-run without new code or a resolved scope question.

## Kamino #433 (Sherlock, Solana, $1M): S1/S2/S5 filed, S4b proven, pass 4 open

Rules: PoC on LiteSVM/validator with signatures, faithful mainnet accounts, listed instances only, KYC, loss-of-funds only. Live since 16 Oct 2026.

Do not redo: scope TWAP tracker aliasing (S1), raw DEX price consumer (S2), deployed collateral release (S5), platform 6 patterns, obligation/borrow orders, autodeleverage victim hunt via debt reserve flags, elevation groups, flash fee, kvault/farms CPI, kfarms+kvault fuzz.

Pass 4 (2026-11-23) corrected the prior "no autodeleverage victim" line and found the real class: the deployed build parses `borrow_count=0` for 74,313 obligations, refresh zeroes their debt, and `liquidate` reverts `ObligationBorrowsZero`, 8,245 positions / $936,768 debt, 1,887 past threshold. PoC `poc-onchain/s4b_liquidate_poc`, finding `findings/S4b-ghost-obligations-unliquidatable.md`, supported by two victims (`s4d_second_victim_poc`) and a control that reaches the math and fails only `ObligationHealthy` (`s4c_liquidate_control_poc`). Same root cause as S5, so an addendum unless Sherlock splits it. Second finding: `deposit_and_withdraw` snapshots `initial_ltv` before refresh, so a stale snapshot passes `WorseLtvBlocked` (pristine 0.7061/0.6640 reverts 6093, stale 0.8035 succeeds). Bounded Low because the gate still holds. `findings/S4h-deposit-withdraw-stale-ltv.md`, bundle `findings/submission/bundle-addendum/`.

Fixed-term rollover arithmetic is CLEAN, do not re-walk without new code: `saturating_sub` window check, open->open rejected so the `(None, None)` panic is unreachable, and the cross-reserve post-check requires `borrowed - repaid` under 1 unit with exact reserve deltas (`lending_checks.rs:757-900`, `state/obligation.rs:1236-1316`).

Lanes closed in pass 4: reserve-config validator (thorough), instruction-set delta (IDL 66 vs source 67, only `execute_obligation_order` source-only), kvault as a scope-price lever (AUM in asset units, so S1/S2 do not move share price). Parked: scope consumers beyond kvault, S2 escalation (its demo market is not among the 52 listed). KLiquidity/yvault recon negative: the public audits hold the current PDFs, the deployed ELF carries the fixes, live withdrawal caps are far from exhausted, and argument sweeps plus multi-withdraw splices produced no bypass. Evidence: `E:/audit/kamino/findings/yvault-recon-2026-11-24.md`, `yvault-semantic-probe-2026-11-24.md`.

## Four previously untouched targets, pass 1 only (23 Nov 2026)

- **Noir Wallet (HackenProof)**: rep 50 gate passes (operator 80), USD 100-5k, 90 days; static plus dynamic E2E closed 28 Nov with no payable (signing summary matches, double send yields one approval plus one 4001, stale tx rejected, EIP-6963 spoof inert). `E:/audit/noir-wallet/APPROVAL-RACE-2026-11-28.md`.
- **Fluid / Instadapp (Immunefi)**: 28 Nov P0/P1, three tracks negative (Lending, Liquidity, Vault T4), no payable. Max 500k, no KYC, TVL 823M; live modules older than HEAD. Evidence `E:/audit/fluid/VERDICT-2026-11-28.md`.
- **Fluid Sui (Immunefi)**: 29 Nov P1-P4, 7 packages/100 modules; no unprivileged loss or freeze path. Six of seven UpgradeCaps owned by one Secp256K1 key (`0xab17...`), timelock cap on multisig (`0xe702...`); critical centralization but privileged and out of scope. Evidence `E:/audit/fluid-sui/P1-PACKAGES.md` through `P4-HUNT.md`, manifest 9/9.
- **PancakeSwap Infinity (Cantina)**: 29 Nov P0/P1/P2, no payable. Live core is commit `397723e1` (BSC, Sourcify match), not HEAD `3c5ef1be`; fee batching `420de0fa` is HEAD-only. Public gist 21 Mar 2026 covers `Vault.clear()` cross-pool DoS; HEAD `61cd131` "known issues" covers `reservesOfApp` and BinPool zero-share. No unprivileged critical/high found; no PoC, no fee. Evidence `E:/audit/pancake-infinity/P0-GATE-SHEET.md` through `P2-REVIEW.md`, manifest 14/14.
- **Pancake Infinity periphery/router (Cantina)**: 29 Nov P1 scope pass. Live `CLPositionManager` is commit `8eef9be5` and `UniversalRouter` is `0f3bdd8b` (both 2025-02-05), Sourcify verified. Hexens periphery critical slippage is fixed; Zellic low; Cyfrin router medium. No new unprivileged critical/high candidate. Periphery and router `forge build` exit 0; tests not run. `E:/audit/pancake-infinity/P1-PERIPHERY-ROUTER.md`, manifest 11/11.
- **Concrete AssetCx (Cantina)**: 29 Nov P0 conditional GO, P1 verified negative. Live implementations 1.5.0 (`ConcreteAssetCxVault` ID `710500`, `AssetCxMultisigStrategy` `200710500`), Sourcify exact; repo snapshot 1.4.1 with ID 1.7.0 is not live. Reconstructed live 1.5.0 `forge build` exit 0; repo tests 334 passed, 1 fork fixture failed on pruned RPC. Closed permissioned model; no unprivileged critical/high, no PoC, no fee. `E:/audit/concrete-asset-cx/P1-LIVE-150.md`, manifest 12/12.
- **Reserve Protocol (Cantina)**: 29 Nov P0 conditional GO, P1 verified negative. Focus `reserve-index-dtf r5.0.0` (`241f0d24`) and `trusted-fillers main` (`5ca2633c`); both `forge build` exit 0. Source scope has no per-file deployed address in cached asset group, so deployment liveness is conditional. R5.0.0 post-audit surface: full weight range, max auction sizes, `bidsEnabled`, trusted-filler restriction. Known Pashov M-01/L-01 resolved and TOB-FOLIOTF-3 prior art; no unprivileged critical/high, no PoC, no fee. `E:/audit/reserve/P1-REVIEW.md`, manifest 12/12.
- **Paradex (Sherlock #344)**: PARK on two named unblockers: Cairo toolchain absent (`scarb`, `starknet` missing in Windows and WSL) and no public Cairo repo under `tradeparadex`; six Starknet addresses transcribed, chain-scope-guard does not support Starknet. Audit depth is high (five firms) plus Immunefi overlap exclusions. Do not spend more time until snforge and verified class source exist. `E:/audit/paradex/PASS1-RECON.md`.
- **Spark (Immunefi)**: `E:/audit/spark/PASS1-RECON.md`, guard `E:/audit/scope-programs/spark.md` (12 rendered of 386 assets, chosen component SPARK_VAULT_V2_SPUSDT `0xe2e7a17d...`, guard authorized true). Deployed `SparkVault` implementation `0x1b992302...` source is normalized-identical to repo HEAD. Static read of `drip`, deposit/mint/redeem/withdraw, `_mint`, `_burn`, `take` and `setVsr` found no unprivileged path to value. `forge test` did not compile because nested submodules ship two conflicting `forge-std` copies. No fuzz run at pass 1. Pay in DAI via Maker executive spell, no KYC.
  Pass 2: build unblocked in `E:/audit/spark/vaults-clean` (six nested `forge-std` copies removed, explicit remappings); full suite 98 pass / 2 fail, both missing fixtures.
  Shipped invariant 30 runs x depth 100 = 3,000 calls, 0 violations, all ten handlers non-vacuous.
  Added harnesses: `test/DeepEdges.t.sol` (5,000-run tiny-deposit rounding plus an extreme
  warp/rate probe; `drip()` only fails after ~50 years at admin-set 100% APY, non-payable),
  `test/FiniteCap.t.sol` (10,000 runs on maxDeposit/maxMint boundaries, clean; accrual pushing
  totalAssets above a deposit cap is by design), `test/CoverageClosure.t.sol` (8 tests covering
  EIP-712 permit, ERC-1271, transfer/transferFrom, referral overloads, dynamic roles and upgrade,
  all pass). Two read-only subagents found no unprivileged funds-loss path. Verdict: verified
  negative on all cheap surfaces, no payable finding. Ledger: `E:/audit/spark/PASS2-BUILD-AND-FUZZ.md`.
  Remaining: a deeper cloud invariant campaign and reading the four audit PDFs in `audits/` for
  the DO-NOT-REPORT list.
- **Polymesh (self-hosted)**: `E:/audit/polymesh/PASS1-RECON.md`. Previously only a clarification draft, now recon done. Live release v8.2.0 on 13 Nov 2026, recent fresh commits in `pallets/confidential-assets` and DART v1.0.0. Up to USD 40k, case-by-case and discretionary, no minimum, email submission, strict personal-validation rule for AI-assisted work. WSL Rust 1.100 exists but `wasm32-unknown-unknown` and Substrate tooling are absent. No clone or build. Do not install the heavy stack before the operator confirms the AI rule.

## ListaDAO (BNB Chain Bug Bounty): CLOSED 26 Nov 2026, no payable finding

Full detail: `references/listadao.md`. Scope guard `E:/audit/listadao/scope-programs/listadao.md`
(92 rules, `--explain` checked), repos with full history in `E:/audit/listadao/repos/`, master
evidence `C:/Users/TUF-GAMING/Documents/listadao-final-2026-11-26.md`. Ten options worked to
completion; no candidate passed the three gates. 19/20 previously unverified implementations
attributed byte-identically; the holdout is StableSwapPool `0xEC090E37…` (43 bytes over 19
regions, provenance drift only, funds not locked). Re-open only on a new audit, scope change,
implementation upgrade, or the unverified pool's source.


## Paxos Labs (Immunefi): WORKED 25 Nov 2026, F-01 closed at byte-match

Full detail: `references/paxos-labs.md`. F-01 failed the byte-match gate: deployed implementation
 differs from the repo at the claimed site. No submission. Re-open only on a new implementation.

## Other parked targets (brief)

- **Stargate** (Immunefi USD 3.5M): lzMultiCall bypass reverts at ABI decode; intent code owner-gated;
  pools audited. No candidate. `E:/audit/stargate/`.
- **Origin** (Immunefi USD 1M): adapters validate inbound; wOETH Master/Remote accounting no double
  count or drain. No candidate. `E:/audit/origin/`.
- **1inch Solana** (Immunefi USD 500k): no drain; donation stuck-escrow disproven. `E:/audit/1inch/`.

- **Metric** (Immunefi $500k): oracle pusher audited by Zellic twice; solvency and binTotals negative
  over ~2.84M calls. `E:/audit/metric/`. SwapMath fix pending, out.
- Base Everest (Cantina $250k): Solidity exhausted (9 audits, Slither clean); pause 8/8, Rust nonce
  3M iterations clean. Rust/devnet blocked; use Docker/Box. `E:/audit/base-everest/`.
- **Arcadia**: verified-negative across CowSwapper, Metadex03, slippage, fork-state, debt, Merkl,
  UniswapV4/Slipstream/Staked/AlienBase, deep core 8192 calls, Robinhood 34/34, multi-bidder auction
  (5.543 WETH conserved); NotClaiming = recipient trust. `E:/audit/arcadia/`.
- **rNEAR / Rhea**: verified-negative pre-hack; post-hack burrowland KYC-gated. `E:/audit/rhea/RNEAR-TRACE.md`.

- **Alchemix V3 (Immunefi, max USD 150k)**: PARKED 28 Nov 2026, High conditional. Re7ETHMidas double-count window
  is real, and VaultV2 `maxRate` is bypassable by banked time: `accrueInterestView` uses elapsed since
  `lastUpdate`, so a quiet vault banks cap while the keeper clear does not reset it. Banked PoC PASS:
  Bob +0,698630136 ETH, remaining depositor -1,026595516 ETH on 30 ETH (3,42%). Live MYT
  `0x91b8657aea26Caa8A0E9D6DD4E24727Ccf32F822` has maxRate 100% APR, 999,89 WETH, idle ~24h, but Re7 is
  not among its 3 adapters (pre-deployment); strategy cap 20 ETH (~USD 60k). Evidence
  `E:/audit/alchemix/P1-NOTES-2026-11-28.md`, `E:/audit/alchemix-poc/`. Do not submit without a live Re7
  allocation and a keeper-race PoC; the team test already calls the window known.

## New target selected (28 Nov 2026)

- **Flux Finance (Immunefi, max USD 550k)**: P0 gate GO conditional, P1 28 Nov 2026
  early negative for High. Compound V2 fork with permissioned assets (OUSG); Comptroller
  function set is identical to Compound, custom logic is only KYC/sanctions in
  `CTokenModified`/`CTokenCash`. OUSG's `_beforeTokenTransfer` enforces KYC, so a non-KYC
  cOUSG holder cannot redeem; non-KYC cOUSG transfer is a compliance bypass, not loss of
  funds. Storage layout matches. Normalized `forge fmt` diff shows cToken accounting is
  identical to Compound; Comptroller changes are only 0.98e18 collateral-factor cap, ONDO
  reward address, and constructor admin. No High path. Park Flux. Evidence `E:/audit/flux/P0-GATE-SHEET.md`,
  `E:/audit/flux/P1-RECON.md`, diffs in `E:/audit/flux/diffs/`.
  - P2 accounting diff (28 Nov 2026) re-verified the same negative with tool evidence instead of reading:
    `forge inspect CErc20DelegatorKYC storageLayout` versus `CCashDelegate` shows 22 fields with identical
    slot and offset (only AST type ids differ), `ComptrollerStorage.sol` differs only by import path, and
    `ExponentialNoError` (newly inherited) has constants and structs but no state variable. CF cap 0.98,
    ONDO reward address and constructor admin remain the only Comptroller changes, all admin or config bound.
    PARK confirmed, do not reopen without new Flux-specific code. Artifact `E:/audit/flux/P2-ACCOUNTING-DIFF.md`.

## Relay Protocol (self-hosted Pylon form, up to USD 100k): EXHAUSTED, no payable path

Gate: no rep gate, KYC plus background check before payment, crypto payout. Scope is "protocol and
services" with no asset list, so deployed addresses stay deny-by-default until the team confirms.

Full map, harness recipes and duplicate check: skill `relay-protocol-audit`. This entry is the verdict summary.

Closed 28 and 29 Nov 2026 across lanes 1 to 7 plus Aurora:

- Lighter fee drain: not executable. Lighter enforces the fee quote (error 21134 "invalid transfer fee:
  use the fee from the transfer fee endpoint"), `transferFeeInfo` returns 0 for depository account
  731033, and production payloads use `usdc_fee = 0` in both samples (46 of 46 in the 28 Nov window,
  70 of 70 across four ranges in the 29 Nov pass). The residual (builder reports
  `withdrawFee = 0` while carrying a caller fee) is latent only.
- Payload builders H1 to H7: closed. Only Lighter returned an empty `withdrawFee` with a third-party fee;
  Atlas is not deployed in production and is safe by construction (one currency encoding per asset,
  admin-set decimals, int128 check); Solana cross-depository replay is blocked because the domain separator
  includes the program id (lane4 R14).
- Lane2 residuals: all three closed. `credit()` clamps `restored` to `leg.outstanding` and
  `budgetRestored` to `leg.budgeted`, so there is no free budget; `surplusAccount` is role-gated by the
  plan hash plus the account's own authorizer; the fee-per-address flag is fee evasion only, not fund loss.
- Lane3 peripherals: nested proxy hijack is KNOWN (VIG-084, PR #81); the router sweep items are
  documented design limits worth about $0.
- Lane4 Solana: 0 confirmed; residuals are the forwarder PDA (documented intended), the Circle gateway
  trust boundary, and settle dust.
- Lane5 Hub/ERC20View: `transferFrom` skips allowance only for the registered ERC20View; invariant
  campaign with two mutation controls clean.
- Lane6 encoders: Bitcoin BIP143, TON cell hash, Hedera bodyBytes, XRP signing bytes and Tron EIP-712
  match reference implementations byte for byte, and every field sits inside the signed digest.
- Lane7 real Circle: the deployed GatewayMinter rejects a mutated amount (6014) and a reused
  `transfer_spec_hash` (6025), so cross-kind replay is Circle-enforced, not Relay.
- Aurora: the March 2026 Critical (permissionless sweep with unverified UTXO value) is fixed in the
  deployed deposit code; remaining items are known or griefing. The permissionless `withdrawToNear`
  matches the known 3.4 Medium DoS on staging-like sources.

Evidence: `E:/audit/relay/DEPTH-MAP-2026-11-28.md`, `LIGHTER-REVERIFY-2026-11-28.md`, `DUPLICATE-CHECK-2026-11-29.md`, `OPEN-LEADS-RESOLVED.md`, and per-lane
`FINDINGS.md`. Do not re-open without one of: a change in Lighter's fee quote for 731033 or a second
Lighter depository, a new payload builder or `hashesToSign` change, PR #80/#81 shipping, a new Aurora
deployment, or a production route that strands output tokens on the router.

## Fractal Bitcoin (self-hosted, security@fractalbitcoin.io, rewards in FB): VERIFIED NEGATIVE, no payable finding

Gate: self-hosted email, run by Affine Limited, rewards in FB (Critical 20k-100k down to Low 200-1k),
no rep gate. FB is thin at $0.226 and about $25M market cap, so even a High is small in USD.

Scope covers protocol, network, mining, and credible warnings on third-party apps. Six passes on the
staking and indexer surface, all negative:

- FIP-101's on-chain format is the plain-text tag `FIP-101:<op>` in the first input witness, not a binary
  envelope. The claim payer is the address that receives the indexer coinbase, so per-txid claim rows are
  correct by construction.
- 6 of 6 claim_reward transactions in blocks 2,333,347 to 2,333,647 pay a single recipient with change
  back to the sender. No multi-payee row exists to lose.
- Five regression tests added and passing in stake-indexer f7f7c30 (rollback order, backfill
  idempotency, address canonicalisation, allocation upsert, claim payout). Patch
  `E:/audit/fractal-bounty/pass3-4-tests.diff`.
- The only non-idempotent effect is a Redis display counter (`handler_reward.go:283`), not financial.

Full report: `C:/Users/TUF-GAMING/Documents/fractal-bitcoin-bounty-vetting.md`. Re-open only for a new
staking or indexer release, a change in claim batching, or a new FIP touching reward accounting.

## Shortlisted, recon only, not worked

These came from a live-platform survey and were vetted only to the gate, scope and
payout level. Do not treat them as worked surfaces or as parked negatives.

- **Rain (Cantina)**: `E:/audit/rain/p0-gate-sheet.md`, `engagement-status.md`,
  `p1-scope-brief.md`. Live since 16 Oct 2026, USD 100k pot, USD 5 fee, KYC required,
  32 findings at selection. Scope is WEBSITES AND APIs ONLY (`rain.xyz`,
  `raincards.xyz`, `raincards.com` plus subdomains), no smart-contract assets. Only
  Critical (unauthorized movement/theft of user or partner funds) and High pay; the
  operator's loss-of-funds criterion matches the Critical lane only. P0 conditional go.
  P1 is blocked on the operator joining and completing Cantina KYC; downstream phases
  are `[TOFILL]` placeholders. Do not test production beyond non-destructive actions on
  accounts the operator already controls, and do not open partner accounts.

- **Superform v2 (Cantina)**: RECOMMENDED fresh SC target from the 26 Nov 2026 scan.
  `E:/audit/sc-target-scan-2026-11-26/{P0-GATE-SHEET.md,RECOMMENDATION.md,API-EVIDENCE.md}`,
  now with P2 at `E:/audit/superform/P2-RECON.md` and `scope-addresses.json`.
  Live since 1 May 2026, 199 findings over 209 days, USD 100k pot plus $UP, USD 20
  deposit, KYC to join, no rep gate. Solidity SC only, payable asset `v2-periphery /src`.
  Scope says "latest main": main HEAD is `30027208` (5 May 2026), while the repo's default
  `dev` branch is 25 Nov 2026. Do not repeat the P0 error of treating dev as main; confirm
  branch in P1. README says `src/vendor/` NOT IN SCOPE while the page says all `/src`.
  P2 byte-matched 9 core deployments on Ethereum/Base/HyperEVM/Flare to the repo's
  generated bytecode after masking immutables and metadata; each source file is identical
  to its deployed source commit and to main.

  A later Base recheck covered 12 deployments: 11 match `main` (5 exact, 6 after masking);
  the docs-canonical SuperVaultBatchOperator `0x73d3f46d` is a `dev` V2 build (3,595
  bytes), not `main` (3,576 bytes at `0x3047601e`), so treat that operator as UNVERIFIED
  for `main`-scoped work. Post-audit surface is mainly
  `SuperVaultExecutor` (ERC4337 session keys), `SuperVaultBatchOperator`, Pendle PT V2,
  Morpho oracles, and SuperformGasOracle. Critical pays USD 20k-100k for explicit
  loss-of-funds classes. Confirm whether v2-core is separately payable before core-only work.
  P3 26 Nov 2026: Executor 16/16 negative; Strategy 19/19 unit, 9/9 invariants, fork PoC
  F-ST-01 Medium conditional (0-decimal asset permanently locks escrow assets; no live
  0-decimal vault). P1 27 Nov: F-VA-01 late-depositor fee overcharge confirmed on live Base fork
(100k deposit, 411.48 USDC loss, 10% fee, main commit 3002720); GO submit as High, distinct from
Octane rounding and GetRecon PPS frontrun. Zero live 0-decimal vaults, so F-ST-01 stays conditional.
Artifacts under `E:/audit/superform/findings/`.



## Intuition and Royco (Immunefi) - WORKED, NO-GO both

Artifacts: `E:/audit/intuition/VETTING.md`, `E:/audit/intuition/BYTECODE-CHECK.md`;
`E:/audit/royco/VETTING.md`, `E:/audit/royco/PARENT-VERIFY.md`;
`E:/audit/royco-vault/VETTING.md`; `E:/audit/concrete-earn/VETTING.md`,
`E:/audit/concrete-earn/PARENT-NOTES.md`; final
`E:/audit/ROYCO-VAULT-FINAL-2026-11-26.md`.

Do not re-vet these without an upgrade, a new deployment, or a scope change.

- **Intuition**: live implementation `0x07BF05d7...` on chain 1155 has keccak
  `0xfb36c540...`, equal to the saved bytecode and to the audited v1.1.0 build. No
  post-audit logic; the only new curve is not registered on-chain. Terms verified: max
  100k, KYC, PoC required, USD 50 fee, no rep gate. PARK.
- **Royco factory/core**: byte-identical to `royco-dawn` v1.2.1 (`0x3888ab79...` on
  ETH, ARB and AVAX). Legacy code, six audits and a 262-finding Cantina contest. NO-GO.
- **Royco vault surface**: `srRoyUSDC 0xcD9f...` is a proxy to `ConcreteAsyncVaultImpl
  0x1b5c...` (24,316 bytes, `version()=4`, `ID()` reverts, `totalAssets 92,588 USDC`).
  It is absent from `royco-dawn` and from the Concrete Cantina scope (29 assets, no
  `0xcD9f`/`0x1b5c`). `Royco Vault Makina Strategy 0xc5Fe...` is a separate repo
  `roycoprotocol/royco-vault-makina-strategy`, runtime keccak `0x545d8d...` matching
  HEAD, Nethermind NM-0856 0 Critical/High/Medium, and `strategyType()=2` CROSSCHAIN
  while the program says asynchronous-only. NO-GO both; do not pay the USD 100 fee.
- **Concrete Earn 1.7.0 source**: no Critical/High. One Medium C1:
  `StateSetterMASLib.reconcileHaltedStrategy` repoints the multi-asset strategy to a
  strategy without `IMultiAssetDepositStrategy`, so non-base deposits revert and
  `previewDeposit`/`totalAssets` desync. It is `STRATEGY_MANAGER`-gated and recoverable;
  PoC 2/2 at
  `E:/audit/concrete-earn/audit-periphery/poc/test/ReconcilePointerPoC.t.sol`. No live
  deployment reports `ID() >= 1.7.0` and Cantina pays only Critical/High. Do not submit;
  unblock is a live 1.7.0 deployment plus a published 1.7.0 audit.

## Monolith Stablecoin Factory (Mantis) - worked Nov 2026, two Medium submissions filed

Program page and assets were re-verified 25 Nov 2026 against Mantis `list_bounties`.
Org verified, Ethereum, 18 official in-scope assets, Critical USD 5,000 to 20,000,
High USD 3,000, Medium USD 1,000, Low USD 250 to 500, paid in DOLA, PoC required.
Known issues explicitly accepted: emissions accrued with no staker are unclaimable
by design, and the CoinDAO deployer can hold up to 5 percent initial governance
control.

Repos are located locally: `E:/audit/monolith/src/Monolith` @ `3511ab54`
(28 May 2026) and `E:/audit/monolith/src/GovernanceFactory` @ `36cb2803`
(28 Oct 2026, "Coin DAO (#2)"). GovernanceFactory source commit is after the
last audit listed on the program page (April 2026).

Guard: `E:/audit/scope-programs/monolith-stablecoin-factory.md`, Active, reviewed
22 Nov 2026, 25 rules. The first 18 rules exactly match the 18 official in-scope
addresses from the live Mantis payload. Seven more are documented local additions:
two EIP-1167 clones explicitly operator-authorized and five clones marked research
only, not official scope. Re-audit 25 Nov 2026: 0 parse errors, 0 conflicts,
`--explain` returns authorized true for all 25. One official address,
sINV `0x08d23468...`, also matches an active rule in `inverse-finance.md`.

Verified-negative surfaces, do not re-derive without new code:
- swanUSD Lender accrual: `E:/audit/monolith/lender-fuzz/REPORT.md`, 800 post-fix
  invariant calls across two seeds plus 3 deterministic tests, all pass. Deployed
  Lender differs from repo HEAD in one operator-only line (fee cap 5000 vs 1000).
- CoinDAO staker and router reward accounting:
  `E:/audit/monolith/coinDAO-fuzz/VERDICT.md` and `LEDGER.md`, three fork campaigns
  totaling 3,360 handler calls with 6 invariants and a deterministic 60-op replay,
  zero violations. NM4-002 plain-withdraw forfeiture was filed as a Medium submission,
  not left as an accepted carve-out; the team decides.
- The Zellic v12 report at `https://v12.sh/runs/1892/public` is retired and could
  not be retrieved, so its finding headings remain an unclosed prior-art gap.

Live 29 Nov 2026: 5 submissions, all `new` (2 filed 25-26 Nov, 3 on 29 Nov; IDs in Mantis). The InterestModel zero-debt rate Medium (original
`0x5b67...`; any caller inflates the rate 1024x at zero debt; the in-scope invUSD
deploy block overcharges the first borrower; the yAudit Low 4 prior-art risk is
disclosed) and the StakedGovToken `withdrawTo` unclaimed-yield Medium (`0xfdc6...`;
plain withdraw burns the stake before harvest, so the remaining stakers capture the
exiting staker's share; High reclassification requested via `add_submission_followup`).

The class sweep after those submissions is verified negative: the only live empty
original-model market is the permissionless Gold USD `0x0e53...`, not in the 18 assets
and a third-party child, so out of scope; the in-scope invUSD has about 2.5k free debt,
so the zero-debt branch is not reachable; the swanUSD uses the V2 InterestModel with
the zero-debt guard; the sINV -> ERC4626Feed -> invUSD chain is consistent (see
`references/monolith.md`); the live CoinDAO 2 percent quorum sits inside the accepted
deployer-5-percent risk; the local reserve fee 5000 versus the 1000 comment is
governance/admin. Do not re-audit these without new code.

Swan DAO (`swanUSD`) is a Monolith Lender deployment: do not re-vet it as a new
target. Its own DAO/PSM stack sits outside the Monolith bounty, and the swanUSD
Lender accrual is already the 800-call fuzz above.

## SYMMIO (Sherlock bug bounty #5, 808,808 USDC) - vetted 26 Nov 2026, PARKED, never hunted

Artifact: `C:/Users/TUF-GAMING/Documents/symmio-bounty-verdict-2026-11-26.md`. Do not re-derive
the program terms or the economics; re-open only on an official scope/version change, TVL above
about USD 8M, a confirmed large payout, or the operator explicitly choosing the withdrawal path.

Program facts: LIVE since 2024-08-08, max 808,808 USDC but TVL USD 1.38M caps a Critical at about
138k (Base about 57k), min 80,000, min 30 percent paid in SYMM (USD 0.004361, 12.4k daily volume),
250 USDC native-Polygon deposit, PoC every tier, KYC unstated. Scope pins 0.8.4 (protocol-core
2024 plus perps-core a7d4a20, Jun 2025) while the live system is 0.8.5/0.8.6, so new code is out
of scope. Full economics and scope detail: `references/symmio-and-sherlock-scan-2026-11-26.md`.
Monitor: cron `fd6f1d7f135c`, every 6h, no_agent `symmio_monitor.py`, alerts on scope pin,
lastUpdatedTimestamp, payout, status, or TVL above USD 8M.

Settlement/liquidation pass DONE 26 Nov 2026, also negative. Artifact:
`C:/Users/TUF-GAMING/Documents/symmio-settlement-liquidation-pass-2026-11-26.md`. The lane is
structurally permissioned: `settleUpnl` needs `partyBStatus` plus a Muon signature, every
LiquidationFacet entry point needs `LIQUIDATOR_ROLE` (and grantRole forbids that role for any
address holding partyA positions), disputes need `DISPUTE_ROLE`, and the only permissionless
entry is `forceClosePosition`, whose price is bounded by the Muon high-low signature. Two real
code defects were found and both stop at DoS without fund loss, do not submit them:
(1) `ForceActionsFacetImpl.forceClosePosition` verifies the settlement signature against
`quote.partyA` (line 87) but calls `LibSettlement.settleUpnl(..., msg.sender, true)` (lines 114,
123) while LibSettlement requires `quote.partyA == partyA` (line 42), so settle-and-force-close
reverts for every caller except the quote's partyA; (2) `LibLiquidation.liquidatePartyB` computes
`value = A - remainingLf` with `remainingLf = A - C + U`, so it underflows whenever U > C inside
the NORMAL window (C < U < C + L - A with A < L, for example C=10, L=15, A=5, U=19). That window
closes as soon as the loss exceeds L, so it is a transient revert, not a freeze. Prior art from
contest 577 covers 10+ reports on this lane (#11, #17, #20, #22, #33, #39-#42, #45-#47, #52,
#53) with only M-1 accepted, and M-1 is acknowledged, so it is a known issue. VERDICT: close
SYMMIO unless the team confirms scope moved to 0.8.5/0.8.6; the remaining edge is at best a few
thousand dollars of griefing.

## Sherlock scope-drift scan and new target gates (26 Nov 2026)

Reference: `references/symmio-and-sherlock-scan-2026-11-26.md`. 41 programs scanned: 30 with repo
pins, 11 address-only, 7 pins 404. Drift is a disqualifier, not a lead: a pin far behind HEAD
means the live code is not paid (SYMMIO: 1,224 ahead and 0.8.5 out of scope). Top drift: SYMMIO
1,224; Mellow 729; IOTA 284; 40acres 205; Midas 109; Union 102 (pin 2023). Scope near code by
payout: Aave V4 USD 2.5M (26 ahead), Cap USD 1M (0, stale), Scroll 250k (go-ethereum), Tenor
200k (9), Puffer 100k (11), USX 100k (0; parked 28 Nov 2026, see `references/usx-sherlock-273-2026-11-28.md`), Vesu 50k (1). Address-only, not worked: Veda USD 1M,
Moonwell 250k, Babylon/Paradex/Aero 500k each. Gate sheet: Superform v2 pays only `v2-periphery`
`/src` (v2-core OUT), Critical 20k-100k, 50/50 USDC/$UP, USD 20 fee, KYC; Royco 10% min 50k max
250k, 10 assets, six audits; Intuition 10% min 5k max 100k, 16 assets, TVL untracked, five audits
and a long known-issues list.

Follow-up 26 Nov: Aave V4 #300 Critical USD 100k-2.5M, 34 files, TVL USD 776.8M; pass1-5 verified-negative on pin, see `E:/audit/aave-v4/pass5-2026-11-27.md`. Tenor #407 20k-200k, 54 files, nine audits. Puffer #355 25k-100k, 53 files, 20+ audits. Superform fresh map: 255 commits and 274 files since
the Nov 2025 audit, but only 12 added and 1 modified in src (SuperVaultExecutor, BatchOperator,
UpOFT/UpOFTAdapter, Morpho and gas oracles); the PPS oracle files have zero commits.

Scoped-ref and delegation verification rules: `references/scope-ref-verification.md`. Resolve the
scoped ref with `gh api repos/<r>/commits/main`, never `pushed_at` (any-branch, makes an old main
look fresh), and pass that exact sha to any delegated review; then re-check the child's
`git rev-parse HEAD` and every "file absent" claim at the sha, because a child can clone a feature
branch and report the wrong tree. Sherlock keeps a 250 USDC deposit per report and forfeits it for
AI-generated reports, so the operator writes the final narrative.

## Cross-checking a shared target list against prior work

When handed a pasted list of bounty programs and asked which ones are untouched,
classify every entry from evidence, not from memory:

1. Parse each entry into (program name, platform, announcement URL or status id).
   Match by that identity, not by project name: a build/integration bounty and a
   bug bounty for the same protocol are different programs, and a closed build
   bounty does not mark the bug bounty as worked. One org can host several live
   bounties with different slugs and scope, so a rejection or parked verdict on
   one slug says nothing about a sibling slug: compare the exact slug and the
   in-scope assets before transferring a verdict.
2. Batch the history check. For more than a few targets, query the Hermes
   `state.db` read-only with sqlite3 (`sqlite3.connect('file:' + path +
   '?mode=ro', uri=True)`) and group `messages` by anchor, session and role
   instead of issuing one `session_search` call per name.
3. Anchor on distinctive strings: platform + program name, an announcement
   status id, or a repo path. Never substring-scan short generic tokens like
   `exactly`, `cosmos`, `metric` or `raac`, case-insensitive matches hit
   ordinary prose and unrelated strings, so every hit needs context checked.
4. Promote a hit to "worked on" only with artifact evidence: a clone under
   `E:/audit` or `E:/bug bounty`, a TRACE/notes/verdict file, a fuzz harness, a
   PoC, or an entry in this register. A mention in a research PDF, aggregator
   dump or scouting list is a mention, not work.
5. Report both buckets with counts and evidence paths, and label depth
   separately: surveyed with no finding, active campaign, or finding submitted.
   State plainly when a program appears only in a list.
6. Close with a short numbered set of next actions (vet one target, rank the
   untouched ones by PoC feasibility, or resume the active campaign); this user
   picks from numbered options.

Absence from this entry is not proof a target is untouched: check session history and `E:/audit` before claiming first pass. When the operator says a target ran in a cross session, locate that session and reconcile its artifacts instead of re-hunting. On a live diamond, `proxy()` and a version label are not authority: call `integrations()` and the proxy's `hasRole(CONTROLLER, controller)`. Keep the register under its size cap; when adding an entry, compact a stale paragraph in the same patch rather than appending.
Keep this register under the skill size limit: when adding a new verdict, compact
an older verbose entry in the same patch instead of only appending. WHY: a full
register stops accepting patches exactly when a new finding needs recording.

## Optimism (Immunefi, $2,000,042) - ETHLockbox pass 1, 26 Nov 2026

Scope event: 17 assets added 2026-11-26T11:38:48Z, 8 old implementation addresses removed in the same
second (net +9). Immunefi counts 45 entries / 26 smart contracts; the bugbounty.fyi page said 35/22, so
use the platform's own count.

Load-bearing asset: ETHLockbox `0x322b47Ff1FA8D5611F761e3E275C45B71b294D43` (L1, proxy) holds
182,310 ETH. The OptimismPortal proxy is at 0 ETH, so the ETH migration to the lockbox already happened
and the lockbox is the live vault. DelayedWETH (new) holds 35.3 ETH in bonds. ETHLiquidity and
SuperchainETHBridge on OP Mainnet hold 0 ETH: the L2 interop bridge is deployed but not funded, so only
the L1 side carries funds at risk today.

Deployed implementation reports **2.0.0**, and repo `develop` is 2.1.0. The only diff is the pause guard in `migrateLiquidity`.
Verified-negative on a mainnet fork (10/10 tests, `E:/audit/optimism-interop-2026-11-26/harness`):
unauthorized `unlockETH`/`lockETH` never move funds (256 fuzz runs each) and unauthorized authorize/migrate
reverts `ProxyAdminOwnedBase_NotProxyAdminOwner`; pause blocks `unlockETH` and is inherited by the portal
while `lockETH` keeps accepting deposits; `unlockETH` requires an authorized portal,
`l2Sender() == DEFAULT_L2_SENDER` and `_value <= balance`; `authorizePortal` requires the same ProxyAdmin
owner and the same SuperchainConfig through the portal's SystemConfig; `migrateLiquidity` requires the
target to have authorized the source first and moves the whole balance.

Open differential, not a payable finding by itself: on deployed 2.0.0, `migrateLiquidity` succeeds while
paused and moves the full 182,310 ETH (reproduced on fork). 2.1.0 blocks it. Caller is the ProxyAdmin
owner only (`0x5a0Aae59D09fccBdDb6C6CcEB07B7279367C3d2A`), the target must share that owner and must have
authorized the source, so it is an admin-path pause gap already fixed upstream, not a third-party theft.

Design property: `authorizedPortals` and `authorizedLockboxes` are append-only with no revoke, and any
authorized portal can unlock the whole balance, so one mis-authorized address is a permanent full-balance
spender. Next pass should attack portal-side accounting (`_unlockETH` before screening, the bridge-hook
hold path, `_lockETH` on a failed call), not the lockbox access control, which is closed.

Pass 2 (27 Nov 2026): the deployed portal is **6.1.0** (commit b0fe977f), while develop is **7.9.1**. The
bridge hook and its hold paths only exist in 7.x, so on mainnet `_isUnsafeTarget` blocks only the portal
and the lockbox, and L1StandardBridge is not blocked (proven by revert selectors). `INTEROP` feature flag
is 0, `ETH_LOCKBOX` is 1: `migrateToSharedDisputeGame` is dormant and returns `NotUsingInterop` before the
owner check. The deployed `Types.WithdrawalTransaction` uses `uint256 gasLimit`, not `uint64`, so develop
structs produce a different selector. 7/7 portal tests pass:
deposit and `receive()` both lock into the lockbox, a paused lockbox blocks finalize (`CallPaused`) but
not deposits, target = lockbox/portal gives `BadTarget` while L1StandardBridge reaches `Unproven`, and
`portal.migrateLiquidity()` lets the owner sweep donated ETH into the lockbox.
The program has **10** known issues, not 11. Five are contract-side (token foot guns, deposit griefing via
MAX_RESOURCE_LIMIT, stuck cross-chain messages, stranded ETH via aliasing, fake ERC-20 withdrawal); all
reduce to cost-based griefing or upgrade-required stuck funds. Item 10 (fake ERC-20 withdrawal via L2StandardBridge; circumventing the
L1StandardBridge check) is the only one the program says will pay if broken, and it needs a
cross-chain acceptance test, not a fork PoC. Interop ETH pools are separate per L2, bootstrapped with
uint128.max wei; the L1 lockbox does not back them.

Acceptance harness proven (27 Nov 2026): `TestSupernodeInteropETHBridgeConservation` PASSED in the
op-devstack two-L2 supernode preset, `rounds=3 amount_wei=1e16`, both pools back at uint128.max and the
sum conserved. Getting there needs: full `forge build` of contracts-bedrock (600 artifacts), the forge
client's compile watcher disabled via an env-gated patch in `op-deployer/.../forge/client.go` (it SIGKILLs
forge the moment "Compiling" prints; that, not OOM, was the earlier failure), and op-reth run through a
Docker wrapper because the published image needs glibc 2.44. Log: `E:/audit/optimism-interop-2026-11-26/ope2e/test_final.log`.

Whole-program sweep (27 Nov 2026) closed the remaining contract surface with no payable finding, so do
not reopen the contract layer without a new deployment. Proof system (DisputeGameFactory,
AnchorStateRegistry, both Super dispute games, DelayedWETH bond model, MIPS64, PreimageOracle) in
`proof-session1a/b/c.md`; four L1 bridges with 6 fork tests and 256-run fuzz per authorization path in
`bridge-session2.md`; SystemConfig, ProxyAdmin, AddressManager, SuperchainConfig and PolicyEngineStaking in
`config-session3.md`. MIPS differential fuzz of the Go VM against Solidity MIPS64 ran 27.8M executions
across arithmetic, syscalls, hints, preimages and clone-MT with 0 divergence (`mips-diff-fuzz.md`). The
ETHLockbox invariant campaign ran 960 random sequences with balance, pause and authorization invariants
intact (`invariant-report.md`). Residual payable surface is interop only, and it stays dormant while the
INTEROP feature flag is 0; the same-timestamp filter versus supernode divergence is liveness, not a funds
path. Evidence root: `E:/audit/optimism-interop-2026-11-26/`.

## Maple (Immunefi, USD 500k) - PARKED 22 Nov 2026, verified negative on core, config and fuzz

Program: Critical USD 50k-500k at 10% of funds directly affected, High USD 10k-25k, PoC every severity,
KYC at payout, paid in USDC or SYRUP by the team. 40 scope assets, 20 added 11 Nov 2026 (Globals v500,
Pool Deployer v5, PoolManager, WithdrawalManager and StrategyManager implementations, LiquidityRouter,
strategy factories), all 20 live on Ethereum. Pools hold about USD 1.51B, but the new strategies are
bootstrap-only: real AUM sits in defiUSDT (about USD 20M) and defiUSDC (about USD 4M).

Do not re-derive without new code. `globals-v2`, `pool-v2` and `withdrawal-manager-queue` are formatting
and pragma-only diffs against their audit commits, and every external entry point in them is trusted-role
gated. Eighteen mainnet Strategy Managers are active and configured, with valid delegates and the v1
deployer already revoked. A 250k-transaction Medusa and Echidna campaign on the funded Allocation Strategy
instance broke none of the AUM, cap or authorization invariants. The 28 known issues plus 14 trust
assumptions already cover pool withdrawal ordering, the permission bitmap, strategy yield cancel and the
impairment branches. The one untouched angle is `realizeYield`/`cancelYield` vesting combined with one
Strategy Manager serving multiple pools, which needs mainnet state rather than a static harness. Evidence:
`E:/audit/maple/`.

## Sky (Immunefi, up to USD 10M) - PARKED 27 Nov 2026, v1.16 controllers inert

Program pays 10% with a USD 150k floor and USD 10M cap, no KYC, USD 50 fee, DAI/USDS via the next
spell. PAU is absent from known issues. Latest audit is v1.14.0. On-chain 27 Nov: the SLL PAU
controller 0x27d6... has zero integrations and no CONTROLLER role on ALM proxy 0x1601..., so the
~425.6M sUSDS + 134.0M PYUSD are NOT governed by it; proxy() is only a pointer. ETH SPUSDC wires
CCTP+ERC4626; ARB PAU wires only CCTP; ARB SPUSDT wires LayerZero/SparkVault/TransferAsset but its
proxy role check reverts and balances are zero. v1.16 delta is enumerable views, a dormant
SwapAssetFacet, PAUFactory create2 and comments in UniV4. Controller/RateLimits tests 9/9;
AdministeredAgent suite 80/80. Reopen only when a v1.16 controller has non-zero integrations and
CONTROLLER on a funded proxy. Detail: references/sky-pau.md.

## Tether Bug Bounty (self-hosted, tether.io/bug-bounty) - VETTED 27 Nov 2026, PARKED as primary target

Program facts read off the page and its Terms (updated 15 May 2026): self-hosted, no escrow, no rep gate,
no submission fee, KYC for payout. RP1 $1k-5k down to RP5 $10-50, paid in USDT/BTC at Tether's sole
discretion. Terms 7.1 bars contesting the award, liability is capped at US$100, and disputes go to CPR
arbitration under BVI law, which costs more than the cap. No payout history, so a valid RP1 is an expected
$1-3k with real non-payment risk.

Scope is NOT smart contracts: `github.com/tetherto/tether-io-bug-bounty-scope` lists 39 WDK repos (JS/TS
wallet modules for EVM/7702/4337/BTC/SOL/TON/TRON/Spark, Kotlin and Swift cores, a C native signer addon),
the QVAC SDK + QVAC Workbench, and `wallet.tether.io`. Third-party software is out of scope but integrations
are in scope. Rules: own accounts only, no availability testing, no social engineering.

Audit depth and quality (cloned wdk-cli, wdk-utils, wdk-backup-cloud-react-native, wdk-signer-local):
2025 repos pushed daily, no audit PDFs, 0-10 stars (wdk 290, qvac 830). Crypto is competent: scrypt
N=2^16 r=8 p=1 plus AES-GCM with salt/IV/tag, seed.enc mode 0600 and write-then-rename, so payable bugs
would have to be protocol level. `wdk-mcp-toolkit` is archived; the live surface is `wdk-cli`'s daemon
plus MCP server, which gates confirmation only through tool-description text
(`src/mcp/server.js:251,279,343,365`), so a prompt-injected agent can call `send` with dryRun=false.
Triage will likely call that informational.

Parked because the $5k ceiling does not justify wallet-SDK depth (delegation/paymaster/derivation review is
days per module) and the payout side is discretionary and unproven. Re-open only for a deliberate
wallet/agent-security practice pass; the best slices then are `wdk-wallet-evm-7702-gasless` (beta, fresh,
low attention) and `wdk-cli` daemon/MCP. The Android APK is public (`tether-wallet-app-releases`, 1.16.0-149,
25 Nov 2026) but the scope text names only `wallet.tether.io`; get written scope confirmation before any
Android work.

Noise: `tetherto/wdk-utils#69` is a coordinated WalletGuard phishing campaign (fake mnemonic-leak notice
pointing at a "wallet-security-check" page and a `walletguard-cli` package that harvests seed phrases and dev
credentials), rebutted by maintainers 25 Nov 2026. Never follow links or run installers from scope-repo issues.

Pass 2 (27 Nov 2026, operator picked the 7702 module + wdk-cli/MCP): full read of
`wdk-wallet-evm-7702-gasless` d2f2f41, `wdk-cli` bf23c69, `wdk-utils` 428dac3, `wdk-wallet-evm` 247c46d,
plus AK 0.4.3. No payable code bug in the 7702 path: auth chainId 0 is rejected before signing, nonce comes
from the pending nonce, the AK paymaster flow only merges paymaster/gas fields onto a local copy and asserts
the final paymaster equals the approval spender, token approval is exact with the USDT reset, and the quote
cache is nonce-checked and deleted on use. wdk-cli findings are architecture, not code: write MCP tools have
no programmatic approval gate (`send_token` with `dryRun=false`, `call_method` on `approve`), the daemon accepts
any same-user client on a fixed global pipe with no token, and `module add --name` reaches cmd.exe through
`shell: true` before the passphrase prompt. The one money-impact finding is adjacent, in the swap adapter:
`wdk-protocol-swap-velora-evm` 12608ca takes the API's `data` and checks only router, version, hex shape and
value, never decoding `beneficiary`, tokens or `fromAmount`; the SDK returns the HTTP response verbatim, so a
compromised Velora API can redirect the swap output. PoC `E:/audit/tether-wdk/poc/velora-verify-poc.mjs` runs
the real verifier body and ACCEPTS calldata carrying the attacker address while still rejecting wrong router,
value, shape and version. Full report `E:/audit/tether-wdk/REPORT.md`. Realistic outcome $500-5k if triage
accepts the compromised-third-party-API threat model, otherwise informational. Do not re-open the 7702 module
or wdk-cli for shallow bugs; the remaining value is in the protocol adapters and the unverified wallet.tether.io
web app.

Web pass 27 Nov 2026: `wallet.tether.io` is a Next.js marketing/download site, not a web wallet, so the listed
scope is exhausted after one pass. No login, no dashboard, no custody. Only dynamic surface is the delete form,
which POSTs `{"email"}` to `https://wallet-api.tether.io/api/v1/account/deletion-request` and redirects to
`/delete-account/already-deleted` on 403 (a deleted-account oracle only if non-existent emails get 200, untested
because Cloudflare WAF blocks datacenter IPs on that path). The API is Fastify behind Caddy + Cloudflare,
`/api/v1/health` publicly leaks version `1.11.1` and deploy commit, `/docs` is 401, `/openapi.json` is 404, and
missing paths return a 200 soft-404, including `.well-known` files. No high or medium finding; only notes are the
403 oracle, version disclosure, and `script-src 'unsafe-inline'` in the CSP. The real product is the 351 MB APK
(public in `tether-wallet-app-releases`) and that API, neither of which the scope names explicitly, so get written
scope confirmation before an active pass. Report `E:/audit/tether-wallet-web/REPORT.md`.

## Midas (Cantina, Solana + EVM) - M-01 known issue, no submission

Live bounty, KYC, USD 20 fee, USD 500k pot; Solana cap USD 400k. Scope `programs/**/*.rs` in `midas-apps/contracts-solana`. Halborn May 2025 (commit 7a2be54) covers all four programs. M-01 (`reject_mint_request` / `reject_redeem_request` close without refund) is documented in Halborn 7.4 and ACKNOWLEDGED at Informational, so the program's known-issue exclusion applies. PoC 3/3 and 67/67 pass on live `.so`; not eligible. Do not submit. Artifacts `E:/audit/midas-solana/findings/KNOWN-ISSUE-M-01.md`, `audits/Halborn_Midas_Vaults_Solana_Program.pdf`, `findings/result.json` (`NO-GO_KNOWN_ISSUE`). Gate sheet `E:/audit/target-scan-2026-11-28/P0-GATE-SHEET.md`. Post-audit delta review and fiat redemption review are negative; fiat approval event lacks the fiat amount, an operational reconciliation note only (`E:/audit/midas-solana/DELTA-REVIEW-2026-11-28.md`, `FIAT-REDEMPTION-REVIEW-2026-11-28.md`). Access-control/data-feed review is also negative; 47/47 tests pass, no privilege escalation. Midas is exhausted for this engagement (`AC-DF-REVIEW-2026-11-28.md`). Token-authority review is also negative; 15/15 tests pass, T-01 missing mint binding is a hardening note only (`TOKEN-AUTHORITY-REVIEW-2026-11-28.md`).

## 3F Grunt (Cantina, USD 250k) - remaining surfaces negative, G-02 PoC not eligible

PT/YT core negative; manager/facility/funds pass: `forge test` 1,723 passed, 0 failed, 1 skipped, 70 suites. G-01 quorum-zero intended/tested, not a finding. G-02 `LibIntent.receiveTokenFrom` credits nominal amount; PoC PASS (`test/facility/G02FeeOnTransfer.t.sol`, 3/3 with standard-token control) shows last depositor unbacked, but ChainSecurity 3F Grunt Funds 4.6 lists fee-on-transfer ERC-20 as unsupported, so it is a hardening gap only, not payable. G-03 USCC oracle staleness depositor-gated. No submit. Report `E:/audit/grunt/GRUNT-REMAINING-2026-11-28.md`, PoC `E:/audit/grunt/G-02-FEE-ON-TRANSFER-POC.md`.

## Makina (Cantina, USD 500k) - P0/P1/P2 verified negative

Live, KYC, USD 5 fee. Scope core v1.2.0 only; periphery not listed. ChainSecurity final commit `2f4e8e63` (6 May 2026): 0 critical, 3 high and 5 medium all resolved, 2 low open. Local `fe2d7e28`; diff to audit final only PDF/package. `forge build` passes; `FOUNDRY_PROFILE=ir forge build` is required before tests. 36/36 Across bridge tests pass. P2 found no unprivileged loss: Across sent-transfer cancellation is Sigma MAK-03, operator-only, no direct profit, trusted-entity exclusion. No PoC, no report. Artifacts `E:/audit/makina/`.

## Register hygiene

Change an entry, then compare the LF-normalized length
(`len(open(path, newline="").read().replace("\r\n", "\n"))`) before and after, keep the delta at or below
zero by compacting the largest older entries in the same pass, and report both numbers. The 100,000 cap
counts LF-normalized text, so raw Windows byte counts overstate it by about one char per line.

When a patch reports a non-exact or context-aware match, re-read the lines above and below the edit.
Approximate matching can consume the tail of the preceding sentence and silently drop a clause.

A newer skill or later session on the same target is authoritative: point this register at it, put a
superseded-status line on older maps, and keep the entry as a verdict summary, not a second full map.

Status columns are snapshots at filing. Query the platform (`list_my_submissions`) before a follow-up or a
close, because a stale `new` is often already `duplicate` or `rejected`. Another session can write this file
mid-task: re-read before each patch, then verify section count and LF size, since a lost section produces no
error.

## Procedure lives in the companion skills

Do not re-derive campaign procedure from this register. It is in `audit-competition-hunt`:
acquisition and build (Windows npm git-dep workaround, public exports missing the test tree),
reading `SECURITY.md`/`Known_issues`/`audits/` first and mining accepted-behaviour entries for the
invariants they assert, working an audit finding as a lead plus the sibling-gap guard scan,
non-vacuous invariant campaigns, Anchor `init_if_needed` semantics, and Box offload quirks.
Code-age vs listing-age verification is in `new-feature-bug-hunt`; rep/KYC/deposit gates in
`bugbounty-target-selection`.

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
