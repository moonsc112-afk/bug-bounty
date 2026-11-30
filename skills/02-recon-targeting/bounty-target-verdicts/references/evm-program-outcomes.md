# EVM program outcomes (quick lookup)

Read before proposing any of these programs from a fresh scan. Full evidence lives in the artifact
paths; this file records only the state and the reason it closed or narrowed.

## Metric — parked

Artifacts `E:/audit/metric/` (`VERDICT-METRIC.md`, `engagement-status.md`, `findings/`). Three lanes
negative: pool-core invariants, periphery fuzz, and oracle signature/pusher checks on a live fork.
Known issues (SwapMath, liquidity adder, multiplier, stop-loss watermarks, quoter partial fill,
factory caps) are excluded. Do not reopen without new commits.

## Stader for ETH — gated, narrow

Artifacts `E:/audit/stader-poc` and `E:/audit/gates/P0-STADER-2026-11-30.md`. UWM, SPM and ETHx
match the audited commits apart from referral overloads and visibility changes. The only remaining
delta is PermissionlessNodeRegistry: cached non-terminal key counts, SD utility pool path, two-step
reward address. The cache is uninitialized on-chain, so the underflow path is manager-dependent and
ineligible. Ceiling is a High reward, not Critical.

## mETH Protocol — no-go

The latest MixBytes report covers LiquidityBuffer, PositionManager, Pauser and Staking, and the
deployed Staking source matches that audit commit plus one address guard. No post-audit delta.
Gate sheet `E:/audit/gates/P0-METH-2026-11-30.md`.

## Gnosis Chain — no-go

Only the ForeignOmnibridge holds funds; the xDai bridge pair is empty. Effective Critical payout is
about a tenth of the headline cap and the bridge surface is heavily hunted.
Gate sheet `E:/audit/gates/P0-GNOSIS-2026-11-30.md`.

## Lido Lend — watch until market activation

Contracts deployed but the WETH/wstETH market holds no funds; activation is pending governance.
The deployed source matches the audited commits, and the acknowledged Medium findings are
trust-dependent or latent. M-2 and M-8 need a manager-granted instant-activation caller, which none
of the deployed adapters has. Gate the delta only after funds appear.

## Rule

A program that looks new on an aggregator can already be parked from an earlier session. Check this
file, the main register, and `E:/audit/<slug>/` before proposing it or starting work.
