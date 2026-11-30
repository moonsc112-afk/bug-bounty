---
name: near-bounty-audit
description: Use when auditing NEAR/Rust bounty targets. Verify bytecode.
version: 0.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [BugBounty, NEAR, Rust, SmartContracts]
---

# NEAR / Rust Bounty Audit

Audit NEAR smart contracts (Rust, WASM) against a deployed contract, not against a repo name. The central risk on NEAR is source drift: the public repo can be pre-hack, a fork can be stale, and the live contract can be a custom build with a different version. Prove the code first, then audit reachable entrypoints.

## When to Use

- A bounty scope lists a NEAR contract or a `*.near` account.
- A Rust/near-sdk repo needs a deployed-code check before audit or PoC work.
- A post-hack rebuild is in scope and the public repo may be stale.

## Procedure

1. **Anchor on the deployed account.** Query `view_account` for `code_hash`, then call `get_version` if the contract exposes it. Call `contract_source_metadata` (NEP-330); when present it returns the exact source link, commit hash, and build image (for example `sourcescan/cargo-near:<ver>`), which is stronger than any repo README. Details and commands: `references/deployed-source-recovery.md`.
2. **Recover source that matches the bytecode, not just the repo.** Search GitHub for the repo name, org, and forks. Accept a mirror only when its `releases/*.wasm` hashes (sha256 to base58) to the deployed `code_hash`. A one-commit public copy can be the real deployed source; say in the report that it is an unofficial mirror, not the official scope repo.
3. **Identify the live lineage.** Compare `Cargo.toml` versions and branch tips against the deployed `get_version`. A branch whose version matches is the best proxy; branch names like `fix/<bug>` often reveal the post-hack delta and the intended invariants. Do not assume `main` is live.
4. **Map reachable entrypoints before reading logic.** Grep for panic gates and closed-feature constants (`*_CLOSED_ENTRYPOINT_MSG`, `assert_*_withdraw_only`, `panic_str` in exported methods). Post-hack rebuilds often hard-close the exploited subsystem, making whole modules dead code. Trace every candidate to an exported method that does not panic; drop dead-path findings.
5. **Static audit in this order:** callback ACL (`#[private]`, predecessor vs signer), share/asset rounding and conservation, oracle ingress (staleness, confidence, publish time), liquidation and bad-debt socialization, then access control on new admin modules. Record known audit findings (BlockSec/others) so they are not re-reported.
6. **Exercise the live paths dynamically.** Use `near-workspaces` plus `near-sandbox`; the exact cloud-sandbox setup, ulimit workaround, and fuzz invariants are in `references/near-workspaces-harness.md`. Run the repo's own integration tests first, then add a fuzz test that asserts share conservation and actor isolation.
7. **Only then attempt a mainnet-state fork.** near-sdk stores the whole contract in one `STATE` key, so a partial fork is impossible. Public and archival RPCs reject large contracts with `TOO_LARGE_CONTRACT_STATE`; a full fork needs a paid RPC with raised limits or a self-hosted archival node. Do not burn time on `near-workspaces` spooning for a state above the RPC cap.
8. **For WASM-only targets**, reconstruct behavior from the bytecode: export-set similarity against public releases, embedded source paths in strings, then map storage keys to the functions that read and write them. Do not infer ACL from the near-sdk method prologue; every method shares it. Locate the key string in the WAT data segment, search `i32.const <addr>` references, and walk the reverse call graph to the exported entrypoints. See `references/deployed-source-recovery.md`.

## Pitfalls

- **Do not trust a repo whose version differs from the deployed `get_version`.** The live contract may be a custom build. Verify the release WASM hash before reporting anything from that source.
- **A reproducible-build mismatch is not proof of source drift.** The official build may use an older toolchain, `-C link-arg=-s`, or `cdylib`-only crate type. Check the deployed WASM for the exact strings/functions in question before discarding a source.
- **Closed entrypoints make entire modules unreportable.** A correct fix in dead code is not a finding. Grep the panic gates first, then trace callers; report only reachable state changes.
- **Callback ACL is the classic NEAR critical.** Every cross-contract callback must be `#[private]`; check `predecessor_account_id` against the current account, not the signer, unless the design explicitly wants the signer.
- **`view_state` is capped by total contract size, not by the prefix you request.** A 53MB contract fails even with `prefix_base64` set to `STATE`. The cap applies on public and archival RPCs.
- **NEAR sandbox needs a high file-descriptor limit.** In containers the hard limit is often 4096; `near-sandbox` refuses to start. Start the test from a root shell that raises the hard limit to 65535 first, and point `NEAR_SANDBOX_BIN_PATH` at the downloaded binary.
- **Program exclusions still apply.** Owner/guardian actions and privileged pause/blacklist paths are excluded unless an unprivileged bypass is demonstrated. Do not treat a shared `set_owner` prologue as proof that a blacklist or frozen-list setter is owner-only; near-sdk wrappers all share that prologue. Prove the ACL through the storage-key reader's call graph.

## References

- `references/deployed-source-recovery.md`: RPC queries, base58 code-hash check, mirror validation, WASM/WAT recon.
- `references/near-workspaces-harness.md`: cloud sandbox setup, near-sandbox ulimit fix, integration and fuzz test recipes.
