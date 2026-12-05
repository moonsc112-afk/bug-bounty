# Halmos symbolic execution (light formal verification)

When the ask is "prove it, not just fuzz it" and Certora is unavailable, Halmos is the local Solidity symbolic engine. Use it for the accounting arithmetic and the simple state transitions; keep fuzz and invariants for everything else.

## Setup (verified with Foundry 1.9.0, solc 0.8.25, viaIR)

- Install in WSL Ubuntu with `uv tool install halmos`. A native Windows install fails while compiling the C dependency `safe-pysha3` (needs MSVC Build Tools); WSL needs only gcc. Expect `halmos 0.3.3`.
- Build the project from git-bash on a native Windows path, then run halmos from WSL against the same `out/`. The WSL forge shim can report `Nothing to compile` without writing artifacts.
- Foundry 1.9 artifacts omit the AST by default and Halmos skips every one with `Skipped <file>.json due to parsing failure: KeyError: 'ast'`, ending in `No tests with --match-contract`. Set `ast = true` in `foundry.toml`, rebuild, and confirm with `forge config | grep ast`.

## The deploy problem and the etch workaround

`new Contract()` works for small contracts and mocks, but deploying a ~19 KB runtime contract inside a Halmos test hits `Unsupported cheat code: deployCode(string,bytes)` and `setUp()` fails with `No successful path found in setUp()`. Deploy the exact runtime on local anvil with the same constructor args and etch it:

1. `anvil --port 8546 --timestamp <T>` where `<T>` is the timestamp the test will `vm.warp` to, so timestamp-derived immutables (`dayZero`) match production.
2. `forge create` the dependency, then the contract under test with `--constructor-args`.
3. `cast code <addr>`, strip `0x`, and save plain hex to a file (`stk.code`).
4. In `setUp()`: `vm.warp(T); vm.etch(ADDR, _readCode(".../stk.code"));` where `_readCode` is `vm.ffi(["cat", path])` with a `string[]` argv, and run halmos with `--ffi`. Halmos decodes hex stdout into the bytes value.
5. Seed the storage the contract reads: compute mapping slots with `keccak256(abi.encode(key, slot))` and write with `vm.store`. Keep the harness token in `src/` with a minimal fixed layout (balanceOf slot 0, allowance slot 1) so those slots are stable.

## Running

- `halmos --contract FormalTest --ffi`
- `--match-test <suffix>`: Halmos wraps the argument as `^(check|invariant)_.*<arg>`, so pass `fullUnstake`, never `check_fullUnstakeClears` (which becomes `.*check_...` and matches nothing).
- `--loop N`: loops are unrolled N times and N must cover the concrete iterations of every bounded loop on the path (a day-boundary replay is the usual one). Too small produces a loop-bound warning plus `all paths have been reverted`, which reads as a contract revert but is an unrolling limit.
- `--solver-timeout-assertion 120s` for heavier assertions.
- `--solver bitwuzla` may need `HALMOS_ALLOW_DOWNLOAD=1` on first use.

## When the solver stalls

A path containing 512-bit `Math.mulDiv` with two symbolic operands can exhaust z3 (`solver_output.error='executor has been shutdown'`) and time out Bitwuzla for minutes. Do not keep raising the timeout. Split the claim:

- Keep bytecode-level symbolic proofs for the linear and closed-form paths (fresh-stake weight, full-unstake clearing), which finish in seconds.
- Prove the mulDiv lemma in Z3 over unbounded integers with the exact formulas: `burn = (p*a + s - 1) / s`, `p2 = p - burn`, `s2 = s - a`, constraints `s > 0`, `0 <= p <= 365*s`, `0 < a < s`. Refute each negated claim and require `unsat`. Four such lemmas run in seconds.
- Report two tiers: "proved on bytecode" versus "proved on the arithmetic model, bound to the code by differential tests". A solver timeout is not a proof and must be listed as not completed.

## Exhaustive fallback through the real mulDiv

When even one symbolic operand stalls the solver, keep the surface but drop the symbolism and enumerate. Point the harness at the same `Math.mulDiv(..., Ceil)` call and loop over: every `s` in 1..10, every `p` in 0..365*s, every `a` in 1..s-1; then a boundary grid at scales 1e6, 1e12, 1e18, 1e24, 1e30, 1e36 and `type(uint128).max` with `p` at 0, 1, s-1, s, cap/2, cap-1 and `a` at 1, 2, s/3, s/2, s-1. Each iteration is a real compiled call, so the result binds the formula to the bytecode for the covered values. Roughly 1.5B gas runs in about a second.

- Raise `gas_limit` in `foundry.toml` first. Forge's default per-test cap (2^30) aborts the loop at about 1.07B gas with `EvmError: OutOfGas`, which reads as a failed lemma but is only the gas cap.
- Constrain the Z3 model to the reachable domain: `Position.stake` and `pointsScaled` are `uint128` on chain, so a proof over 128-bit inputs is sufficient even though the contract type is `uint256`. State that bound in the artifact instead of proving over an unreachable `uint256` range.
- A 128-bit symbolic variant can still kill z3 with `executor has been shutdown`; treat a solver crash as resource exhaustion, never as a counterexample.
- Report three separate tiers: bytecode-symbolic paths that passed, exhaustive-through-mulDiv coverage (bounded), and Z3 lemmas over unbounded integers (model). Do not merge the tiers into one "formally verified" claim.

Why this order: a symbolic proof has value only when it runs on the same runtime and constructor config as production. The etch path preserves immutables; the Z3 lemma covers the one operation bit-blasting cannot finish.
