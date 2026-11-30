# Aero / dromos-labs metadex (Sherlock 437) — full verdict detail

## Aero / dromos-labs metadex — detail pass 1–2 (superseded by PARKED entry below)

Artifacts for the pass-1/2 detail: `E:/audit/aero/AERO-TRACE.md`. Repo
`dromos-labs/metadex-public` @ `2ce1816`, Foundry, solc 0.8.36, ~44.5k LOC in `V3/src`;
`V3/test` is NOT exported. Genuinely fresh code (versioned public releases, relay released most
recently) but six prior audits. The PARKED entry below is the authoritative verdict; everything in
this section is pre-pass-3 evidence kept only for the individual reasoning trails.

Relay surfaces closed with evidence — do not re-derive:

- **Reward accumulator** (`RelayRewardsLib`, `RelayToken`, `RelayBase.onRelayTokenTransfer`):
  hook settles pre-change balances; PT returns early so only YT settles; new holder accrues
  zero and checkpoints at the current index; `notifyReward` reserves with `ceilDiv` so the
  accounted balance covers merged-delta claims; `removeRewardToken` is gated on `index == 0`,
  which closes the checkpoint-underflow/re-add freeze; `claimSettled` is CEI; `pull`/`sweep`
  bounded to the un-accounted balance.
- **Deposit/exit queue** (`QueueLib`): the `toUint128` share cast cannot overflow at realistic
  magnitudes (needs `supply/backing > 2^128/amount`); `registerExit` takes the WHOLE processed
  record and there is NO withdrawal floor (the config NatSpec says so explicitly; the
  `BelowMinimumWithdrawal` error is dead code), so the "holder can always queue its whole free
  position" boundary holds; destinations above `uint72.max` are refused, not truncated.
- **`AllocationLib.extendLock`**: monotonic, touches no backing/supply/index — the accepted
  permissionless lock refresh moves no value.
- **Caller-ordered overdue admission**: real ordering effect, keeper-controlled by design; not
  a conservation break.
- **Whole-V3 slither (Box)**: 295 contracts / 61 detectors / 8 results, ALL
  `msg-value-in-nonpayable` on delegatecall-reached library functions = false positives.

Pass 2 closed these as well:

- **Entrypoints** (`BaseEntrypoint`, `MultiEntrypoint`): KEEPER-gated, router must be
  registry-approved, `tokenIn != tokenOut`, output measured as the entrypoint's own balance
  delta (router untrusted), approval force-reset to 0, leftover read by balance, and idle
  balance bounded by `balanceOf - accountedBalance` so owed rewards/rake are never spent.
  Target/excluded token sets are mutually exclusive and owner-gated.
- **`RelayIcaModule`**: keeper/leaf-config changes are admin + timelock; `_buildApprovals`
  approves exactly the summed per-token leg amounts (the unlimited allowance only wraps the
  sweep leg and is revoked after the batch); the plan is pinned by Hyperlane's
  `keccak(salt || calls)` commitment.
- **`RelayFactory` / `RelayLeafModuleDeployer`**: CREATE2 not clones (immutable bindings would
  otherwise be shared custody); deploy is permissionless and idempotent; factory salt is
  scoped to `msg.sender`, entrypoints must be bound to the predicted address, clone+initialize
  are atomic, and an inert-clone guard reverts if `principalToken()` is zero afterwards.
- **`RelayGovernanceLib`**: slice reads holder principal, Relay VE weight and total supply all
  at the proposal snapshot; per-(governor, proposal, holder) used-weight ledger with CEI;
  fractional params must be exactly 48 bytes and cannot exceed the remaining slice; the cast
  selector is pinned AND payloads under 4 bytes are rejected. `RelayTape` is fail-open
  observability with no fund custody.
- **Pools** (`Pool.sol`, `StablePool`): fees are transferred OUT to `PoolFees`, so balances are
  fee-free and the `_k(balance) >= _k(reserve)` swap check is tight; balances re-read after the
  fee transfer; burn runs the `KIsZero` threshold and mint the `MINIMUM_K` + `MINIMUM_LIQUIDITY`
  floors; `_updateFor` gives a zero-balance user the current index (no retroactive fees).
  `sync()` has no k check but can only RAISE reserves, so the accepted "k==0 drains for free"
  state is unreachable through it.

Unexplored: `gauges`/`voter`/`vpm` (weight routing and fee claims), `metarouter` (command
decoding and the cross-chain leg), `migration` (Aerodrome/Velodrome), `tokenRegistry`,
`splitter`, `hooks`, `art`, and the leaf-side `RelayLeafModule` claim path.

## Aero / dromos-labs metadex (Sherlock bounty 437, $500k Critical) — PARKED, 4 passes

Artifact: `E:/audit/aero/AERO-TRACE.md`; harnesses under `metadex-public/test/`.
Repo `dromos-labs/metadex-public` @ `2ce1816`, Foundry, solc 0.8.36; V3/src = 44.5k LOC;
`V3/test` is NOT published, so harnesses had to be written from scratch. npm on Windows fails with
`spawn EPERM` on git deps — install registry deps separately and clone the 3 git deps manually.

Do not re-audit these surfaces — each was closed with evidence:

- **Relay core** (queue, rewards, governance, ICA, entrypoints, factory, deployer): reward index
  accounting is solvency-safe (ceil-div accounted balance, pre-change settle, index-gated token
  removal); `_processEntry` share overflow needs an unreachable 3.4e11x backing collapse; there is no
  withdrawal floor by design (an exit takes one deposit whole); `extendLock` moves no accounting;
  the cast selector is pinned with a `<4-byte` guard; clone/deployer races are closed by caller-scoped
  salts, atomic create+initialize, and an inert-clone guard.
- **Pools + voters**: hardened Aerodrome pattern — fees transferred out before the k check, `KIsZero`
  burn guard, `MINIMUM_K` mint guard, `sync` only raises reserves; `withdrawToNFT` conserves weight
  exactly (dust to fee accumulator); `spendableSurplus` is non-decreasing.
- **Metarouter, leaf module, migration, small modules**: transient locker + child-frame allow-revert,
  NFT custody check, bridge-token binding, budget checks, CEI in `Splitter`, hash-bound registry
  review, `LeafVoter` orchestrator/operator gate. All sound.
- **Static**: full-V3 slither = 295 contracts, 61 detectors, 8 results, ALL `msg-value-in-nonpayable`
  on delegatecall library functions from payable entrypoints — false positives.
- **Fuzzing**: two Foundry invariant harnesses (`AeroRewards`, `AeroQueue`) = **409,600 calls**,
  0 violations, with non-vacuous handler counts and sanity tests.

Why parked: six prior audits, every documented invariant held, and the re-survey found no new
fresh-code program (watchlist 534 entries, 0 new launches in 30 days).
