# Unverified bytecode: units and collateral checks

When an unverified wrapper or partner contract exposes a counter that looks impossible against a token's total supply (for example `totalLocked()` > `totalSupply()`), do not flag it as an anomaly or a bug until the units and the collateral side are checked.

## Procedure
1. Read both counters in raw wei with `eth_call`.
2. Identify what each is denominated in: the program's receipt/claim token versus the underlying asset. Names like `totalLocked`, `totalReleased`, `totalStaked` are not proof of the same denomination.
3. Call `balanceOf(wrapper)` on the UNDERLYING token, not on the wrapper. If the liability counter equals that balance to the wei, the contract is fully collateralized and the ratio is just two different units (collateral in, receipts out).
4. Check vesting/time gates before reading zero counters as breakage: read `tgeTimestamp()`, cliff/vesting duration and `totalReleased()`. A zero released total inside a cliff is expected.
5. Check who can move funds and whether the source is verified/in-repo. If it is a partner contract with gated admin, scope-check before spending time on deep RE.

## Unverified proxy implementation: public surface before impact

A role holder can be an unverified proxy whose implementation looks alarming in raw bytecode. Do not rate it from selector presence. Extract the dispatch table and probe the candidate entrypoints first.

1. Resolve the implementation from the EIP-1967 slot: `cast storage <proxy> 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc --rpc-url <rpc>`. Fetch the implementation code, not the 40-byte proxy.
2. Extract only selectors that appear in a dispatch comparison. A reliable opcode scan is: walk the runtime bytecode with correct PUSH widths, record every `PUSH4` immediately followed by `EQ`, then dedupe. `cast selectors --resolve <bytecode>` works on small code, but on Windows a large bytecode argument fails with `Argument list too long` (and `cast disassemble` hits the same limit); use `scripts/evm_dispatcher_selectors.py` and keep it as a reusable script.
3. Map each selector to its signature, then call it on the proxy from an arbitrary address with `cast call`. Record the exact revert or return. A token gate such as `TokenNotEnabled(address)` or an authorization revert is a closed path; a successful state-changing call from an arbitrary address is the lead.
4. Test every candidate that moves value or authority, not only `mint`: `burn`, `redeem`, `withdraw`, `set*`, and role management. A `mint(address,uint256)` selector found inside handler code may be an internal call the contract builds for a token, not a public function in the dispatcher.
5. Separate the role-holder class: EOA holders are a key-compromise assumption, not a code bug; proxy holders need this dispatch and probe pass before any claim. The programme's privileged-address clause still controls whether a role-gated path is payable.

## Naming unknown selectors and reading their bodies

When the dispatcher yields selectors that 4byte cannot resolve, map each to its handler and read the calldata shape instead of stopping at "unknown".

1. `cast disassemble <runtime hex>` (works up to roughly 30 KB of hex; above that the Windows argument-length limit applies) and find `PUSH4 <sel>` followed by `EQ`, then `PUSH2 <dest>` and `JUMPI`. That destination is the function entry.
2. At the entry, the `CALLDATASIZE`/`CALLDATALOAD` checks reveal the argument shape: a `PUSH1 0x03 NOT ADD` plus `PUSH2 0x0240 ... SLT` sequence with `CALLDATALOAD` length guards means dynamic `bytes`/`string`, while fixed `PUSH1 0x24` comparisons mean static args. That is how an unknown selector in a 7 KB order contract reads as an order-execution entrypoint before any source exists.
3. Extract every `PUSH4` constant, not only the dispatch pairs, and resolve them. Standard-library selectors appear there too (`transferFrom` 0x23b872dd, `approve` 0x095ea7b3, `balanceOf` 0x70a08231, SafeERC20 errors, the ERC1271 magic value 0x0b135d3f), which tells you what the body calls and whether a signature path exists.
4. 4byte's first hit can be a collision: `owner()` 0x8da5cb5b returns `ideal_warn_timed(uint256,uint128)` and `transferOwnership` returns a nonsense name. Accept a result only when it matches a known interface the contract imports, the argument shape from step 2, or a selector you computed with `cast sig`; otherwise record it as unresolved. Never invent a signature to make a table look complete.

## Rule
Never write an "impossible" accounting ratio into a report as evidence before step 3. Record the exact equality (or the shortfall) instead: equality closes the lead, a shortfall is the actual finding.

## Why
The two numbers live on opposite sides of the contract. A locked/collateral counter can legitimately exceed the issued receipt supply when the bucket is pre-funded or denominated in the underlying. Only a balance comparison settles the unit mismatch.
