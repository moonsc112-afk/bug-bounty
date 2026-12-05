# Lido Lend (Immunefi) case study

Compact facts for resuming this engagement. Not a verdict and not a submission.

## Program
- Immunefi `lido-lend`. Max USD 2,000,000. Critical pays 10% of funds directly affected, min USD 20,000, max USD 2,000,000. The USD 2,000,000 is a reward cap, not a minimum TVL. High max USD 100,000. Medium max USD 50,000. No KYC; PoC required and must run against deployed contracts on a fork; payout USDC on Ethereum.
- Source scope: `lidofinance/lend`, `lend-markets`, `lend-irm`, `lend-guardian-daemon`, plus 36 Ethereum addresses from the deployed-contracts page. The bytes32 market id is not an address.
- Guard: `E:/audit/scope-programs/lido-lend.md`. `--explain evm:1:0x026a770badc7126c7252Ef8d407E5b9C56147491` returns authorized true.

## Live deployment
- One market only: the factory emitted a single `MarketComponentsDeployed` and the core emitted one `CreateMarket` event.
- LidoLend proxy `0x026a770badc7126c7252Ef8d407E5b9C56147491`, implementation `0xa40Bd2281F54A2D3845F9535b74D2abD946E1911`.
- Market WETH/wstETH id `0xe4af8961b4e5a779b85d8c461be1007e4b78a7933976e0a5f23121682020de29`; controller `0xCF1B266d320CA9c0d4e13eF2C46465962F040e88`; ERC4626 `0xd8765FA896be3D30A49B9a7d95453E34E2c7A056`.
- Snapshot: supply 1,020.2186 WETH, borrow 103.9004 WETH, collateral 389.7658 wstETH, oracle price 1.250827857586785465 WETH per wstETH, total funds at risk 1,507.7484 WETH. At ETH USD 1,542.11 that is USD 2.325M, so Critical is available.
- Collateral was verified by summing `position(id, borrower)` over the 8 borrowers from the `SupplyCollateral` and `Borrow` logs; the sum equals `wstETH.balanceOf(core)` exactly. The earlier 152.14 wstETH figure came from the wrong address and is wrong; do not restore it.
- Docs said the market was "not activated"; on-chain state proves it is live. Size from market and positions, not from the vault's 24.57 WETH `totalAssets` or from a factory balance.

## Audit alignment
- Cyfrin v2.0: 62 findings, 0 Critical, 0 High, 8 Medium (4 resolved, 4 acknowledged), 27 Low, 21 Informational, 6 Gas.
- Deployment verification matched on-chain bytecode for 14 core and market contracts against 53 audited file checksums at commit `9c0ba345`.
- Repo HEADs vs audited commits: `lend` and `lend-irm` differ only in SECURITY.md; `lend-markets` adds four undeployed oracle files (`CentrifugeNavOracle`, `ChainlinkOracle`, `TrailingAnchorOracleBase`, `UsdyNavOracle`, 745 lines).
- Acknowledged mediums: M-2 collateral activation router bypass, M-4 stale GuardianSignals cache, M-6 settlement queue zero root, M-8 credit/drain instant activation. Treat as prior art for the same root cause.

## Fork delta
Morpho Blue `1478e9c` to LidoLend: `LidoLend.sol` replaces `Morpho.sol`; per-market controller hook (`_hook` to `ILidoLendMarketController.on`), `settle` and `enableSettlement`, controller-bound `createMarket`, transient `_hookInProgress` gate, and changed interfaces/libs.

## Harness
- Repos under `E:/audit/lido-lend`: `lend`, `lend-irm`, `lend-markets`, `morpho-blue`; submodules initialized.
- `forge build` exit 0 in `lend` and `lend-irm`. `lend-markets` needs the nested `lend-irm/lib/lido-lend` submodule initialized over HTTPS, then `forge build --skip 'test/**' --skip 'script/**'` exits 0.
- Lane 1: HooksIntegrationTest 16/16, ReentrancyIntegrationTest 14/14, settle suites 54/54, SettleInvariantTest 4/4 at 256 runs x depth 16. Total 88.
- Lane 2: CollateralActivationLib dust/activating/lock/maturity/seize/inflow, SettlementQueueLib heap/rekey/slice/budget, controller settle gates. 254 tests (activation unit 89, queue 47, scenario 113, activation invariant 2, guardian invariant 3).
- Lane 3: factory role wiring and CREATE2 salts, ERC4626 managed-share accounting and settle/fallback budgets, four post-audit oracles. 463 tests (factory 55, ERC4626 92, oracle unit 305, oracle invariant 11).
- The oracle acceptance fixture's missing `vm.deployCode` artifact is harness noise, not a code failure; run with `--no-match-contract AcceptanceNavOracleTest` for the clean 305/305.
- Live fork probe: `lend-markets/test/fork/LiveMarketProbe.t.sol`, 6/6 at block 26556070 using `--fork-url https://ethereum-rpc.publicnode.com`. Covers state/bindings, queue quote, settle gate for fully liquid supply, unauthorized settle, deposit plus `fallbackExit`, and WETH donation not moving `totalAssets`. A targeted fork suite is the verification; a full `forge build` over the whole audited test tree can exceed 10 minutes and is not a useful gate.

## Closed lanes
- Lane 1: hook ordering pre-book, every reentrancy path, flashLoan during hook, supply cap, settle authorization, queue policy, rounding.
- Lane 2: activation state machine, lock drain, seize order, inflow transient accounting, heap operations, slice math, budget rounding (2M brute-force cases, no violation).
- Lane 3: factory access control and role topology, ERC4626 managed-share donation defense, settle and fallback exit, oracle bounds. Factory M-7 and ERC4626 M-5 are fixed; no sibling variant found.

## Oracle post-audit
Chainlink adapter rejects negative, stale and future answers but does not check `answeredInRound`; the Usdy adapter has no source timestamp. These are hardening notes only: none of the four oracles is attached to a live market, so there is no payable impact. The four files are the only fresh code; audit them again only if a new market activates with them.

## Residual lanes
- M-2/M-6/M-8 remain acknowledged prior art; do not re-report without a different root cause and loss path.
- Instant activation is not active on the live controller: no `InstantActivationSet` events and default callers false, so M-2/M-8 are not reachable today.
- `SettlementQueueLib.sync` removes a borrower when `collateral == 0`. A bad-debt position whose collateral was fully seized therefore leaves the queue, and `_handleSettle` cannot see it through `peekRoot`; the bad-debt gate is blind to it. Early lenders can settle healthy borrowers and exit at oracle value before the loss is socialized. This is a bank-run residual, not proven direct theft, and it has no submission.

## Verdict
P3 lanes 1-3 and the P4 Critical-lens plus live fork probe are verified negative. No candidate, no PoC, no submission. Critical is available at current funds at risk; park only because the lanes are exhausted, never because a USD 2M TVL floor was inferred from a reward cap.

## Reopen conditions
- A new market activates, especially one using any of the four post-audit oracles.
- A new deployment or upgrade changes the audited bytecode.
- A fresh lead appears on a reachable loss path. Do not re-run lanes 1-3 or the live probe without a changed premise.
