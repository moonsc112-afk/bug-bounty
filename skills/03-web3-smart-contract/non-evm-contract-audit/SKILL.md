---
name: non-evm-contract-audit
description: "Use when auditing Stellar or IOTA Move contracts."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [BugBounty, Stellar, Soroban, IOTA, Audit]
---

# Non-EVM contract audit: Stellar Soroban and IOTA Move

## When to use
A bounty scope lists contracts on Stellar (`C...` Strkey) or IOTA Move (32-byte object or package IDs), or the EVM scope guard rejects an asset because it is not `evm:<chain>:<address>`. For Solana, Sui, Starknet and Cairo use their dedicated skills.

## Always-on rules
- An explorer URL returning HTTP 200 is not evidence. Verify ledger state through the chain's RPC: Soroban `getLedgerEntries`, IOTA GraphQL `object`.
- Read the contract instance first. The executable type separates a WASM contract from a native asset (Stellar SAC). Then read instance storage for the wiring: endpoint, owner, token, admin.
- A scope ID can be a package, not a state object. Enumerate the created or shared objects before claiming a logic test. Package-only verification is a wiring check, not an audit.
- Record the exact unblock when a toolchain is missing (Soroban CLI for view calls, IOTA Move CLI for object enumeration). Never present package existence as tested logic.
- Non-EVM impact caps differ from the EVM cap (often USD 1M). Do not price a non-EVM finding on the EVM cap.
- Keep the same gate discipline as EVM: attacker-controlled trigger, no admin assumption, concrete loss. An owner-only mint or upgrade is a trust note, not an unprivileged finding.

## Stellar / Soroban
Full procedure, decode rules and pitfalls: `references/soroban.md`. ABI extraction from the WASM, view-call simulation, and OneSig signer views: same reference. One-shot instance reader: `scripts/soroban_instance.py`.

## IOTA Move
GraphQL object-versus-package check and module enumeration, plus CLI install, object/dynamic-field state reads and module disassembly: `references/iota-move.md`.

## References
- `references/soroban.md`: ledger-key construction, LedgerEntryData decode, executable types, instance storage, SAC admin, OneSig owner, WASM ABI, view simulation.
- `references/iota-move.md`: GraphQL object query, package detection, module listing, CLI state reads, rate-limiter disassembly, open gaps.
- `scripts/soroban_instance.py`: print executable and instance storage for one or more `C...` contracts.
