---
name: sui-deployed-package-audit
description: Use when auditing deployed Sui Move bytecode without source.
version: 0.2.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Sui, Move, BugBounty, Audit]
---

# Sui Deployed Package Audit

## When to Use

- A Sui bounty scope lists package/object IDs but the source repo is private, missing, or possibly stale.
- An on-chain package has been upgraded and the diff between published versions must be established.

Use when a bounty scope gives Sui object IDs and the source repo is unavailable or may differ from deployment.

## Procedure

1. Do not use `fullnode.mainnet.sui.io` JSON-RPC: public JSON-RPC is deprecated (error -32601). Use `https://graphql.mainnet.sui.io/graphql`.
2. Confirm the object is a package: `object(address: $a) { version previousTransaction { digest } asMovePackage { modules(first: 50, after: $c) { pageInfo { hasNextPage endCursor } nodes { name } } } }`. Page size max is 50; paginate via `endCursor`.
2b. Resolve publish provenance and upgrade authority from the previous transaction: `transaction(digest: $d) { effects { timestamp effectsJson } }`. In `effectsJson.changedObjects`, an `objectType` ending in `::package::UpgradeCap` gives the cap object ID, and `outputOwner` gives its owner. Record the publish timestamp and cap object for every package.
2c. Classify the signer before calling an upgrade authority a multisig: `transaction(digest: $d) { sender { address } signatures { scheme { __typename } signatureBytes } }`. One `Secp256K1Signature` means a single key controls the cap; `MultisigSignature` means a multisig. An address owner alone is not evidence of a multisig.
3. For each module fetch `object(address:$a){ asMovePackage { module(name:$n){ name fileFormatVersion disassembly bytes } } }`. `disassembly` is readable Move bytecode with full control flow; `bytes` is base64 for sha256 diffing. Threadpool 6 workers works; save one `.dis` and `.b64` per module plus a `meta.json` of hashes.
3b. Table contents inside a shared object are child objects: `object(address:<tableId>)` returns null in mainnet GraphQL, and `node(id:)` needs a BCS enum payload. If config is needed, recover it from registration events instead: `events(first:50, filter:{type:"<pkg>::<module>::<Event>"})` and paginate `after`; event structs usually carry the full config fields.
4. If two package IDs are the same lineage (upgrade), the module self-ID inside `disassembly` stays the original package address. Compare module bytes by sha256 to get an exact changed-module list before reading anything.
5. Split disassembly into blocks at column-0 headers ending in `{` and diff per function. Function headers look like `public foo(...)` or `public(friend) foo(...)`, not `public fun`.
6. Compare against published audits: extract the report's finding table (firm, ID, severity, status, file/function, remediation) and map each finding to the deployed module/function. A finding whose guard is present in the disassembly is dead; one whose guard is absent is a candidate, but check whether the program treats public audits as known issues before writing it up. List modules that are entirely new (highest-value surface).
7. Never report a suspected guard gap as a finding until checked against both branches of the function: follow `Branch(n)` targets and verify whether a tail block is shared. A guard that looks missing in an early branch is often applied in a common tail.
8. To execute or fuzz the deployed code, relink the bytecode onto localnet instead of waiting for source. See `references/localnet-relink.md` for self-address zeroing, dependency patching, topological publish, and verification.
9. If the test needs real markets, oracles, or balances, use a `sui-fork` mainnet fork instead of a relinked localnet. A fork replays real state but has no faucet, so plan a funded seed address before relying on it. See the same reference, section "Mainnet fork".

## Pitfalls

- A new package ID in scope may be an upgrade of an older ID: compare module names and hashes, do not assume a fresh codebase.
- A public audit finding is not proof the deployed code is still vulnerable: the report pins a commit while the scope can point at a later deployment. Verify the alleged missing guard in the deployed disassembly before building a report; the deployed code may already contain it.
- Scope pages can list package IDs that differ from the project docs; docs are often stale.
- Bytecode-only review is slow: prioritize new modules and changed functions, and record exact file/line evidence.
- The interface-only repos (function signatures with `abort 0` bodies) are useful for parameter meaning but cannot replace disassembly review.
- Mainnet GraphQL IDs in `node(id:)` are base64 BCS enums; a raw 32-byte object ID does not parse. Prefer the typed `object(address:)` query and events over `node`.
- Localnet transaction history is not a durable index: `sui replay` accepts only mainnet and testnet, and `sui client tx-block` can fail to find an old localnet digest. Read the object's `previousTransaction` or keep the execution response instead of replaying.
- Localnet serves gRPC, not GraphQL: `sui start --with-faucet` exposes gRPC on `:9000` and the faucet on `:9123`, while `--with-graphql` needs a Postgres-backed index. Query localnet objects through `SuiGrpcClient` or the CLI; the mainnet GraphQL recipe in step 1 does not apply to the local harness.
- Relinking: bytecode package references are 64-char left-padded addresses. A 63-char ID such as `42a1...` silently fails to replace and the publish aborts with `PublishErrorNonZeroAddress`; normalize every address with `zfill(64)` before patching.
- Relinking: the `dependencies` array must contain `0x1`, `0x2` and the **transitive** dependency closure, not only direct deps, or publish fails with `PublishUpgradeMissingDependency`.
- An upgraded dependency's original package object can expose stale modules. Query `asMovePackage { packageVersionsAfter }` to find the latest package address before fetching modules; e.g. Pyth Pro v2 (`channel_v2`, `update_v2`) lives at the later package object, not the original ID.
- `transactionBlock` is not a mainnet GraphQL field; use `transaction(digest:)` and read `effects.effectsJson`. Querying the wrong field returns `data: null` and often surfaces as a generic `NoneType` error.
- Do not infer a multisig from an address owner. Resolve `signatures.scheme`: a single `Secp256K1Signature` means one key, while `MultisigSignature` means a multisig.
- A package with no `entry fun` is not uncallable. Move disassembly prints `public foo(...)`, not `public fun`; public functions are callable from programmable transaction blocks when argument types and abilities allow.
- UpgradeCap centralization is usually excluded as a privileged-address or leaked-key impact. Record it as an operational risk, not a paid finding, unless the program rules explicitly cover it.
- Governance modules need a fund-sink role map, not only an upgrade-cap check. For every field that names a recipient (treasury, fee sink, revenue collector), find the weakest role that can rewrite it and compare it with the role required by every other irreversible action. A treasury setter gated only by a parameter-modifier role, while unpause, upgrade approval and role transfer need the super-admin role, is a privilege escalation: the weaker role can redirect revenue after the timelock. Check the live role holders and the program's trusted-role clause before pricing it; if all privileged roles are trusted, record it as a verified negative, not a submission. WHY: an audit can fix the sink to pay the treasury instead of the caller without fixing who may set the treasury.

## Verification

- [ ] Module count from GraphQL matches the scope's package.
- [ ] Every package has its publish timestamp, UpgradeCap object ID, owner, and signer scheme recorded.
- [ ] Any timelock or CapStore upgrade path is checked against the actual caps before calling the authority decentralized.
- [ ] meta.json has a sha256 for every module.
- [ ] Changed-module list derived from hashes, not by eyeballing disassembly.
- [ ] Any candidate issue cross-checked against all branches before writing it up.
- [ ] If relinked, every localnet package ID is recorded and one public function call succeeds.
- [ ] If forked, the seed address shows a nonzero balance on the fork and one protocol read or call succeeds before any PoC is written.
