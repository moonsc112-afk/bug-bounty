# Live bytecode provenance for target vetting

Use before pinning a repo or declaring a target audit-ready. A program's asset list names a live address; the code that address runs may not be the repo the program advertises.

## 1. Resolve the live asset

- If it is a proxy, read the EIP-1967 implementation slot:
  `cast storage <proxy> 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc --rpc-url <rpc>`
- `cast codesize`, `cast codehash`, `cast call <addr> "version()(uint256)"`, `cast call <addr> "ID()(uint256)"`.
- Query Sourcify v2: `https://sourcify.dev/server/v2/contract/<chainId>/<address>?fields=all`.
  Read `runtimeMatch`, `compilation.name`, `compilerVersion`, `compilerSettings` (optimizer runs, viaIR, evmVersion), and `sources` paths.
- Search the repo tree for the contract name. If it is absent, the implementation belongs to a different codebase; identify the dependency path from the Sourcify sources and vet that repo instead.
- Treat each in-scope asset as its own provenance unit. A repo that supplies the factory or core does not cover a vault or strategy asset; map every in-scope address to its own source and audit coverage before issuing a GO.

## 2. Pin the repo honestly

- `git tag -l`, GitHub `/tags`, `/releases`. If all empty, there is no tag to pin. A CHANGELOG or `package.json` version is not a tag. Write "HEAD <sha>, no tags" and verify the source at that commit.
- Read the program's branch wording literally. When it pays "latest main at submission" and the repo default is `dev`, pin `main`; run `git rev-list --count main..dev` and audit only the paid branch. A docs-canonical deployment can be a `dev` build while the paid artifact is `main`, so compare both before calling a deployment canonical.
- Check the GitHub `license` field and a LICENSE file. A repo with no license is source-available, not open source; do not describe it as licensed.
- Match the build settings to the live artifact: solc version, optimizer runs, viaIR, evmVersion, libraries, metadata. A different optimizer setting means HEAD does not build the live bytecode. Reconstruct from the Sourcify `stdJsonInput` if the repo settings do not match.

## 2a. NEAR provenance (no Sourcify)

- Use JSON-RPC `https://rpc.mainnet.near.org`, `method: query`. `request_type: view_account` with `finality: final` gives `code_hash`; `view_code` returns base64 WASM. Decode it, compute sha256, encode the digest as base58 (Bitcoin alphabet) to get the same form as `code_hash`, and record the matched value plus WASM size and finality.
- NEP-330 contracts expose `contract_source_metadata` through `call_function` with `{}` args. Read `version`, `link` (repo/tree/<commit>) and `build_info` (image, build command, contract path). Call `get_version` too when present.
- Match the on-chain version to `version = "..."` in each candidate branch's `contracts/<name>/Cargo.toml`. Equal version means live lineage; the other branches are undeployed candidates unless a backport is evidenced. Do not infer deployment from branch names or tip dates.
- When the metadata repo is private, fetch all public upstream branches (`git fetch origin '+refs/heads/*:refs/remotes/origin/*'`), make worktrees for the candidates, and audit the matched branch's diff against the old reviewed base.
- A gated repo does not mean source is unavailable. Search GitHub for forks and code-search by a distinctive source filename, then hash every shipped release WASM with `sha256 -> base58` against the live `code_hash`. An exact byte match proves that artifact is the deployed bytecode and makes its source tree a high-confidence proxy. Name the fork as provenance, never as the official in-scope repo.
- A naive `cargo build --release --target wasm32-unknown-unknown` does not reproduce a NEAR release WASM and will not match the hash. Follow the repo's own recipe: crate-type `["cdylib"]` instead of `["cdylib", "rlib"]`, `RUSTFLAGS='-C link-arg=-s'`, and the pinned `rust-toolchain`; then rehash. Restore the manifest after the build. If the recipe build still differs, stop changing toolchains: a shipped release WASM whose hash equals `code_hash` already proves the deployed bytecode, while the checkout is only a high-confidence source proxy. Verify every reachability or fix claim against that WASM by searching its raw bytes for the exact panic/assert strings from the source (for example a closed-entrypoint message), and state source-to-bytecode equivalence as unproven rather than implying the checkout compiled to the live artifact.
- Parse WASM exports from section 7 (LEB128 name length, name bytes, kind byte, index LEB128) to confirm callbacks and spot exports absent from the source proxy. near-plugins macros add `acl_*`, `pa_*`, `up_*`, `contract_source_metadata` and `__contract_abi`; their presence identifies the framework, not the branch.
- Read-only getters (`get_summary`, `get_validators`, `ft_price`) give live funds at risk for the percentage payout formula. Record the RPC, block finality and returned values.
- Treat getter JSON fields as version discriminators only after confirming in source that the field differs between branches. Identical struct fields across branches prove nothing about which one is deployed.

## 3. Scope version labels

- Call `ID()` and `version()` on every in-scope deployment, not just the implementation.
- A scope label "release v1.7.0" can be wrong on-chain: labeled contracts may report 1.6.0 or 1.5.1, and legacy implementations may revert `ID()`. A "production vaults v1.7.0+" class can be empty.
- If the scope defines a class by `ID() >= X`, verify the predicate on-chain. An address that is registered but reports an older version fails the class.

## 4. Enum-valued getters

- Read the enum order from the source. Example: `StrategyType { ATOMIC, ASYNC, CROSSCHAIN }` means `strategyType() == 2` is CROSSCHAIN, not ASYNC.
- If the program says "asynchronous flows only" and the live getter returns CROSSCHAIN, treat scope as UNVERIFIED and ask the program before spending a submission fee.

## 5. Program economics

- Read the live API item, not the page: submission fee or deposit, `kycRequired`, `allowedSeverities`, `totalRewardPot`, `totalFindings`, timeframe.
- A page can show a different findings count than the API; quote the field you used.
- Compare programs before paying: the same codebase can be listed on two platforms with different fees, severity sets, and floors.

## 6. Verdict

- GO only when the live asset resolves to a repo/commit you can build, the scope predicate passes on-chain, and the program pays the impact class. Otherwise NO-GO or UNVERIFIED with the exact missing check.
