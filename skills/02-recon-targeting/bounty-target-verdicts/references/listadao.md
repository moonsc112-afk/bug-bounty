# ListaDAO (BNB Chain) — full verdict detail

## ListaDAO (BNB Chain Bug Bounty) — CLOSED 26 Nov 2026, no payable finding

Program: ListaDAO on `https://bugbounty.bnbchain.org/scope-policy?project=1`. BSC only,
92 explicit addresses (about 87 are EIP-1967 proxies), combined ListaDAO + BNB Foundation
payout, P* up to USD 150k. Reports must name an in-scope BSC address, PoC in English via the
platform; no mainnet/public-testnet testing and no AI-generated or bulk reports.

Guard: `E:/audit/listadao/scope-programs/listadao.md` (92 active rules, 0 parse errors,
0 conflicts; `--explain` denies the same address on Ethereum and unlisted BSC addresses).
Repos cloned with full history: `E:/audit/listadao/repos/{lista-v3,moolah,synclub-contracts,lista-new-contracts}`.
Master evidence: `C:/Users/TUF-GAMING/Documents/listadao-final-2026-11-26.md`; vetting and
StableArb notes alongside it; `E:/audit/listadao/recon/` (Sourcify summary, provenance hashes,
bytecode compare, audit-vs-HEAD ledger); `E:/audit/listadao/findings/{oracle-lp,vault-manager,revenue-liquidator,archive-repay,pool-diff,liquidator-whitelist,log-enum,pool-verify}/result.json`.

Ten selected options were worked to completion: static/fork hunts on three clusters, archive RPC
and repay forks, bytecode differential, whitelist enumeration, archival event log enumeration,
EVMole on the unverified executor, and git-history source attribution. No candidate passed all
three gates (unprivileged trigger, not already known, real loss of funds). No submission, no
transaction, and no explorer verification was made.

Do not re-derive these closes without new code, scope, or source:

- Provenance: 8 key implementations compile byte-identically to live runtime after immutable
  and metadata masking (CreditBrokerInterestRelayer, PositionManager, RevenueCollector,
  PublicLiquidator, FixedRateIrm, Liquidator, StableSwapLPCollateral, MoolahVault with its
  pinned library). OracleAdaptor differs only by compiler settings; use its Sourcify source.
- Oracle LP: quote is `min(ResilientOracle spot0, spot1) * virtual_price`; OracleAdaptor has no
  assetMap entry for the four LP collateral proxies. Donation does not move `balances[]`, skew
  costs about USD 28k for a 1.46e-7 quote move, pools were paused, and stale feeds are rejected.
  Fork 8/8 pass. Bailsec SmartProvider Des 2025 Issue_07 and Smart Collateral Sep 2025 Issue_04
  cover the pool-state and reserve-valuation classes.
- Vaults: 25 in-scope MoolahVault proxies share one verified implementation. No new desync;
  WarRoom Bug 1-3 and I01/I02/I03/I06/I07, HashDit Yield Buffer and Relayer Vault Queue Guard,
  MoolahVaultAccount M01 are all published. Zero-deposit fee crystallization and
  `maxDeposit` ignoring `minLoan` are known or DoS-excluded. Fork controls are non-payable.
- Credit/liquidator: real borrows existed (first block 79,277,010, last 101,611,576, posId 2492);
  124 creation, 113 repayment, 109 removal and 7 PositionLiquidate events were decoded from
  archival logs. `repayAll` never coexisted with an open position; upgrade to its implementation
  was block 122,393,305. The supplied wrong repayment topic0 produced a false zero-log history.
  pairWhitelist contains only 1inch AggregationRouterV6 and PancakeSwap V3 SwapRouter, which is
  Bailsec Issue_12's own fix. No unprivileged loss path.
- StableSwapPool: live impl `0xEC090E37436Ae4DF4080437b2667471B15087c57` is unverified and
  matches no one of 21 compiled git blobs. Live 21357 bytes vs HEAD 21400; all 78 selectors
  present but `whenNotPaused` is on `add_liquidity` in repo and on `donate_admin_fees` in live.
  Fork proves the drift, but `remove_liquidity` stays callable so funds are not locked. Provenance
  drift only, not a payable defect. Verification bundle and operator steps are in
  `E:/audit/listadao/findings/pool-verify/verification-bundle/`.
- StableArbExecutor `0x05A8d0B5...` is an EIP-1967 proxy with no public source; EVMole resolved
  43 functions (flashloan, swap, whitelist, pause, AccessControl/UUPS). Withdraw and whitelist
  setters require MANAGER_ROLE from a random EOA. Parked as role-gated.

Re-open only on a new audit, a published scope change, a deployed implementation change, or the
exact source/IPFS metadata for the unverified StableSwapPool implementation.

All 20 previously unverified implementations were attributed 26 Nov 2026 without explorer
verification. 19/20 compile byte-identically to repo source after masking CBOR metadata,
immutable slots and library links; 1/20 (StableSwapPool `0xEC090E37...`, backing four pools)
is ABI-identical but 43 bytes across 19 regions off master and could not be pinned to any
commit. The four SmartProvider instances match commit `5c3e5c8d` (pre-V3Provider), not
master. Residual risk is unattested immutables (MarketFactory 83 slots, CreditBroker 34,
SmartProvider 23 each) plus the StableSwapPool revision. Evidence:
`E:/audit/listadao/findings/unverified-impls/` (README, result.json, chain/code.json,
work/final-detail.json). Re-run after any implementation upgrade.
