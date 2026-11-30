# CL AMM forks: staked-liquidity reward accounting (Aerodrome/Aero Slipstream class)

Use when a UniV3-fork pool tracks staked liquidity per tick and pays emissions from a gauge
(`rewardGrowthGlobalX128`, `rewardGrowthOutsideX128`, `stakedLiquidityNet`, `getRewardGrowthInside`).

## What to check, in order

1. **Settle-before-stake ordering at every accrual boundary.** The settlement delta is divided by the
   `stakedLiquidity` present at settle time, so a stake applied before the settle dilutes earlier
   accrual and a stake applied after cannot reach it. Verify the order at: in-range `stake`
   (settle, then add the delta), swap crossing (settle before `ticks.cross` applies the nets, once
   per swap via a `hasUpdatedFees` flag), zero-liquidity branch (settle while zero must bank to
   `rollover`, not credit), and the deposit snapshot (taken after the stake, never before).
2. **Out-of-range stake is the quiet case.** A stake whose range does not contain the current tick
   skips settlement but also leaves the in-range `stakedLiquidity` untouched; the position only
   joins the accumulator when a swap crosses its tick, and that crossing settles first. Do not
   report the skip as a capture path until you have traced the crossing.
3. **Emergency-withdraw carve-out.** If an admin switch makes the gauge's settle return 0 without
   pulling emissions while the pool still advances `lastUpdated`, then a same-block emergency
   withdraw plus a fresh stake captures the unpulled delta. Check whether the team already accepted
   it before writing it up.
4. **Staked positions and `tokensOwed`.** The position manager must branch on
   `ownerOf(tokenId) == pool.gauge()` and read the gauge-keyed position while staked, so a staked
   position never accrues `tokensOwed`. Verify deposit pays pre-stake fees before the transfer and
   withdraw re-syncs before unstaking.
5. **Owner-parameter collect overloads.** A `collect(...,address owner)` added for staked positions
   must be gated to the position manager, or anyone can drain the gauge's record.

## The unchecked subtraction is usually not a finding, and the naive harness lies

`reward = mulDiv(insideNow - insideSnapshot, liquidity, Q128)` in solc 0.7.6 wraps silently. The
property that makes it safe is monotonicity of `getRewardGrowthInside` for a position whose ticks
stay initialized (guaranteed while staked, because the gauge holds the NFT).

Measure it with a library-level fuzz harness, not by argument. Two model bugs produce false
positives and each costs an hour if you report before tracing:

- **Teleporting across initialized ticks.** Crossing only the tested position's boundaries while
  letting the price jump over an initialized tick in between makes `inside` collapse (`9e26 -> 0`) or
  wrap to `1.157e77`. The pool's swap loop crosses every initialized tick in order, so that state is
  unreachable. Initialize every tick on the path, including ones owned by other positions.
- **Skipping the tick the price is standing on.** Going down from a tick that is itself initialized
  crosses that tick first: `nextInitializedTickWithinOneWord(tick, spacing, true)` returns the
  current tick. Model states as intervals (`below T0`, `[T0,T1)`, ...), not as "current = tick".

Working harness shape (solc 0.7.6, no forge-std needed, `require` is enough): five initialized ticks,
position `[T0,T3]`, steps = accrue the global OR cross exactly one boundary, assert
`inside >= snapshot` after every step. Three tests (from inside the range, snapshot delta, late
initialization with a non-zero global) at 20k runs each is a few seconds and settles the class.

## Chain-duality check (native asset that is also an ERC20)

Decode the periphery constructor args in the deployment JSONs before theorising:
`nftPositionManagerConstructorArgs` and `swapRouterConstructorArgs` carry the wrapped-native address.
On a chain where the native gas token doubles as an ERC20 (Circle Arc), a zero wrapped-native slot
disables the `pay()` wrap branch entirely and `unwrapWETH9` reverts on the empty returndata of a call
to address 0, so the only live native path is `refundETH()`. That collapses the whole class to the
published dual-balance known issue; check whether the program already lists it before writing.
