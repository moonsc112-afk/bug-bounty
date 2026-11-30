# Maker / Sky (dss) module audit: chainlog, deployed proof, privilege surface

Use when the target is Sky (formerly MakerDAO), a dss-derived deployment, or any program whose scope table lists dozens of registry keys instead of plain contract pairs. Prior verdicts belong in `bounty-target-verdicts`, not here.

## 1. Resolve the deployed address set from the chainlog, not from docs

Docs pages and audit reports name the canonical addresses; the chainlog is the live registry.

```
cast call 0xdA0Ab1e0017DEbCd72Be8599041a2aa3bA7e740F 'list()(bytes32[])' --rpc-url <eth-rpc>
cast format-bytes32-string PAS_STATE          # ASCII name -> bytes32 hex
cast call <chainlog> 'getAddress(bytes32)(address)' <bytes32> --rpc-url <eth-rpc>
```

`cast` rejects the bare ASCII name with a parser error ("expected hex digits"), so always convert with `format-bytes32-string` first. Scan the key list for the module family (`PAS_*`, `PAU_*`, `STUSDS*`, `LOCKSTAKE*`, `MCD_SBEBEAM`) rather than resolving one guessed key.

## 2. Prove each address is the module you think

`GET https://sourcify.dev/server/v2/contract/1/<address>?fields=compilation` returns the verified name and compiler version. A proxy answers `ERC1967Proxy`; read the EIP-1967 slot and verify the implementation separately, because the module name lives on the implementation (`STUSDS` -> proxy, `STUSDS_IMP` -> `StUsds`). A chainlog entry with no verified source is an unverified target, not an absent one.

## 3. Module map and what each one is allowed to move

| Module | Shape | What to attack |
|---|---|---|
| `BeamState` + `Configurator` (PAS) | role registry + rate-limit configurator for cBeams | `roleAuth` bitmask per selector; `callControllerAction` allowlists `keccak256(data)` exactly, so any argument change needs a new allowlist entry |
| `Controller` + `ALMProxy` + `RateLimits` + facets (PAU) | diamond dispatcher, proxy holds funds, facets execute | every fund move is `onlyRole(ALLOCATOR_ROLE)` then `proxy.doCall`; rate limits enforced by helpers in the base `Facet` |
| `StUsds` | sDAI-style vault: `chi` accumulator, shares minted/burned against it | rounding direction, donation immunity, unused-funds check on burn |
| `LockstakeEngine` + `LockstakeUrn` + clipper | per-urn minimal proxy, SKY locked, USDS drawn | fee burn source, liquidation callbacks (`onKick`/`onTake`/`onRemove`), vote-delegate and farm accounting |
| `Splitter` / `Kicker` / `SBEBeam` / `FarmOwner` | surplus flapper + knob facilitator | knob bounds and the farm `rewardsDuration` re-rate path |

## 4. Bound the unprivileged surface before reading deeply

The payout surface is the set of calls an ordinary address can make. Extract it mechanically from the module tree: parse each file for `function` signatures, keep `external`/`public`, drop `view`/`pure`, drop signatures whose modifiers contain a role or auth modifier, then triage what remains.

Expected remainder and how each one closes:

- an `initializer` on an implementation whose constructor calls `_disableInitializers()`;
- a callback that requires `msg.sender == proxy` or `msg.sender == engine`;
- a rate-limit-keyed completion whose key includes `msg.sender` as the counterparty, so an unknown caller hits `maxAmount == 0` and reverts;
- an admin-only setter whose role modifier sits on the internal function it forwards to (an internal call preserves `msg.sender`, so the check still runs).

When the remainder is empty after triage, everything payable is behind ALLOCATOR/ADMIN/CONTROLLER. Record that as a privileged surface and stop reading role-gated modules: most programs exclude attacks that need a privileged address, so more reading cannot produce a payable finding. Say the gate in the coverage line rather than implying the module was clean.

## 5. Invariants worth asserting (cheap, high signal)

- sDAI-style vault: deposit floors shares, withdraw ceils shares burned; `totalAssets` derives from `totalSupply * chi / RAY`, never from `token.balanceOf`, so a direct transfer cannot move the share price; burn checks `Art * rate + due + assets * RAY <= totalSupply * chi`.
- Lock engine: `draw` rounds debt up, `wipe` rounds down, and the engine burns the fee from its own balance while transferring `wad - fee`, so its balance falls by exactly `wad`.
- Facet rate limits: the aggregate limit assumes pegged tokens; unpegged pools must set it to `type(uint256).max` and the code comments say so.

## 6. Pitfalls that cost a pass

- Grepping facets for `triggerRateLimitDecrease` returns almost nothing because the helper lives in the base `Facet` contract. Read the base first or the sweep reads as "no rate limits anywhere".
- A `while (amount > 0)` chunking loop that divides by a live protocol limit spins forever when that limit reads 0. Note it as a defensive gap; it is only reachable from a role-gated entry point unless the limit getter is attacker-influenced.
- Role and key hashes use `keccak256(abi.encode("..."))`; the unencoded hash reads as an empty set (see the main SKILL rule for the member-count check).
- `recoverERC20`-style forwarders that ignore the token's boolean return fail silently on false-returning tokens. That is an observation, not loss of funds, unless a reachable path strands value.
- A program with hundreds of assets is an audit queue, not a single target: sort the asset list by `addedAt`, audit the newest modules first, and treat the mature core (`vat`, `dai`, `pot`) as context.

## 7. Testing: deterministic unit harness first, live fork second

A fork suite against a live vault is flaky by construction: a fully utilized stUSDS returns `insufficient-unused-funds` on some blocks and not others, because the margin is `totalSupply*chi - Art*rate - Due` and only the drip triggered by the test's own deposit changes it. A suite that fails for state reasons reads as a code bug on the next run.

Split it:

- **Deterministic unit harness (mocks).** Deploy the real module behind `ERC1967Proxy` with mock vat/jug/clip/usds/usdsJoin, so utilization (`Art`), rate and `Due` are test inputs. StUsds uses `_disableInitializers()`, so it must go behind a proxy. Pin OpenZeppelin to v5.0.2 for solc 0.8.21; v5.4 requires `^0.8.22` and fails to compile.
- **Live fork tests, tolerant.** Wrap redeem/deposit in `try/catch` and pass on either outcome as long as the invariant holds (deposit recorded, no profit). Log the revert so the artifact says which state was observed.

What the split proved: the 2-wei failure on a full redeem is not a rounding defect, it only appears when `margin == 0`. In a healthy vault the same redeem succeeds. Without the unit harness that observation reads as a real finding.

### LockstakeClipper recipe (real bytecode, mock periphery)

Deploy the clipper from source with mock vat, spotter, dog and engine; the clipper's own state machine is what is under test.

- `file` is overloaded: `file(bytes32,uint256)` for buf/tail/cusp/chip/tip/stopped and `file(bytes32,address)` for spotter/dog/vow/calc/cuttee. Passing `uint256(uint160(addr))` silently selects the numeric overload and reverts `file-unrecognized-param`. There is no `chost` param; call `upchost()`.
- New ilk in the live Jug: `jug.init(ilk)`, never `jug.file(ilk,"rho",…)`. `file("duty")` on an uninitialised ilk reverts `Jug/rho-not-updated`.
- Simulating the Dog's confiscation: `vat.grab(ilk, urn, clipper, address(0), -int256(lot), 0)` from a vat ward. A negative `vat.slip` underflows because `gem` is already 0 after `frob`.
- Wiring: `vat.rely(engine)` and `vat.rely(clipper)` (take calls `vat.slip`), and every buyer must call `vat.hope(clipper)` because the clipper, not the buyer, calls `vat.move`.
- Units: `tab` is rad (`1e45` per USDS), price is ray, so `owe = slice * price` and the lot's USD value is `lot * price`. A tab larger than `lot * price` sells the whole lot; a tab smaller sells `tab / price` and refunds the rest through `onRemove` as lssky minus the penalty `sold * fee / (WAD - fee)`.
- `kick` is `auth`: make the test a ward (it is, as deployer) and call it directly instead of standing up a real Dog.
