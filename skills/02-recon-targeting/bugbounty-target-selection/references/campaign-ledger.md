# Campaign ledger (verifiable outcomes, not to be repeated)

Master index for the 24-25 Nov 2026 campaign: `E:/audit/INDEKS-HASIL-2026-11-25.md`.

Each entry is a completed engagement backed by files under `E:/audit/<target>/`.
Before resuming any of these, re-read the LIVE program page: gates and scope
change. A parked verified-negative is not an invitation to re-run the same hunt.

## Evidence discipline for every entry

- Execution counts come from the harness's own log line (`fuzz: ... execs: N`), never
  from rate times time: an estimate understated one campaign 7x and had to be corrected
  in two published files.
- Re-read live state before writing it: balances move, so a number copied from an
  earlier pass can be hundreds of ETH stale by the next session.
- When re-checking a target, grep the verdict register for the project and read every
  hit's section heading; brief entries hide inside aggregated sections such as
  `other parked targets`.
- Re-run the suites you cite and record the command and pass counts. If you cannot
  re-run one, mark the number as carried over from an earlier pass.

## Maple (Immunefi, 22 Nov 2026)

- Scope: 40 assets, max $500k, PoC + KYC required, live since Jan 2022.
- Audits: Sherlock Sep 2026 (4 low/info), Cantina Oct 2026 (5 low + 4 info).
- Post-audit commits were formatting or fixes already in the reports.
- Baseline: 1,702 core tests passed (strategy-manager 283, allocation 348,
  defi 390, globals 202, pool 357, withdrawal queue 122).
- Negative PoCs: 4/4 in each of two repos, expected trusted-role reverts.
- Fuzz: Medusa 14/14, Echidna 13/13 (50k calls, 16,959 unique instructions).
- Deployment: 18 active Strategy Managers, caps and registry consistent.
- Yield/multi-pool integration test passed with 1-unit rounding tolerance.
- Artifacts: `E:/audit/maple/maple-deep-dive-2026-11-22.md`,
  `maple-final-2026-11-22.md`, `maple-yield-multipool-2026-11-22.md`.

## Metric (22 Nov 2026)

- No KYC, PoC not required, $50 submission fee, novice gate, max $500k.
- Rule: local forks only; no testing with pricing oracles or third-party contracts.
- Latest register state: P0 GO 2026-12-04; MultiplierOracle, ScheduledMultiplier, B20AssetParams and RobinhoodStockTokenParams are unaudited and deployed; hunt not started. Do not claim a verdict without running the fork tests.
- Artifact: `E:/audit/metric/VERDICT-METRIC.md` plus oracle/pool invariant traces.

## Veda / Boring Vault (Sherlock, live 17 Nov 2026, 22 Nov 2026)

- Max $1M, $250 stake per report, PoC against live fork, KYC at payout.
- 122 scope entries, 86 unique addresses, 11 chains. Config and code both in
  scope; trusted-role-only bugs are out of scope, but giving an unprivileged
  address a trusted capability IS in scope.
- Known issues close yield-streaming asymmetry, empty-vault states,
  performance-fee net posting, queue pricing, hashed requests, frozen
  deny-listed shares, `shareLockPeriod=0`, rate pause, redeem-mint path,
  independent cross-chain rates.
- Largest mapped vault: Optimism Ether.Fi Liquid ETH, $74.8M.
- Verified negative: EOA has no trusted capability on manager vault control;
  decoder semantic tests 7/7 passed (OFT/CCIP/MPortal under-pin checks);
  decoder used by the live vault actually pins every address-bearing argument.
- Deployed vs HEAD: vault 13/13 files same, manager 16/18, decoder 0/27,
  accountant 15/16, teller 17/19, delayed withdraw 18/19, lens 16/19.
  Deployed decoder is OLDER: rejects OFT compose and has no SVM CCIP.
- Accountant fee math identical despite managementFee→platformFee rename.
- Old Teller is covered by Seven Seas A-10 (SHA256 match to commit
  `35433417`), A-7 (`9c6e1e44`) and Arctic/A-4 (deny list, supported assets).
  All its authority capabilities were revoked at Optimism block 149878153;
  owner is zero. No callable surface remains.
- Artifacts: `E:/audit/veda/veda-recon-2026-11-22.md`,
  `veda-decoder-semantic-2026-11-22.md`,
  `veda-deployed-vs-head-2026-11-22.md`,
  `veda-deployed-components-2026-11-22.md`,
  `veda-teller-old-audit-coverage-2026-11-22.md`.

## Exactly (Cantina, recon 23 Nov 2026)

- Program: $10k-$25k Critical (10% of damage cap), $5k-$10k High, $50 refundable deposit, KYC to join, PoC required, self-triaged, 60-67 reports in first 11 days. TVL ~$10.6M.
- Oct 2026 commits are deployment artifacts only (deployments/base/*.json, .openzeppelin/base.json, hardhat config), NOT new .sol logic. Market.sol last functional change Apr 2026; Auditor.sol Sep 2026 NatSpec only.
- The genuinely new code (Auditor non-collateral PR #815, Morpho FlashLoanAdapter + PriceFeedInverse) was audited by ABDK on 17 Sep and 19 Oct 2026; both PDFs are public and linked by the program page as known issues. Do not re-report acknowledged CVF items.
- Scope guard: E:/audit/scope-programs/exactly-cantina.md, 54 active rules, audit clean.
- PoC EXECUTED (6 tests pass, Base fork block 61058483, E:/audit/exactly/poc): checkLiquidity does pass for a wARS-only account and even an empty account, BUT Auditor.accountLiquidity returns 0/0 and a real floating borrow reverts 0x15d58176 InsufficientAccountLiquidity. collectCredit forwards msg.sender as borrower, so on-chain Auditor check always applies. No theft, freeze or unbacked debt possible. RETRACTED the earlier High/Critical hypothesis.
- Artifact: E:/audit/exactly/verdict-exactly-2026-11-23.md. PARKED. No payable finding. Reopen only on new deployment/implementation/scope.

## Yearn (Sherlock, sweep 23 Nov 2026)

- Scope guard E:/audit/scope-programs/yearn-sherlock.md, 63 rules active. TVL top: USDS-1 $18.3M, USDC-1 $13.5M, DOLA-sUSDe $9.3M.
- Live versions 3.0.2/3.0.3/3.0.4, no 3.1.1. Transfer-hook commit 89ab996 is NOT deployed.
- Deployed USDC-1 source byte-matches repo commit 104a2b233b (3.0.4), so the "in-scope contracts unaudited" program claim does not hold for core code. ChainSecurity audit read: no High/Critical, 2 Medium fixed, accepted risks listed.
- Static pass over _redeem/deposit/mint/withdraw plus live config: no unprivileged payable candidate. No PoC, no $250 staked.
- Artifact: E:/audit/yearn/sweep-2026-11-23.md. PARKED.
- Follow-up EXECUTED: compiled 3.0.4 bytecode + EIP-1167 clone harness (E:/audit/yearn/harness). 4 tests pass locally and on mainnet fork, incl. 1000 fuzz runs over payout/multiplier/gain/queue order. Redeem bound holds; no over-withdraw. Artifact E:/audit/yearn/redeem-bound-results-2026-11-23.md. Still PARKED, no $250 staked.
- Second follow-up EXECUTED: withdrawn > current_debt reproduced (200M surplus unaccounted after unreported gain), oracle-dependent maxRedeem mock fuzz 1000 runs. 6 tests pass local + fork. No payable path; live oracle PoC blocked by program rule. Artifact E:/audit/yearn/redeem-bound-followup-2026-11-23.md.
- Third follow-up EXECUTED: verified 3.0.4 has NO sweep() entrypoint (78 external funcs, selector 0x01681a62 reverts), so the proposed two-step capture via sweep is invalid. Alternative next-depositor path tested: surplus stays stranded, later depositor cannot realize it. 8 tests pass local + fork. Same artifact updated. Yearn remains PARKED.
- Version check: 3.0.2 (f869f7e4ef, 74 funcs), 3.0.3 (92716ed729, 78 funcs), 3.0.4 (104a2b233b, 78 funcs) all lack sweep in source and ABI; eth_call 0x01681a62 reverts on live USDS-1/DOLA-sUSDe/USDC-1. Artifact E:/audit/yearn/sweep-version-check-2026-11-23.md.
- 0.4.x check: six in-scope 0.4.3/0.4.5/0.4.6 vaults are EIP-1167 clones of implementation 0x910e6E8c... (testVault, Vyper 0.3.3). It DOES have sweep(address,uint256), but `assert msg.sender == governance` and proceeds go to governance, never to total_idle. Governance = 0xfeb4acf3... trusted. No unprivileged capture path. Artifact E:/audit/yearn/sweep-04x-check-2026-11-23.md. Yearn PARKED.
- WATCH INSTALLED: cron job 16d941be2970 'Yearn deployment watch (Sherlock #30)', every 360m Asia/Jakarta, no_agent script yearn_watch.py. Silent unless 7 watched addresses' code/impl/apiVersion, 2 repo HEADs, or yearn.fi/v3 address set change; on change reruns forge fork tests. Baseline verified, quiet tick and simulated-change tick both tested. README E:/audit/yearn/watch/README.md.

## Beanstalk (Sherlock)

- Scope guard `E:/audit/scope-programs/beanstalk-sherlock.md`, 20 active rules:
  1 Ethereum and 19 Arbitrum addresses. Sherlock triage and mediation only;
  Beanstalk pays directly in BEAN on Arbitrum, no KYC, $250 deposit per report.
- Fresh source is the EBIP-21 sync in `UnripeFacet`, `EnrootFacet`, `LibUnripe`,
  `LibLockedUnderlying`, `System` and new `InitProtectedUnderlying`. Beanstalk's
  public audit list stops before this change; Basin audits are 2023.
- Baseline in Docker sandbox: 7/7 protected-underlying tests pass, with two
  test-only fixes for case-sensitive imports and nested diamond revert data.
- Enroot validation harness: 6/6 pass, including fuzz 256 runs for phantom stem
  and stem above tip. Duplicate stem, mismatched lengths, amount zero and
  cross-user enroot all revert. Happy path NOT verified because the mock
  deposit invariant blocks it; do not claim enroot validity from this harness.
- Protected-boundary harness: 9/9 pass, including fuzz 256 runs. A chop whose
  quote exceeds remaining local backing reverts; a small chop still pays its
  full quote. Confirms liveness/freeze, not over-withdraw. Custodian can restore,
  so permanent-freeze severity is weak.
- Deployed bytecode: all 20 scope addresses have nonzero code on the correct
  chain and recorded keccak hashes, but none matches local Foundry artifacts.
  Etherscan V2 verified 19/20; the diamond's verified `System.sol` is stale and
  lacks `protectedUnderlying`, but `getProtectedUnderlying` on the live diamond
  returns nonzero. EBIP-21 is live; do not park on stale verified source.
- Custodian is a Safe 1.4.1 (2-of-3); Beanstalk owner is a Safe 1.3.0 (5-of-9)
  with no overlapping owners. Only `InitProtectedUnderlying` writes the
  custodian and it refuses replacement; no public replacement proposal found.
- Hardhat suite: baseline 21/21 pass; with a 50% protected split added through
  `InitProtectedUnderlying`, 23/23 pass. Small urLP convert succeeds, a large
  chop reverts on local backing. Same liveness bound on the native fixture; no
  over-withdraw.
- Artifacts: `E:/audit/beanstalk/TARGET-VETTING-2026-11-23.md`,
  `E:/audit/beanstalk/ebip21-intake-2026-11-23.md`,
  `E:/audit/beanstalk/ebip21-validation-2026-11-23.md`,
  `E:/audit/beanstalk/hardhat-protected-final-2026-11-23.md`.
  PARKED, no finding and no $250 staked. Reopen only on a new deployment,
  implementation change, or scope change.
- Basin + LSD oracle pass 30 Nov 2026: Beanstalk repo re-sync (2 commits, both
  dex-ui only, zero contract changes), Basin HEAD == origin `ecf6923`. C4 and
  CodeHawks known issues all fixed on the deployed Stable2 (live probes:
  `decodeWellData(0,6)` -> [18,6], M-01 case 2.414e18, M-02 converges). MultiFlowPump
  v1.2.1 delta and every reserve-changing path verified; `sync` calls `_updatePumps`
  (Well.sol:640), negative PoC `test/PoC_SyncTwaInflation.t.sol` green. LSD oracle
  math checked against live wstETH/ETH 1.249e18 and ETH/USD 1629.958e8 feeds.
  Tests: pumps 26 pass (2 FFI-only), functions 26, Stable2 60 (4 testFail naming),
  well-function regression 36, invariants 7/7, Aquifer 11, WellUpgradeable 15.
  No payable finding. Artifact: `E:/audit/beanstalk/BASIN-LSD-PASS-2026-11-30.md`.
  Still PARKED.
- Web + core pass 1 Dec 2026: web scope has stored HTML injection in the governance
  proposal body (Snapshot body rendered by mui-markdown 0.5.7 / markdown-to-jsx 7.5.0
  with raw HTML enabled). Local PoC executes `<svg><script>`; live app inserts the
  same element into the DOM but the meta CSP `script-src` without 'unsafe-inline'
  blocks execution (verified on app.bean.money with a canceled test proposal in
  `genesisconductor.eth`). No Critical web. Core minting mapped: per-well deltaB cap
  is 1% of BEAN supply and the season mint is the sum across wells; MFP upgrade init
  deletes the snapshot, timestamp handling is consistent. No new payable finding.
  Artifact: `E:/audit/beanstalk/BEAN-WEB-CORE-PASS-2026-12-01.md`. Still PARKED.
- Multi-well deltaB cap harness 1 Dec 2026: `checkForMaxDeltaB` caps each well at
  1% of BEAN supply inside `capture`; `stepOracle` sums the capped values and `stepSun`
  mints the sum. Foundry test `test/foundry/sun/MultiWellDeltaBCap.t.sol` pushes two
  whitelisted wells to the cap and records supply 20,000, cap 200 per well, sum 400
  (2%), minted 405 (2.025% incl. 5 incentive). Candidate High illegitimate minting,
  not Critical; caveat: harness sets the TWA via MockPump, real exploit needs to hold
  each well above the cap  through a season and pay arbitrage. Real-MFP follow-up 1 Dec 2026: Basin test
  `test/DustWellCapRamp.t.sol` with live params (alpha 0.9993057966, cap 1s, maxRate
  0.000415714844729) drives the dust WBTC well (40.25 BEAN, 0.00008641 WBTC) to the
  attacker state (1000 BEAN, 1 WBTC) in ~5 hours, but the TWA deltaB is only
  20,582 BEAN (0.043% of supply). Reaching the 1% cap needs ~488 WBTC (~33.4M USD)
  of liquidity for a 70k USD mint, so the attack is unprofitable. Verdict: not
  submittable as High, keep as design/parameter observation, do not spend the 250
  USD deposit. Artifacts:
  `E:/audit/beanstalk/reports/BEAN-MULTIWELL-CAP-DRAFT-2026-12-01.md`,
  `E:/audit/beanstalk/Basin/test/DustWellCapRamp.t.sol`.

## Rhea Finance SC (HackenProof, recon 20 Nov, rechecked 24 Nov 2026)

- Rep 50, fee $10, PoC, 24h, first reporter. Program rules add KYC plus at
  least 1 paid Medium-or-higher report to access `hackenproof-public/burrowland`
  and the other three scope repos. Extra KYC at payout. This gate is invisible
  in the dashboard's `b_by_kyc=false` filter.
- rNEAR LST is a VERIFIED NEGATIVE: U256 share rounding, `#[private]` validator
  callbacks, conserved reward shares, symmetric validator accounting.
- The April 2026 $18.4M slippage double-count in `margin_trading.rs` is public
  and out of scope. The only value left is the post-hack burrowland fix, which
  is KYC-gated.
- Artifacts: `E:/audit/rhea/RHEA-SCOPE.md`, `E:/audit/rhea/RNEAR-TRACE.md`.
  PARKED until the operator completes KYC and earns a paid Medium report.

## Flow EVM Bridge (HackenProof, recon 24 Nov 2026)

- No rep or KYC gate, $1 fee, PoC, 24h first reporter. Only Critical pays $10k;
  the Flow EVM Bridge target is capped at $5k and High/Medium/Low pay $0.
- Repro must use latest Flow CLI emulator or FLITE localnet, full logs, exact
  commit hashes, attacker-only signed transaction. Unit tests, static-only,
  front-run-only, imported contracts and AI reports without PoC are rejected.
- PauseType bypass issues #198/#199 and #203/#204 are public and fixed in
  `main` (`isTypePaused(updatedCadenceAssociation)` in `FlowEVMBridge.cdc`).
  PR #211 is open and shows mainnet contracts still differ from `main`, with
  that pause check only coming in the next upgrade. Do not submit disclosed
  variants.
- Flow CLI v2.19.0 is installed at `E:/tools/flow-cli/flow-cli.exe`; source pinned
  at commit `8cdf3189` in `E:/audit/flow/flow-evm-bridge`. The bundled `flow test`
  harness cannot resolve core-contract imports on Windows: mainnet:// sources
  are mapped to local `imports/<address>/`, then emulator accounts are still
  missing even with `--fork=mainnet`. The real blocker is that `flow test`'s
  in-memory backend has no `InternalEVM`, so EVM-dependent contracts cannot load.
  WORKAROUND VERIFIED: run `flow emulator --contracts --evm-test-helpers`, create
  `flow-poc.json` with deployable contracts, then use scripts or transactions.
  `FlowEVMBridge` and `FlowEVMBridgeUtils` deploy to `0xf8d6e0586b0a20c7`; the
  conversion script returns 24244814 for 24.24481405 at 6 decimals and
  25470000000000 for 0.00002547 at 18 decimals. Next: real bridging transaction
  with compliant 6/18-decimal ERC20. BLOCKER: `flow evm gateway` runs on port 3000
  (chainId 0x286) but `forge create` returns `-32000 no signing keys available` or
  `contract was not deployed`; `cadence/transactions/evm/deploy.cdc` with ExampleERC20
  bytecode fails with EVM error 302. Funded the derived EVM address with 5 FLOW,
  did not help. A `0x` prefix on `--coa-key` is rejected; the Flow key derives EVM
  address `0x6fa7...` while the COA created by `deposit.cdc` is `0x2f59...`, and
  SHA3/SHA256 derivations do not match either. Deploying ExampleHandledToken from
  Cadence also failed (public path conflict, then key mismatch on another account).
  Fix the COA/key pair or use FLITE before attempting a bridging tx.
- WORKAROUND FOUND (25 Nov): FLITE is heavy (Docker+Go), so submit raw EVM txs
  via Cadence `EVM.batchRun` instead of the gateway. Build raw with
  `cast mktx --legacy --gas-price 0 --gas-limit 3000000 --create <bytecode>`;
  EIP-1559 typed tx fails with `typed transaction too short`, gas price 1 gives
  `out of gas`. A minimal 6-decimal ERC20 deployed successfully to
  `0xb8111824efEd70BB9EAF408d876ed45358d9a863` (gas 2,920,048, code visible,
  nonce 0 to 1). Artifacts: `E:/audit/hasil-batchrun-erc20-2026-11-25.md`.
  Still pending: onboard the EVM-native token to FlowEVMBridge, then run
  `bridge_tokens_from_evm.cdc` and compare 6-decimal escrow against EVM balance.
- ONBOARD + BRIDGE DONE (25 Nov): used `batch_onboard_by_evm_address.cdc`, a separate
  `poc-user` Flow account with its own COA, EVM mint/approve via `call.cdc`, then
  `bridge_tokens_from_evm.cdc`. 6-dec token: 123456789 wei -> 123.45678900 UFix64,
  exact. 18-dec token: 1234567890123456789 wei -> rounded to 1234567890000000000
  wei -> 1.23456789 UFix64, difference 123456789 wei stays with owner, not escrow.
  `castERC20AmountToCadencePrecision` prevents dust in escrow for EVM->Cadence.
  REMAINING: test Cadence->EVM via `bridge_tokens_to_evm.cdc` where
  `ufix64ToUInt256` is used. Artifact: `E:/audit/hasil-bridging-flow-decimals-2026-11-25.md`.
- CADENCE->EVM DONE, VERIFIED NEGATIVE (25 Nov): with `poc-user`, 18-dec token
  `1.23456789` UFix64 moved `1234567890000000000` wei exactly, escrow 18-dec went
  to 0 and owner ended at `1234567890123456789` wei. 6-dec token `123.45678900`
  moved `123456789` wei, both owner and escrow balances stayed at `123456789`.
  Both directions and both decimal regimes conserve funds; the UFix64/uint256
  conversion area named in the Flow program page has no payable finding here.
  Artifact: `E:/audit/hasil-cadence-to-evm-verified-negative-2026-11-25.md`.
- Artifact: `E:/audit/bedah-rhea-flow-hyperbridge-2026-11-24.md`.

## Hyperbridge / solidity-merkle-trees (HackenProof, recon 24 Nov 2026)

- No rep or KYC gate, $5 fee, PoC, 24h first reporter, platform-only disclosure.
  Critical $7k-$10k, High $3k-$3.5k, Medium $500-$700, Low $0.
- SRLabs Solidity audit found 14 issues (1 critical duplicate-leaf multi-proof
  bypass, 3 high, 5 medium, 4 low, 1 info) against hyperbridge `4580218` and
  SMT `135f2251`. ISMP baseline found 1 high, 3 medium, 1 low, 3 info at
  `922aafb`, mostly trusted-role items risk-accepted.
- FIX VERIFIED: SMT HEAD `6bbc83d` adds `UnsortedLeaves` / `UnconsumedLeaves`.
  Cloned to `E:/audit/hyperbridge/solidity-merkle-trees`, installed forge-std,
  ran `forge test`: 22/22 passed including duplicate-leaf and MMR forgery
  regressions. The merkle library is a verified negative for those classes.
- EVM baseline: sparse clone at `E:/audit/hyperbridge/hyperbridge`. npm install
  fails on git deps (EPERM) and pnpm rejects unsigned git tarballs; registry
  deps were installed in `E:/audit/hyperbridge/npmdeps` and copied in, forge-std
  v1.16.1 cloned separately, and 7 files needing unavailable git packages were
  renamed `.skip` locally. `forge build` succeeds; with
  `MAINNET_FORK_URL=https://ethereum-rpc.publicnode.com`, `forge test
  `--match-path 'tests/foundry/IntentGateway*'` gives 307/307 passing.
- Unprivileged probe: `tests/foundry/IntentGatewayV2UnprivilegedProbe.sol` tests
  partial-fill then third-party cancel conservation, input-token relabeling, and
  over-quote escrow. All pass, no exploit found. Full regressor now 311/311.
  Fresh hypothesis still needed for a payable finding. Next area: `SolverAccount.sol`
  and the post-audit ERC-4337 validation code. Slither 0.11.6 + solc 0.8.30 flags
  `_withdraw` reentrancy, but all reachable entry points are `nonReentrant`, so it
  is a false positive. `SolverAccount.sol` fully reviewed: only EntryPoint can
  call `validateUserOp`, fillOrder selectors are blocked on the 65-byte path, the
  162-byte path binds nonce key to commitment/session/calldata, and `debitOrder`
  is self-only. No unprivileged fund-moving path found.
- Post-audit EVM map (25 Nov): reviewed #1450 OwnableHandler/OwnableHostManager,
  #1207/#1199 relayer gating, HostManager, BridgeToken, ExtrinsicIntents
  onAccept/onGetResponse, and changelogs. All trust boundaries are host/owner/
  governance only; no unprivileged fund-loss path confirmed. Slither findings on
  ExtrinsicIntents are the same `_withdraw` false positive. 311 tests still pass.
  Open hypotheses: GET context `totalRequired` manipulation (appears blocked by
  host proof) and GET-response vs RedeemEscrow ordering. Artifact:
  `E:/audit/hyperbridge-postaudit-map-2026-11-25.md`.
- Both hypotheses closed (25 Nov): the ordering case is already covered by 7
  existing tests (`forge test --match-contract IntentGatewayV2Test --match-test
  'testCrossChainCancel'`), all passing, including the fully-filled race and both
  refund/redeem delivery orders. The GET context case is not an unprivileged path:
  context is part of the host-verified GetRequest and only the trusted handler can
  dispatch a response. No new test added; 311 tests still pass. Artifact:
  Artifact: `E:/audit/hasil-uji-hipotesis-hyperbridge-2026-11-25.md`.
- Substrate scope confirmed (25 Nov): live program page line 64 says Runtime,
  Pallets and Smart Contracts are in scope under the two repos. Checked out
  `modules/pallets/intents-coprocessor`, `hyper-fungible-token`, `ismp`. Pallet
  extrinsics: place_bid/retract_bid signed with reserve/unreserve; all governance
  calls use `GovernanceOrigin`; no offchain worker in the pallet. No confirmed
  fund-loss finding from static review. Residual hypotheses: no on-chain check
  that `user_op` matches `commitment` (needs tesseract evidence), offchain key
  concatenation without length delimiter, and governance-only `execute_on_gateway`.
  Heavy Rust builds should be offloaded. Artifact:
  `E:/audit/hyperbridge-substrate-scope-2026-11-25.md`.
- Bid pipeline traced (25 Nov): pallet stores opaque `user_op`; RPC `extract_bid`
  only decodes; SDK `Bid.selectableUserOpHash` (`Bid.ts:202-238`) enforces
  calldata fills only this commitment, signature prefix equals commitment, nonce
  key binds commitment/session/calldata, solver signature recovers under EntryPoint
  v0.9, and gateway selects by userOpHash. `BidManager.prepareSubmitBid` checks
  every fillOrder carries leg quotes. On-chain SolverAccount and gateway enforce
  the same bindings. Hypothesis that an unvalidated bid can produce a harmful
  UserOp is a verified negative. Artifact:
  `E:/audit/hasil-telusur-bid-tesseract-2026-11-25.md`.
- Rust pallet offload (25 Nov): Docker Agentic Platform `beanstalk-large`
  (8 vCPU/16 GiB), commit `e18c70b3`, rustup pinned 1.99.1 from repo.
  `cargo test -p pallet-intents-coprocessor`: 43 passed, 0 failed. `cargo test
  -p pallet-hyper-fungible-token`: builds, but the crate has no unit tests.
  No new finding. Sandbox stopped after collection. Artifact:
  `E:/audit/hasil-offload-pallet-hyperbridge-2026-11-25.md`.
- Fresh surface is the post-audit EVM rewrite: Sep-Oct 2026 per-leg escrow,
  owner pause, solver quotes, relayer whitelist, gateway release 4 with
  ERC-4337 and Permit2. Audit does not cover it.
- Repo pins Rust 1.99.1 (WSL has 1.100, 1.96, nightly). Monorepo is large;
  offload full Rust campaigns. Artifact:
  `E:/audit/bedah-rhea-flow-hyperbridge-2026-11-24.md`.

## Forevers Token DualDefense Audit (HackenProof, 24 Nov 2026)

- Pinned commit `1be3f523` cloned to `E:/audit/forevers`; scope only ForeversConstants.sol and ForeversToken.sol.
- Baseline 315 passed, 4 failed from missing docs/config and `vm.readFile` access, not token bugs. ForeversTokenTest 52/52.
- Hacken Sep 2026 audit covered the same two files: 5 findings, 0 critical/high, all accepted.
- PoC pack `contracts/test/poc/ForeversContestPoC.t.sol`, 5/5 passed: contract-wallet fee exemption and self-treasury fee lock are the accepted Medium/Low; admin routes are excluded privileged paths.
- Live token `0xA392BB3be681535bd3bAC31B12098745A8c921aA` state matches pinned code; no DEX pair and Ethplorer price false, so the 2% TVL impact gate is unproven.
- VERDICT: no payable finding. Artifact `Documents/forevers-contest-verdict-2026-11-24.md`. Do not submit.

## Hyperbridge fresh EVM surface (HackenProof, 24 Nov 2026)

- Local repo `E:/audit/hyperbridge/hyperbridge/evm`; prior SMT and IntentGateway probes remain verified negatives.
- Added `tests/foundry/HyperbridgeFreshEvmProbe.sol`, 4/4 passed: direct fill without UserOp refused, foreign selection key cannot authorize another session, debitOrder is account-only, inconsistent approved/fee reverts instead of under-counting.
- No unprivileged path found in SolverAccount ERC-4337 validation, select transient slots, or the limit-order budget. Budget omission is explicitly documented as not covered and is the solver's own exposure, not user funds.
- VERDICT: fresh EVM slice is a verified negative. Reopen only on new commits/deployments or if the Rust host side gets a new audit-relevant release. Heavy Rust campaigns should be offloaded.

## Flow EVM Bridge tooling blocker (HackenProof, 24 Nov 2026)

- Flow CLI v2.19.0 at `E:/tools/flow-cli/flow-cli.exe`. The EVM gateway RPC on port 3000 is read-only: `eth_sendTransaction` is absent and `eth_sendRawTransaction` returns -32000 no signing keys. Do not retry `forge create --private-key` against it.
- Working path: Cadence COA transactions. Deposit FLOW with `cadence/transactions/evm/deposit.cdc`, then deploy with `cadence/transactions/evm/deploy.cdc <bytecode-no-0x> <gasLimit> 0.0 --compute-limit 200000`. Gas 3,000,000 failed with error 302 "contract creation code storage out of gas"; 10,000,000 succeeded.
- ExampleERC20 deployed at `0x6302e5A75a51897fa6bf761D9Cf7b0287cA07d1A`, code 1697 bytes, name and supply verified by `cast call`. Onboarded with `onboard_by_evm_address.cdc`.
- A second Cadence signer with its own COA was created and funded (`flow keys generate`, `flow accounts create`, `accounts fund`, `deposit.cdc`); its COA EVM address is `0x02a5f68a0000000000`. Transferring 1e18 ERC20 to it, approving bridge COA `0x02f595...`, and running `bridge_tokens_from_evm.cdc` signed by that second signer succeeded, emitting `IFlowEVMTokenBridge.BridgedTokensFromEVM` with amount 1e18. This is a compliant environment/bridging PoC, NOT a vulnerability finding.
- Gateway can die mid-session; relaunch with the same COA flags. Cadence transactions work at compute-limit 9999; Solidity deploy needs 200000.
- Artifacts under `E:/audit/flow/flow-evm-bridge/poc-evm/`, especially `bridge-from-evm-poc2.log`.

- UFix64 conversion probes on the same emulator: ufix64ToUInt256 round-trips correctly at 18 decimals including UFix64.max, and truncates rather than rounds up at low decimals (1.239 with decimals=2 gives 123). No over-credit path found. A malicious ERC20 reporting decimals()=255 was deployed, onboarded, and bridged; the bridging tx reverted with `error: overflow`. That is token-specific DoS, rejected by the program, not a payable finding. Entitlement/capability paths are role-gated; no unprivileged PoC in a time-boxed pass.
- Admin runtime proof: `set_gas_limit.cdc` signed by the second signer panics with "Could not borrow FlowEVMBridgeConfig Admin reference" while `emulator-account` succeeds and sets gasLimit=300000. `setGasLimit`/`setReadGasLimit` use `access(Gas)`, `setHandlerTargetEVMAddress` uses `access(FlowEVMBridgeHandlerInterfaces.Admin)`, and `registerCrossVMNFT` preconditions require an NFT type, EVMPointer, unblocked/unregistered status, and a valid `auth(FulfillFromEVM) &{NFTFulfillmentMinter}` capability from the same contract address.

## Hyperbridge Rust on Simular Box (24 Nov 2026)

- Box `cb-eb5b8f648241`, repo cloned at commit `e18c70b3` (19 Nov 2026), Rust 1.99.1 available via rustup.
- `cargo test -p pallet-intents-coprocessor` hit free-tier disk limit (20 GB) while compiling regex-automata. Clean with `cargo clean`, then use `CARGO_INCREMENTAL=0 CARGO_PROFILE_DEV_DEBUG=0 CARGO_PROFILE_TEST_DEBUG=0`.
- `cargo check -p ismp` finished in 1m02s and `cargo test -p ismp --lib` passed 3/3 on the box. Larger pallet campaigns need the 8 GB tier or more disk.
- `box_save` failed twice but `box_hibernate` succeeded; `/workspace/hb-rust-20261124` persists. Do not re-run the failed full-pallet job on the free tier.
- RESOLVED via Docker Agentic Platform instead of paying for a Simular tier upgrade. Sandbox `beanstalk-large` (`sbx_001m83r6zjrss81qsqtrdpkdst7`, 8 vCPU/16 GB/30 GB) was started, TTL extended, build-essential/clang/cmake/pkg-config/libssl-dev installed (`cc` was missing), repo cloned at `e18c70b`, and `cargo +1.99.1 test -p pallet-intents-coprocessor` passed 43/43 in 51.24s with incremental and debug disabled. Log `/home/agent/workspace/hb-intents.log`. Sandboxes were stopped afterward. Prefer this Docker route for future Rust campaigns; Simular free disk (20 GB) is the wrong tool.
- BROAD SWEEP: `run_broad.sh` ran five crates sequentially, all RC=0. `pallet-intents-coprocessor` 43 passed, `pallet-ismp` 0 passed/2 ignored, `pallet-messaging-incentives`, `pallet-consensus-incentives`, `pallet-mmr-tree` 0 passed each. No `proptest!` targets or `fuzz/` dirs in these crates and no Echidna in the sandbox, so no ready fuzz campaign exists. Summary `/home/agent/workspace/hb-broad-summary.txt`. Sandbox stopped. This is build/test coverage only, not a no-bug proof.
- NEW FUZZ HARNESS: `E:/audit/hyperbridge/fuzz-intents/` (cargo-fuzz target `params_update`) fuzzes `IntentGatewayParams::update` with `arbitrary`-derived bytes, checking merge correctness, empty-update identity, and determinism. Build fixes: add `[package.metadata] cargo-fuzz = true` and pin `primitive-types = 0.13.1` to match the workspace. Ran on Docker nightly/cargo-fuzz 0.13.2 for 91s: 3,928,521 executions, 43,170 exec/s, 39 new units, cov 214, 0 crash artifacts, 0 panics, RC=0. Negative for that pure function only. Sandbox stopped.
- EXTENDED: harness now has 3 targets (`params_update`, `bid_key`, `encode_body`) and `codec = parity-scale-codec 3.7.5`. Results: bid_key 4,491,601 runs/120s/0 crashes; encode_body 4,596,053 runs/120s/0 crashes (checks discriminator per RequestKind variant); params_update 12,244,429 runs/300s with address plus leak detection/0 crashes; params_update 23,326,304 runs/120s with leak sanitizer/0 leaks. Thread sanitizer is blocked by `mixing -Zsanitizer` ABI mismatch even with a fresh CARGO_TARGET_DIR, so do not retry it without rebuilding the whole sysroot with TSan. Host harness `E:/audit/hyperbridge/fuzz-intents/`.

## SSV Network (Immunefi, fresh scan 25 Nov 2026)

- Two explicit Ethereum proxy targets: `0xafe830b6ee262ba11cce5f32fdcd760ffe6a66e4` and `0xdd9bc35ae942ef0cfa76930954a156b3ff30a4e1`. Guard `E:/audit/scope-programs/ssv-network.md` Active, 2 in scope, 1 out (owner). `--audit` 0 parse errors/0 conflicts; `--explain` authorizes only the two proxies. Module implementations and owner are intelligence only until the program lists them.
- PoC required all severities, KYC at payout, vault program, no reputation gate, local forks only. Critical 10% funds at risk, min $50k, max $250k.
- Repo `ssvlabs/ssv-network` cloned to `E:/audit/ssv-network`, HEAD `27c9d57` (19 Nov 2026) after the program's last update (13 Sep 2026). Commit adds zero-validator vUnits guards in SSVClusters and SSVValidators.
- On-chain proxy storage resolves SSV_CLUSTERS `0x3611d36a...` and SSV_VALIDATORS `0x9122fded...`; their code hashes equal locally compiled HEAD artifacts after metadata stripping, so the fresh guards ARE deployed. Attestation hash differs only by compiler metadata.
- Hardhat compile OK. Targeted guard/removal tests 28/28 pass; all 63 unit files 704/704 pass in ~2m. No payable finding from the fresh diff. PARKED, reopen only on new program scope or new deployment. Artifact `Documents/fresh-scan-dan-ssv-deep-dive-2026-11-25.md`.

## Orca (Immunefi, setup 25 Nov 2026; PARKED 2026-12-05)

- Guard `E:/audit/scope-programs/orca.md` Active with two Solana mainnet program IDs: `StaKE6XNKVVhG8Qu9hDJBqCW3eRe7MDGLz17nJZetLT` (xORCA) and `whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc` (Whirlpools). `--explain` authorizes both; both are executable, BPFLoaderUpgradeable, with ProgramData `7TdF3aLJ...` and `CtXfPzz3...`.
- Repos cloned to `E:/audit/orca/xorca` (`05fe66b`, 22 Jul 2026) and `E:/audit/orca/whirlpools` (`cc683ec`, 12 Oct 2026); both `declare_id!` values match the program page. Post-18-Aug commits include U256 div edge-case fix, partial checkpoint update, and removal of a legacy migration instruction.
- RESOLVED in Docker sandbox `beanstalk-large` with Rust 1.85.1 (avoids ethnum transmute issue): `xorca-staking-program` 4/4 pass and `whirlpool` 691/691 pass in 3.34s. Baseline clean; no payable finding yet. Binary check: mainnet program last deployed slot 457152296 (2026-10-15), ProgramData length 10,485,715 bytes, sha256 c422b22f...; local SBF build at HEAD cc683ec with platform-tools v1.54 produced 1,351,976 bytes, sha256 757feb70... . Byte-level match NOT established. Anchor verification also blocked: no local IDL, and `anchor idl build` fails on anchor-syn 0.32.1 (`proc_macro2::Span::local_file` unavailable); Rust 1.96 attempt timed out at 600s. Do not claim a post-audit PoC against live Whirlpools or ask the operator for on-chain account actions; only ask the program team for the deployed commit/build hash. Reviewed post-18-Aug diffs: U256 div edge cases, legacy migration removal, CheckpointUpdateMode::Partial; the overflow fallback drops unclaimed yield, which is not payable Critical and needs unrealistic growth. Toolchain setup: install `1.85.1`, set `RUSTUP_TOOLCHAIN=1.85.1`, clone `orca-xorca` and `orca-whirlpools` under `/home/agent/workspace`. Sandbox logs `/home/agent/workspace/orca-xorca-test.log` and `orca-whirlpool-test.log`. Artifact `Documents/orca-ssv-lanjutan-2026-11-25.md`.
- Latest state: adaptive-fee zero-liquidity gap Medium proven at instruction level on the deployed dump (LiteSVM); submission kit `E:/audit/orca/submission/ADAPTIVE-GAP-M-01` has REPORT.md, SEND.md, zip and SHA256SUMS verified clean; not submitted. Covered: basic xORCA invariants, checkpoint fuzz, dynamic tick array, swap V2 arithmetic, platform 6-pattern. Deep-vein 5 Dec 2026 closed all three open veins: xORCA multi-user/donation/index NEGATIVE (5 tests, 629 DV); positions bundle/locked/reward NEGATIVE (693 unit tests + 18-check deployed `.so` probe); Token-2022 hook reentrancy NEGATIVE at runtime (`ReentrancyNotAllowed`; E2E blocked on IDL/anchor build); platform 6-pattern clear. Only finding remains the Medium. Fee-on-transfer and metadata `is_mutable` residuals are acknowledged audits (Sec3 2026-08-11 fee config resolved by 2483c19; OtterSec 2024-08-21 is_mutable acknowledged). Full map: `E:/audit/orca/deep-veins/DEEP-HUNT-2026-12-05.md`. Reopen only on a new upgrade.
- RESOLVED with Docker sandbox toolchain: Foundry 1.8.3 + Echidna 2.4.0 + crytic-compile 0.4.2, installed at `/home/agent/workspace/tools/foundry183`, `/home/agent/workspace/tools/echidna`, and `~/.local/bin`. Target the exact file `test/echidna/SSVMigrationEchidna.sol`, not `.`, or crytic-compile reports the contract as missing. Ran 50,000 tests with 4 workers and seq-len 100: 9/9 echidna properties passing, 0 failures, 0 crash reproducers, coverage 16,649 instructions, corpus 13. Combined with 704 unit tests, the post-update surface remains a verified negative. FINAL ECHIDNA COVERAGE: with the same Docker toolchain, all five harnesses now run clean: migration 9/9, accounting 13/13, clusters 24/24, EB proof 3/3, legacy clusters 2/2. Total 51 properties passing across 250,000 calls, 0 failures. Combined with 704 unit tests, every examined post-update SSV surface is a verified negative. Reopen only on a new commit or deployment.

## Optimism / OP Stack (Immunefi, 26-27 Nov 2026)

- Program: 35 assets, max $2,000,042, KYC plus $50 fee, live since Jan 2022. The 26 Nov
  update added 17 addresses and removed 8; the additions are new instances, not new code.
- Verified negative over five sessions: ETHLockbox 2.0.0, OptimismPortal2 6.1.0, dispute
  games (only SuperFaultDisputeGame type 9 live, 0.08 ETH bond), MIPS64 1.10.1 with
  PreimageOracle 1.1.5, the four L1 bridges, and config/admin (SystemConfig 4.3.0,
  SuperchainConfig 2.5.0, PolicyEngineStaking 1.0.0).
- Evidence: 23/23 fork tests pass on a mainnet fork (10 lockbox, 7 portal, 6 bridge;
  unauthorized paths revert under 256-run fuzz each); the earlier portal and lockbox
  failures were wrong expected selectors and a 2.0.0-vs-2.1.0 assumption in the harness,
  fixed and re-run, not protocol findings; op-devstack acceptance test PASS (218.78s);
  twelve native differential fuzz targets PASS, 24.4M execs in the long campaign alone,
  no divergence.
- Only dormant surface is interop: INTEROP flag 0, ETH_LIQUIDITY 0, so the cross-domain
  messenger and super-root paths cannot be exercised yet.
- Artifacts: `C:/Users/TUF-GAMING/Documents/optimism-ethlockbox-recon-2026-11-26.md` and
  `E:/audit/optimism-interop-2026-11-26/` (proof-session1c, bridge-session2,
  config-session3, mips-diff-fuzz, harness/).
- Client-side pass 27 Nov 2026 (op-supernode, op-interop-filter, kona): checksum parity Go
  vs Solidity identical; boundary table (activation, expiry, max uint64, unknown chain,
  encoding widths) run as package tests. One spec divergence: the filter rejects
  same-timestamp messages that spec, supernode and kona accept (strict `<`), delayed
  inclusion only, Low, not payable. Evidence: `client-divergence-session{1,2,3}.md`,
  `client-audit/`.
- Do not re-run the sweep. Re-open only on interop activation, a new implementation
  address, or a scope change.

## RootstockLabs (Immunefi, precheck 27 Nov 2026)

- 18 assets, max $200k, KYC plus PoC required, $50 paid submission ($100 for a
  novice or junior whitehat level), no free mediation. Paid directly by
  RootstockLabs in USDC on ETH; the program disables its total-paid metric, so
  payout history is unverifiable.
- Payout: Smart Contract Critical is 10% of funds affected, cap $100k, floor
  $10k. DLT HSM is 10%/cap $200k/floor $20k, powpeg-node and rskj are
  10%/cap $50k/floor $10k. RIF Token accepts Critical only, fork PoC mandatory.
  Upgradeable or pausable contracts count the first attack only, later ones
  reduced 25% per 150 blocks. "Significant non recoverable funds" means
  >= $100k.
- Huntable slice: 8 Flyover contracts on RSK (PegIn, PegOut,
  CollateralManagement, FlyoverDiscovery, PauseRegistry, Quotes, BtcUtils,
  SignatureValidator) plus RIF Token, all Foundry/EVM. Repo
  `rsksmart/liquidity-bridge-contract`, src/ with legacy/. rskj and powpeg-node
  are Java, PowHSM is C/Ledger, outside this toolchain.
- Funds at rest 27 Nov 2026: PegIn proxy 1.0129 RBTC, CollateralManagement
  0.1202 RBTC, PegOut 0, no ERC-20 in any. At BTC $61.6k that is ~$70k total,
  so 10% lands under the $10k floor and a cap-sized award needs >= $1M at risk
  (~16.2 BTC).
- Competition: the same repo has been on the RootstockLabs HackerOne program
  since 29 Apr 2025 with nearly identical scope text. Verity Labs published a
  formal model of the PegOut quote lifecycle at commit 88a6d1a.
  `contracts/Quotes.sol` and `contracts/LiquidityBridgeContract.sol` are
  declared out of scope while `Quotes` and `SignatureValidator` still appear as
  in-scope assets, so the boundary needs written clarification first.
- Artifact: `E:/audit/rootstock/PRECHECK.md`. PARKED, no code reviewed. Reopen
  only on a new proxy implementation, a post-audit commit in
  liquidity-bridge-contract, or a scope clarification.

## Relay Protocol (self-hosted Pylon form, 28 Nov 2026)

- Program: `docs.relay.link/security/bounties`, no rep gate, KYC plus background
  check, crypto payout, cap $100k, floor $500. Severity S1-S4 x likelihood L1-L3;
  modifiers multiply (x1.5 permanently unrecoverable, x1.25 hard fix or silent,
  x0.75 pausable or high attacker cost, x0.5 bounded sub-pool). Paths requiring a
  privileged role (owner, operator, solver, oracle) are ineligible; admin-only bugs
  cap at S1; Relay Vaults excluded.
- Scope is "protocol and services" with no asset table. Pin findings to first-party
  code plus a deployed address read with `eth_getCode`; the docs commit history dates
  the rules (`gh api repos/relayprotocol/relay-docs/commits?path=security/bounties.mdx`).
- Code: `relayprotocol/relay-settlement` public mirror v0.0.8 (Hub
  `0xDDD361727C22A01EB137880678A20b0BEaE69318`, allocator
  `0xa68dcB6ca9A7bC8cAC147688F1Cbfe68524b38C8`, executor
  `0x946773048565893b6b6051a485c52e32e43cc2fe`, inbox `0x30e6cd00d0f6553884b151c1b1b74fd59369ff41`),
  Relay Chain 537713, RPC `https://rpc.chain.relay.link`. Origin periphery Router 3.2
  `0x0729e2a4716d9f7dd17858d5d504426d228697f7`, ApprovalProxy 3.1
  `0x5567954cd026cebfe486062cb75848e0f1c12e58` (DEC-2400 sweep fix in repo, not deployed).
- Audit coverage: Spearbit and Certora covered the depository, Zellic covered the
  settlement depository, allocator, five payload builders and the oracle. Not in any
  published scope: Hub, Inbox, Executor, FundingPool, PoolDrawResolver, rate limiters,
  ERC20View, and the Hedera/TON/Lighter/XRP/Tron/Atlas/Gateway builders.
- CONFIRMED: Lighter fee drain, S2/L3, expected $5k after the x0.5 fee-buffer modifier.
  `LighterVmPayloadBuilder` returns `withdrawFee = 0` while the signed Transfer carries
  a caller-chosen `usdcFee` (1 USDC standard) that Lighter debits from depository
  account 731033; the allocator skips fee collection on zero and accepts `amount = 0`.
  Live fork at block 7,020,858: `submitWithdrawRequest` succeeds from a zero-balance
  EOA with no signature (request hash `0xdf6bb38e...1814`); dust variant `0x08dc02fe...4458`.
  Draft: `E:/audit/relay/submissions/relay-lighter-fee-drain.md`.
- Ruled out: depository (three audit firms), 11 EVM payload builders (differential
  tests against BIP143, `@ton/core`, `@hashgraph/sdk`, `ripple-binary-codec` and ethers
  all byte-identical), FundingPool/PoolDrawResolver (53 tests), periphery nested-proxy
  reentrancy (VIG-084 / PR #81 known issue; unlisted-token residue documented), SVM
  gateway and router (11 LiteSVM tests; cross-kind replay is blocked only by Circle's
  `used_transfer_spec_hash`, not by Relay, and both legs are allocator-signed), Atlas
  (not registered, `payloadBuilderCounts("atlas") = 0`), dataHash builder/depository
  mismatch (liveness, not fund loss), forwarder shared PDA (documented design).
- Real Circle binary check was in progress at session end: real `.so` dumped (486112 B),
  state 802 B with the attester at offset 148, custody 165 B holding 24M USDC. Finish it
  before claiming amount binding or replay protection.
- Artifacts: `E:/audit/relay/VERIFICATION-2026-11-28.md`, `DEEP-PASS-2-2026-11-28.md`,
  `DEEP-PASS-3-SVM-2026-11-28.md`, `OPEN-LEADS-RESOLVED.md`, `lane1/`.. `lane7/`.

## Practical rule

When a ledger entry shows a verified negative with both negative PoCs and a
dead authority, stop. Re-open only if a NEW deployment, new commit, or new
scope entry appears. Do not re-read the same source looking for a different
answer.
