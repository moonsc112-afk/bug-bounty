# Slither on Windows with a modern Foundry

Use this when Slither cannot drive the installed `forge` because crytic-compile still calls `forge clean` and `forge build --build-info`. Compile a disposable flattened copy directly with solc instead. This is a static-analysis input, not a replacement for the target build.

## Working method

1. Collect the target Solidity files plus the dependency directories their imports need. Include files from submodules or sibling repos when the checkout is sparse.
2. Build one flattened source in a scratch directory: strip `import` lines and duplicate SPDX lines, drop every per-file `pragma solidity`, and add one header pragma for the version the target uses.
3. Order files by inheritance so a base contract or interface appears before its derived contract. Detect this from `contract|interface X is Y`; topologically sort by that edge.
4. Deduplicate by declared contract, interface, and library name when two dependency copies define the same symbol.
5. Write the flattened file under the Windows C: scratch path, for example `C:/Users/<user>/AppData/Local/hermes/cache/scratch/<name>.sol`. Running from a C: path avoids crytic-compile mangling a non-system drive into an `Unknown file` error.
6. Pass a native `C:/...` path to `--solc`. An MSYS-style `/c/...` path cannot be launched by crytic-compile's subprocess.
7. Run:

```
slither C:/.../scratch/<name>.sol --solc C:/.../solc-0.8.24/solc-0.8.24 --json <out.json>
```

## Pitfalls

- Multiple SPDX lines in one flattened file make solc reject the source; keep one header line only.
- A derived contract before its base fails with `Definition of base has to precede definition of derived contract`; sort by inheritance rather than by filename.
- A legacy dependency pragma such as `^0.6.12` blocks compilation under a 0.8 compiler. Dropping per-file pragmas in the disposable flat copy resolves this without editing the target.
- Slither JSON uses `results.detectors`, not a top-level `detectors` key. Parse that path.
- Classify warnings before reporting: third-party math helpers and intentional proxy delegatecall patterns are not findings on their own.
