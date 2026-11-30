---
name: evm-proxy-liveness-gate
description: Use when a finding needs a live proxy. Prove liveness.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [evm, security, bounty, proxy, liveness]
    related_skills: [evm-bounty-source-audit, finding-validation-gate, bounty-target-verdicts]
---

# EVM proxy liveness gate

## When to Use

- A finding is code-level and needs a live instance before submission.
- An initializer, deployment, or proxy bug is suspected.
- A source file is in scope but the deployed address or chain is unclear.
- You need to prove whether a proxy is initialized or which implementation a proxy uses.

A code-level bug is not a payout until a live instance exists. Before drafting, prove the proxy, the implementation, and the state.

## Rules

- Source in scope is not the same as a deployed instance in scope. A 24-target list can be 4 contracts plus 20 source files. Check the deployed address and chain separately from the file list.
- Deployment-time bugs (unauthenticated `initialize`, front-run of a proxy) are not findings unless a live proxy is uninitialized. An implementation with `_disableInitializers` and no proxy is not live.
- Find the proxy, not the implementation: read the EIP-1967 implementation slot, then query `Upgraded(address)` logs with topic1 equal to the implementation. The log emitter is the proxy.
- A zero EIP-1967 implementation slot on a known proxy means a different proxy pattern, not an immutable contract. Gnosis `EternalStorageProxy` exposes `implementation()` (selector `0x5c60da1b`); call it and continue from that address. WHY: the slot is zero for that pattern, so a slot-only check reads the live proxy as an EOA and drops the target.
- Prove state: `getInitializedVersion()` (0 means uninitialized), `name()`, `symbol()`, `totalSupply()`, `getRoleMemberCount(DEFAULT_ADMIN_ROLE)`. Empty name and supply plus version 0 is the initializer front-run scenario.
- Batch `eth_call` on a family selector such as `MINTER_ROLE()` across all proxy implementations to find the family. Keep batches at 20 calls to avoid 413 payload limits.
- Use the deployer transaction list for created contracts. A core deployer may not deploy the bridge token; check the bridge or OFT deployer separately.
- Scan public chains in order: Ethereum, Scroll, Base, Optimism, Arbitrum, BNB. Use the Blockscout search API per chain. When Cloudflare blocks curl, use the browser same-origin XHR.
- Gated validium or private chains (Cloak behind SIWE/JWT) are the user wallet step. Do not fabricate a state. Give the exact read calls and ask for the result.
- Gate: if there is no live instance and no permissionless factory, kill the finding as a payout. Keep the PoC as a portfolio or hardening note.
- Financial gate: a conditional finding whose realistic payout is below the platform deposit is a park, not a submission.

## Deployed source drift: prove WHICH code is live

An implementation address proves a proxy exists, not that the code you are reading is the code that runs. Diff verified source against the repo HEAD before any finding, and again after any upgrade.

1. Read the impl slot, then fetch `https://<blockscout>/api/v2/smart-contracts/<impl>`. It returns `source_code`, `additional_sources`, `compiler_settings`, `file_path`, `verified_at` and `optimization_runs`.
2. Map `file_path` to the same path in the repo and diff both files. Record hunks and added/removed lines, then classify each delta as guard/event, logic, or feature. WHY: only a logic delta can change exploitability, so the classification decides whether the drift matters at all.
3. Treat `verified_at` as the verification date, not the deployment date. A commit made after it is not live while the proxy still points at that impl. Re-read the impl slot after an announced upgrade instead of assuming.
4. Batch the check across every proxy in the manifest: one JSON-RPC POST with an `eth_getStorageAt` item per proxy (41 in one request works), then one Blockscout fetch per unique impl. Deduplicate first; a dozen proxies often share one impl.
5. Prove the mapping instead of trusting the verifier: recompile the verified source with the exact compiler and settings, then compare `evm.deployedBytecode.object` with `eth_getCode`. OZ UUPS contracts embed the implementation address in an immutable `__self` that the verifier leaves zeroed, so the hex differs only at those slots. Replace every occurrence of the address with zeros on both sides; equality after masking is proof.
6. Report drift as context, not as a finding. `fixed in repo, not deployed` is a known-issue risk at best, and `changed in repo with identical behavior` is nothing.
7. Verified sources are often flattened. Extract the target contract by splitting on `// File ` markers, then diff token streams instead of lines, because a flattened file has a blank line between every line and a line diff reports hundreds of false hunks. HOW: tokenize with `["']...["']|[A-Za-z_$][\w$]*|\d+|\S`, run `difflib.SequenceMatcher`, and print only the non-equal opcodes. A 15-hunk line diff can collapse to two literal changes.
8. When Blockscout returns a bare filename (for example `PoolRouter.sol`) instead of a repo path, map by contract name: grep `contract <Name>` across the repo. If the contract was deleted, record it as removed from the repo with the deletion commit date instead of skipping it silently.
9. Mask every occurrence of the implementation address, not one. OZ UUPS `__self` appears five times in runtime code; masking one leaves four mismatches that look like real differences.
10. Read the audit's file list, not its title. A report branded as a BufferPool audit covered `Staking.sol` and `Pauser.sol` as well, so the delta that looked unaudited was in scope. Before calling any delta post-audit, open the report's scope table, then diff the deployed implementation against BOTH the audit commit and the post-fix commit named in the report's remediation section: a live file that differs from the base commit only by fixes the same report assessed is covered, not fresh. Trust the verified contract name at the address over the scope page's label; a label can name a different contract and send the hunt to the wrong surface. `gitbook`-hosted PDFs return metadata JSON; fetch the `downloadTokens` field and append `?alt=media&token=<token>` to get the actual file.
11. When the program names an audit commit and a deployment commit, prove the deployed tree equals the audited tree by downloading both as tarballs and diffing the source directory: `curl -sL https://codeload.github.com/<org>/<repo>/tar.gz/<sha> | tar xz`, then `diff -rq audit/src deploy/src`. An empty diff means no post-audit delta at source level, regardless of an unverified deployment stage still showing as pending; a non-empty diff is the only defensible fresh surface. This works when a full clone is unavailable and avoids comparing a flattened verified source against a repo tree.

The full recipe, including the batch RPC, Blockscout fetch, token diff, and bytecode proof scripts, is in `references/drift-check-recipe.md`.

## Commands

```bash
cast storage <proxy> 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc --rpc-url <rpc>
cast logs --json --from-block 0 --to-block latest "Upgraded(address)" --rpc-url <rpc>
cast call <proxy> "getInitializedVersion()(uint64)" --rpc-url <rpc>
cast call <impl> "MINTER_ROLE()(bytes32)" --rpc-url <rpc>
cast codehash <addr> --rpc-url <rpc>   # large runtime hash without a shell-argument limit
curl -s '<blockscout>/api/v2/search?q=<name>'
curl -s '<blockscout>/api/v2/smart-contracts/<addr>'
```

Filter `Upgraded` logs in Python: topic0 is `0xbc7cd75a20ee27fd9adebab32041f755214dbc6bffa90cc0225b39da2e5c2d3b`, topic1 is the padded implementation, and `address` is the proxy.

## Pitfalls

- `cast logs "Upgraded(address)" <arg>` may print all logs and fail to apply the indexed argument. Use `--json` and filter topic1 in Python.
- `getInitializedVersion()` is the OpenZeppelin 5 upgradeable function. A non-upgradeable contract reverts, which is useful for filtering a family.
- A first Blockscout search page with no hit is not exhaustion. Follow `next_page_params`.
- A full-range `cast logs` on a busy chain can return 27k+ logs. Save JSON and filter programmatically.
- `mainnet.base.org` can return 429. Use the Blockscout API or another RPC.
- The Cloak address book lists bridge and gateway contracts, not the app token proxy. The app proxy needs the app deployer or the SDK config.
- Do not compare a HEAD build's bytecode to the live bytecode when the source differs. Any source change moves the metadata hash and roughly 86 percent of the hex, so the mismatch says nothing. Bytecode equality is only meaningful for identical source.
- Blockscout can return 500 for an impl that exists. Retry once, then park that contract and state it as not analyzed instead of reporting it identical.
- `cast keccak $(cast code <addr>)` can exceed the shell argument limit on a large runtime and silently return blank. Use `cast codehash <addr> --rpc-url <rpc>` for the runtime hash, then compare the hash or length across probes.
- Same contract, different chains, different versions. Read the impl slot per chain; a fix present on Ethereum can be absent on Polygon or an L2 deployment of the same protocol.
