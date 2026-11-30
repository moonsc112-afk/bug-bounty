# Live-protocol fork harness

Use when the deployed protocol is the target and repo HEAD is not the code that
runs, or when the only way to exercise a money path is a mainnet fork with the
real handlers.

## 1. Build interfaces from the live ABI, not the repo struct

```
curl -s "https://sourcify.dev/server/v2/contract/<chainId>/<addr>?fields=abi"
curl -s "https://sourcify.dev/server/v2/contract/<chainId>/<addr>?fields=compilation"  # name + compilerVersion
```

Struct shapes drift between main and the deployed build. One extra field in the
middle of a tuple (for example `initialCollateralDeltaAmount` as the second
number of an order struct) changes the selector; the call then reverts with
empty data and reads as a permissions bug. Rebuild the tuple from the ABI
components in order, and check the resulting selector against the deployed
bytecode when the call still fails.

Maker/Sky addresses come from the Chainlog contract, not docs:

```
cast call 0xdA0Ab1e0017DEbCd72Be8599041a2aa3bA7e740F 'list()(bytes32[])' --rpc-url <rpc>
cast call <chainlog> 'getAddress(bytes32)(address)' $(cast format-bytes32-string PAS_STATE) --rpc-url <rpc>
```

`cast` needs the bytes32 hex form; passing the ASCII key fails with a parser
error. `list()` is 500+ keys, so filter by decoding each key to ASCII in Python
and match the prefix you need.

## 2. Find the handler by role scan, not by docs

Docs lag redeployments. Enumerate access-control members and probe getters:

```
ROLE=$(cast keccak $(cast abi-encode 'f(string)' 'CONTROLLER'))
cast call <acl> 'getRoleMembers(bytes32,uint256,uint256)(address[])' $ROLE 0 50 --rpc-url <rpc>
```

For each member probe a distinguishing getter (`orderHandler()`, `decreaseOrderExecutor()`,
`eventEmitter()`) and keep the addresses that answer. Two handlers can share one
role; the getter, not the role, tells them apart.

A handler gated on a contract role (error `Unauthorized(handler, "CONTROLLER")`)
is not callable from an EOA even with the keeper role. Prank a real controller
address only if one exists; otherwise record the path as gated instead of
inventing a caller.

## 3. Decode protocol events before trusting a price scale

- `cast 4byte-event <topic0>` returns the canonical signature for a known event.
  Trust it over a signature assembled by hand.
- When assembling from ABI components, watch tuple-array nesting: it is
  `(string,address[])[]`, not `(string,address[][])[]`. A doubled suffix silently
  hashes to the wrong topic0.
- `cast decode-event --sig` needs the `indexed` markers to know the topic count,
  while the hash ignores them. Build the type string once, use it for both.
- Read the price scale from a decoded price event before hardcoding it. GMX v2
  scales by `1e(30 - tokenDecimals)`: WETH 1e12 and USDC 1e24 per USD. Assuming
  1e18 or 1e30 produces panic 0x11 inside pool math that looks like a protocol
  bug.

## 4. Order and position flows (GMX v2)

- `createOrder` rejects liquidation types with `OrderTypeCannotBeCreated(uint256)`.
  Liquidation goes through `LiquidationHandler.executeLiquidation(account, market,
  collateralToken, isLong, oracleParams)`, which is controller-gated.
- `acceptablePrice` direction: long increase `type(uint256).max`, long decrease
  `0`. Reversed values cancel the order silently (executeOrder returns success)
  with `OrderNotFulfillableAtAcceptablePrice(executionPrice, acceptablePrice)`.
- Detect silent cancellations: run `forge test -vvvv`, grep for `OrderCancelled`
  and `reasonBytes`, then `cast 4byte <selector>` to name the reason.
- Collateral is transferred to the order vault before `createOrder`; execution
  fee can be 0 when the protocol's `minExecutionFee` is 0.

## 5. Maker/Sky module wiring

- New ilk: `vat.init(ilk)`, `vat.file(ilk,"line",rad)`, `vat.file(ilk,"dust",wad)`,
  `vat.file(ilk,"spot",...)`, `vat.rely(engine)`, then `jug.init(ilk)`.
  `jug.file(ilk,"rho",...)` on a fresh ilk reverts `Jug/rho-not-updated`; `init`
  is the supported path.
- Simulating Dog confiscation: `vat.grab(ilk, urn, dest, address(0), -lot, 0)`.
  `vat.slip(-lot)` underflows because the urn's gem is already zero.
- Clipper `file` has two overloads: pass an `address` for `vow`, `calc`,
  `spotter`, `dog`, `cuttee`; `uint256` for `buf`, `tail`, `cusp`, `chip`, `tip`,
  `stopped`. There is no `chost` setter; seed vat dust then call `upchost()`.
- A shared engine's ilk is immutable in the constructor, so full integration
  needs a new engine plus its own ilk; the clipper can still be exercised with
  mocks for vat/dog/engine.

## 6. Separate deterministic from live state

A fork suite that asserts an absolute outcome goes red as the chain moves. Split
it:

- Mocked unit harness (mocks for vat, jug, clip, proxy, token) for the
deterministic invariants: healthy vs fully utilized, extreme rates, rounding,
cap behavior.
- Live-fork tests stay tolerant: wrap the action in `try/catch`, assert the
property that holds in both branches (deposit taken, no profit), and log which
branch ran.

A full redeem that fails by two wei against a fully utilized vault is
utilization, not a rounding defect. In a mocked healthy vault the same sequence
succeeds; that contrast is the evidence that the margin, not the math, is the
cause. Report it as a liquidity property, never as a payout bug.

## 7. Toolchain notes

- OpenZeppelin tag follows the project's solc: v5.0.x supports `^0.8.20`, v5.4+
  requires `^0.8.22`. Clone `-b v5.0.2` for a 0.8.21 project.
- A GitHub tarball can contain empty `lib/` submodule directories; clone the
  dependency into `lib/` yourself and point the remapping at the flat path.
- Stack-too-deep in a large fork test: move metrics into state variables or
  extract a small reporter function. `via_ir = true` often does not fix it and
  slows the build.

## 8. Find a live victim from event logs, then pin the fork

When the finding needs a real object (a position, an allocation, a stale
account), discover it from logs instead of guessing addresses.

```bash
# topic0 from the event signature, indexed fields land in topics
cast keccak "AllocationCreated(address,address,bytes32,uint256,uint256)"

# map a timestamp to a block, then scan a window around it
cast find-block <unix_ts> --rpc-url <rpc>
cast logs --json --rpc-url <rpc> --address <contract> \
  --from-block <b-150000> --to-block <b+150000> <topic0> > created.json
```

`--topic0` is not a flag; pass the topic as a positional argument. Indexed
fields are the raw 32-byte topics (`0x` + last 40 hex digits for an address),
the struct fields live in `data` and are decoded as ABI words.

Fan out the state reads instead of one call per candidate:

```bash
cat ids.txt | xargs -P 8 -I{} sh -c \
  'cast call <contract> "getAllocation(address)((...))" {} --rpc-url <rpc>'
```

`cast` prints struct tuples with a bracket annotation on integers
(`1000000000000000000000 [1e21]`); strip everything from ` [`, then split on
`, ` and parse in Python. A public RPC serving `eth_chainId` does not guarantee
a wide `eth_getLogs` range, so shrink the window or batch it when the provider
rejects it.

## 9. Warp to the protocol's own threshold, with a control before it

When the exploit needs a time-gated precondition, the test is stronger as a
three-step sequence on ONE pinned fork:

1. Read the live object and log its committed amounts.
2. Call the permissionless entry point now and assert it reverts, with
   `vm.expectRevert()` and no arguments; this is the control that the gate
   exists and that the payload alone is insufficient.
3. `vm.warp(block.timestamp + <threshold> + 1)`, call again from an unrelated
   `vm.prank` address, and assert the state change.

Quote the warp in the report as a warp, not as a live trigger. The amount of
loss is the object's committed value at the fork block, and the second call
demonstrates that no role is needed once the clock condition holds.

## 10. Verify where the money actually goes on the live contract

The same code can mean "destroyed", "redirected to a treasury", or "paid to
the victim" depending on live config. Read the destination getters and measure
the delta across the call:

```bash
cast call <rewardsManager> "getReclaimAddress(bytes32)(address)" $(cast keccak "STALE_POI")
cast call <rewardsManager> "getDefaultReclaimAddress()(address)"
cast call <token> "totalSupply()(uint256)" --block <pinned>
```

A supply increase during the call proves a mint to a configured address; a flat
supply with a cleared pending fallback proves a drop. Do not read the impact
sentence off a mock comment or off the branch you happened to trace: the mock
may return the pending amount while the deployed contract mints to a fallback
address set by governance. If the destination is set, the finding is
"redirected away from the earner", not "destroyed", and the severity argument
changes with it.

## 11. Foundry inside a JS monorepo with vendored sibling packages

A pnpm/yarn workspace package often imports `@org/<sibling>/...` that exists in
the same checkout under `packages/<sibling>/`. Do not install those from npm:

```text
@org/interfaces/=../interfaces/
@org/horizon/=../horizon/
@org/contracts/=../contracts/
forge-std/=node_modules/forge-std/src/
@openzeppelin/=node_modules/@openzeppelin/
```

- The relative path is from the package directory, so a package at
  `packages/<pkg>` needs exactly ONE `../`, not `../../`. Test the resolution
  with `forge test --list`; a wrong depth surfaces as `File outside of allowed
  directories` naming the sibling.
- Add every sibling to `allow_paths` in the package's `foundry.toml`, otherwise
  solc refuses sources outside the project root and `node_modules`.
- Third-party deps still come from npm, but run the install in a scratch
  directory (`npm init -y && npm install --ignore-scripts <pkgs>`) and copy
  `node_modules/<scope>` in. Installing inside the package fails with
  `EUNSUPPORTEDPROTOCOL ... workspace:*` because the workspace ranges are not
  npm-resolvable.
- `forge-std` is not on npm with a `src/` tree in every case; `git clone --depth 1
  https://github.com/foundry-rs/forge-std node_modules/forge-std` gives the
  layout the remapping expects.
- Run `forge` from the Windows shell on a Windows-visible copy when working on
  this host; the WSL-invoked shim reads defaults instead of the package config
  (see the Windows pitfalls in SKILL.md). Copy the package tree plus its
  siblings to the audit drive, then run there.
