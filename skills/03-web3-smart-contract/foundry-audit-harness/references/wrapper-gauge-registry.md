# Wrapper and gauge registry matrix

Use when auditing a wrapper that stakes position NFTs in gauges and keeps an
`idToGauge` mapping. Read every entry point before deciding what a registry
change, a disabled gauge or a replaced pool gauge actually blocks.

## Validation asymmetry

| Entry point | Registry checked | Gauge used |
|---|---|---|
| `mint(positionId)` | yes, after resolving pool and gauge | gauge returned by the pool, then stored |
| `claimDeferredRewards(gauge)` | yes | gauge argument |
| `claimReward(positionId)` | no | stored `idToGauge[positionId]` |
| `burn(positionId)` | no | stored `idToGauge[positionId]` |
| `emergencyBurn(positionId)` | no | stored `idToGauge[positionId]` |

The table is the general pattern, not a guarantee for every wrapper. Read the
source and record the actual cells before asserting impact.

Consequences to test:

- Disabling a registered gauge blocks new `mint` and `claimDeferredRewards` for
  that gauge, but old positions can still `claimReward`, `burn` and
  `emergencyBurn` through the stored mapping.
- Replacing the pool's gauge, or registering a new gauge for the same pool, does
  not migrate old positions. Old positions keep the old gauge. New mints use the
  new gauge only when the pool itself returns it and the registry agrees.
- A wrong registry target, an unregistered gauge, or a pool that returns
  `address(0)` must fail the mint with the wrapper's validation error and leave
  the position, wrapper balance and `idToGauge` untouched after the revert.
- A deferred claim must touch only the gauge passed to it. It must not move an
  active position's reward from another gauge or from the same gauge.
- Do not assume `claimReward` only pays the position reward. Read the claim path:
  some wrappers call `_claimDeferred(gauge)` inside `_claimReward` before the
  per-position claim, so deferred emissions move to `surplusRecipient` in the
  same transaction and a later `claimDeferredRewards` is a no-op. WHY: attributing
  the surplus-only delta to the later call hides that the reward path already
  swept it, and the report then names the wrong entry point.
- Deferred is swept once per gauge per claim, not permanently consumed: a later
  top-up makes the next claim move a new amount to `surplusRecipient`, while no
  top-up and an exhausted reward balance make the next call a zero-value no-op.
  WHY: a suite that stops after the first claim cannot tell whether the path is
  permanently closed or simply drained, and a later nonzero surplus is then
  misread as a second sweep of the same reward.

## Lifecycle test matrix

Run every row against a real or faithfully mocked gauge:

| Scenario | `mint` | `claimReward` | `claimDeferredRewards` | `burn` / `emergencyBurn` |
|---|---|---|---|---|
| Old position active, old gauge registered | pass | old gauge | old gauge | old gauge |
| Old position active, old gauge disabled | no effect on existing position | old gauge still works | reverts | old gauge still works |
| New position, new gauge registered | new gauge | new gauge | new gauge | new gauge |
| Registry points to wrong pool | reverts | not consulted | not consulted | not consulted |
| Pool returns no gauge | reverts | not consulted | not consulted | not consulted |
| Pool gauge replaced, old position active | new position uses new gauge | old position uses old gauge | gauge argument only | old position uses old gauge |
| Two gauges, active positions in both | each pool's gauge | each stored gauge | only the called gauge | each stored gauge |

Assert the position owner, underlying position manager owner, wrapper balance,
`idToGauge`, and raw token balances after each step. A revert test is incomplete
without checking that the position was not transferred and the mapping stayed
zero.

## Mock parity

Read the real gauge's claim implementation before writing the mock. In
`CLGauge._claimPositions`, an empty token-id array claims only
`deferredEmissions[_account]`; it does not iterate over active positions. A mock
that transfers the gauge's whole reward balance on an empty array invents an
active-reward sweep and turns a harness bug into a false finding. Encode the
empty-array, sentinel and zero-value branches explicitly, then rerun the whole
suite after fixing the mock.

If the mock's deferred branch transfers from a pre-funded balance but the real
gauge mints emissions through the voter, a test with zero gauge balance reverts
in the mock only. Assert that revert with `vm.expectRevert`, check that owner,
surplus and position state are unchanged, and label it a mock limitation in the
report. Do not promote it to a live finding that the claim path is blocked.

When the gauge is replaced in a pool for a test, `vm.etch` a mock pool whose
immutable `gauge()` returns the new gauge at the computed pool address. The old
position's stored mapping must remain unchanged, while a new position resolves
the new gauge through the pool and registry.

## Raw storage checks

Use both the getter and raw storage when the claim is about balances or mapping
state:

- ERC20 mapping slot 0 for `balanceOf`: `keccak256(abi.encode(account, uint256(0)))`
  through `vm.load`. Confirm the token's actual layout first; a different base
  slot invalidates the check.
- ERC721 owner mapping: discover the slot from a known owner, then compare raw
  storage against `ownerOf` for active and burned ids.
- Wrapper `idToGauge`: compare the raw mapping with the getter for every active
  id, and check that a burned id is zero.
- Reward tokens store one aggregate balance per account. There is no per-position
  reward slot in the token or wrapper; do not claim to have checked one. Check
  the aggregate slot plus the gauge's per-position reward state separately.

## Reporting

Keep one row or one test per matrix cell, and record the exact `forge test`
count plus the new gas figure. When the count changes, update the source report,
portfolio copy, README and CV together, rerender the PDF, and verify page count,
overflow, zero em-dashes and zero CJK before delivering. Regenerate the full test
block from the final `forge test` output instead of editing counts or inserting
single pass lines. WHY: batch-added suites leave duplicate, missing or stale-gas
rows that disagree with the actual suite even when the count line is updated.
