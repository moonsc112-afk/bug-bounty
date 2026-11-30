# Sky PAU (diamond-pau) and AdministeredAgent: program, audits, live surface

Domain note for the Sky Immunefi program. Sky's 254-asset scope is mostly legacy Maker
core; the payable fresh surface is the Spark Liquidity Layer PAU (diamond-pau) and the
AdministeredAgent that drives it.

## What pays

- Critical: 10% of funds directly affected, floor USD 150,000, cap USD 10,000,000. Protocol
  insolvency counts as the amount lenders cannot recover.
- High: capped at USD 100,000, floor USD 5,000, doubles per additional 300 blocks of
  temporary freeze up to the cap. A freeze under 150 blocks is downgraded to Medium.
- Temporary freeze of an already liquidated position: under one week out of scope, one to
  four weeks Medium/Low at Sky's discretion.
- No KYC. USD 50 submission fee. PoC required. Paid in DAI or USDS through the next
  executive spell, adjusted if the stablecoin deviates more than 1% from USD.
- Net attack cost exceeding damage by 50% or more is downgraded to Low. Governance wards,
  subdao proxies and permissioned keepers are fully trusted. The docs treat ALLOCATOR as
  compromisable, so rate-limit containment is the intended payable class.
- Third-party flash loans or price manipulation are in scope only when the loss hits Sky
  participants and could be prevented by changing in-scope MCD contracts.

## Known issues that pre-kill work

MCD_ETH and adapter balances above the joined sum, vote-delegate expiration, Lockstake
(liquidations 2.0, wipe without drip, exit fee under liquidation, yank only in shutdown),
dss-flappers (MEV, SBE slippage, governance-set parameters), endgame-toolkit (Synthetix
StakingRewards bugs). PAU and Spark are NOT on the acknowledged list.

Program rule: the vulnerability must exist in the deployed contract. A GitHub file that is
not live is unpaid even when the source is in scope.

## Audit inventory and the gap

- `diamond-pau/audits/`: v1.0.0 through v1.14.0, Cantina and ChainSecurity on nearly every
  version, plus Certora (v1.8.0, v1.9.0, v1.12.0), Unvariant (v1.11.0, v1.12.0) and Octane
  (v1.12.0). No audit PDF for v1.15.0 or v1.16.0.
- `pau-administered-agent/audits/`: v1.0.0 Cantina and ChainSecurity. Commits after that add
  an ExecutionSucceeded event, the Init library, a factory update and a deploy script.
- `value-registry`: one 199-line contract, no audit folder, no funds. Ward and bud are
  trusted roles and the swap-and-pop bookkeeping is sound, so it is not a payable surface.

## Live deployment map

Source: `sparkdotfi/spark-address-registry` comments name `File.sol@commit (vX.Y.Z)` per
address. Verify each claim on-chain, the comments are a claim, not proof.

- Ethereum: SLL PAU Controller `0x27d6...` and RateLimits at v1.16.0, but `integrations()` is
  EMPTY and the ALM proxy answers `hasRole(CONTROLLER, 0x27d6...)` with false. It cannot move funds;
  `proxy()` is only a pointer. SPUSDC controller `0x4623...` v1.14.0 wires CCTP + ERC4626 and is
  CONTROLLER on proxy `0x8D71...` (idle USDC 0). SPUSDT controller `0x7AF1...` has no code.
- Arbitrum: PAU controller `0x04AC...` v1.14.0 wires only CCTP. SPUSDT controller `0x4004...`
  v1.16.0 wires LayerZero + SparkVault + TransferAsset, but its proxy `0x982e...` role check
  reverts and USDT/USDC balances are zero.
- Base and X Layer: PAU at v1.14.0.

So the code running above the highest audit is NOT governing the SLL proxy. The v1.16 stack on
Ethereum is a staging deployment, and the three 10 Nov scope assets carry no funds.

## Funds and control chain

- SLL PAU Controller `0x27d6e586b81ec506B620D80Dfd59eB810dC1e988` returns `proxy()` =
  `0x1601843c5E9bC251A3272907010AFa41Fa18347E`, the main SLL ALM proxy, but it has zero
  integrations and no CONTROLLER role on that proxy, so the funds are governed by another
  (legacy) controller.
- That proxy held about 425.56M sUSDS and 134.02M PYUSD when checked, so roughly USD 560M
  before sUSDS accrual. It holds positions rather than idle stables, so a curated token list
  sized it faster than Blockscout token-balances, which returned spam entries.
- `ALLOCATOR_ROLE` on the SLL AccessControls `0x113CcAE7b41752A86247da68Aa385d3C9e4b9bfc`
  has exactly one member: `0x6C8d1618e051160445dA2590Bb8E5156d8743eAE`, the SLL
  AdministeredAgent v1.1.0. The agent's own admins, grantors and actors are therefore the
  real trust boundary for the funds.
- The controller's `beacon()` is `0x829dc2b7e94b1954f0764e573f2e0d45afa28199`, not the
  registry's SPARK_BEACON. Each PAU can carry its own beacon, so do not read the version of
  the shared beacon constant as the controller's version.

## Dormant-surface checks

- `Controller.integrations()` is the fastest liveness check: an empty array means no selector
  can dispatch and the controller cannot move funds. `Controller.getDispatch(bytes4)` returns
  `(facet, delegateSelector)`; a zero facet means the facet is deployed but not wired. SLL has
  zero integrations and SPUSDC wires CCTP + ERC4626; both `initiateSwap` and `completeSwap`
  dispatch to zero, so SwapAssetFacet v1.16.0 is dormant.
- `PAUFactory` is permissionless, holds no funds, and its `isController` / `isALMProxy` /
  `isAccessControls` mappings are not read inside the repo. `deployController` accepts
  arbitrary accessControls/proxy/rateLimits, but Controller only stores them, so it grants no
  authority over an existing proxy.
- `AccessControlEnumerable` (v1.16) exposes `getRoleMemberCount` and `getRoleMember`, which is
  how the single-allocator state above was established.

## Fresh surface, ranked

1. Controller v1.16.0 dispatch and rate limits. `_tryIncreaseRateLimit` silently returns when
   the reverse key does not exist, while `triggerRateLimitDecrease` needs `maxAmount > 0`.
   Test whether an initiate/complete pair can leave one direction unreplenished, whether the
   key is shared across two asset pairs, and whether the directional key rename left a
   configured path keyed on the wrong side.
2. AdministeredAgent v1.1.0 as sole allocator. Check actor to grantor to admin escalation,
   the last-admin guard in `removeAdmin`, and whether the factory accepts a zero admin.
3. Arbitrum UniV4 facet v1.16.0. The design assumes a hookless pool, tick limits and nonzero
   maxSlippage; verify each live config, then the pre/post balance rate-limit accounting.
4. PAUFactory create2. Salt is `keccak256(abi.encode(msg.sender, salt))`; look for any
   outside consumer that trusts the `is*` mappings.

## Verdict

PARK (27 Nov 2026). The v1.16 controllers are inert or unwired: SLL has zero integrations and no
proxy role, ARB PAU wires only CCTP, ARB SPUSDT balances are zero. Controller/RateLimits tests
pass 9/9 and the AdministeredAgent suite passes 80/80; the v1.16 delta is enumerable views, a
dormant SwapAssetFacet, PAUFactory create2 and comments in UniV4. Reopen only when a v1.16
controller has non-zero integrations and CONTROLLER on a funded proxy.
