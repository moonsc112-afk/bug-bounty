# Building a Foundry repo inside the sandbox

Use this when auditing a third-party Solidity repo that has npm dependencies and Foundry tests. All commands run through `sbx --cloud exec <id> bash -lc '...'`; export `PATH=$HOME/.foundry/bin:$PATH` in every exec shell.

## Order that works

1. Inventory first (`command -v git curl node npm forge`), check `df -h /`, and run `docker builder prune -f` if the disk is full. A full disk usually means Docker build cache, not repo data.
2. If `forge` is missing, install foundryup with the standard curl installer, then `foundryup`.
3. Clone into `/home/agent/workspace/<repo>` (not `/workspace`). Use `--depth 1` unless history is needed, then `git submodule update --init` for `lib/forge-std`.
4. Do not run `npm install` inside a monorepo root that uses `workspace:` protocol dependencies. Create a scratch dir, `npm init -y`, install only the needed published packages with `npm install --ignore-scripts --legacy-peer-deps <pkgs>`, then copy `node_modules` into the repo's `protocol/node_modules`. WHY: the workspace protocol aborts the whole install even when the needed packages are ordinary published versions. For Foundry-only work the needed set is the Solidity imports; for the repo's Hardhat suite also install everything required by `hardhat.config.js` (`hardhat`, `@nomiclabs/hardhat-waffle`, `@nomiclabs/hardhat-ethers`, `@nomiclabs/hardhat-etherscan`, `hardhat-contract-sizer`, `hardhat-gas-reporter`, `solidity-coverage`, `hardhat-tracer`, `glob`, `forge-std`, `ethers@5`, `chai@4`). WHY: a partial install dies at config load with `MODULE_NOT_FOUND` before any test runs.
5. On Linux, patch case-mismatched imports in the test tree before compiling. For example `contracts/Libraries/` must become `contracts/libraries/` when the real directory is lowercase. Do not fix it with a symlink of the whole directory: duplicate source paths with different case produce duplicate library declarations.
6. `forge test --match-contract X` still compiles every test file. Fix unrelated broken imports first or the target suite never starts.
7. Under newer Foundry, a revert that bubbles through a diamond init can be double-encoded as `Error(string)` wrapping another `Error(string)`. When `vm.expectRevert("msg")` reports "Error != expected error" but the raw data contains a second `08c379a0`, change the expectation to `abi.encodeWithSignature("Error(string)", abi.encodeWithSignature("Error(string)", "msg"))`. WHY: this is a test-harness encoding mismatch, not a contract bug; treating it as a finding wastes a cycle.

## Verification

Save output to a log inside the workspace, then grep the specific fuzz tests by name rather than trusting the suite total. A harness that inherits an existing test contract reruns the parent's tests too, so a high pass count can hide the fact that your fuzz case did not execute.
