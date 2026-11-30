---
name: consensus-divergence-audit
description: "Use when auditing multi-implementation consensus rules."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [audit, consensus, interop, fault-proofs, divergence]
    related_skills: [evm-bounty-source-audit, bounty-target-verdicts]
---

# Consensus divergence audit

When a protocol ships two or more implementations of the same validity rules, the payable bug is a
case one side accepts and the other rejects. The spec is the arbiter; each implementation is a witness.

## When to Use

- A protocol has multiple implementations of one rule set: Go node + Rust prover + Solidity contract,
  or a builder-side filter and a verifier-side supernode.
- A normative spec page states the invariants explicitly.
- Payout depends on an invalid message or claim being accepted, not on a crash or a gas edge.

## Procedure

1. Quote the spec invariant verbatim into a table, operator included (`<=` versus `<`, `==` window
   versus `> window`). The operator is the audit surface; do not paraphrase it.
2. Map every implementation: function name, file:line, and the integer widths it uses. A u32 field in
   one side and a u256 in the other is a divergence candidate before any test runs.
3. Build a boundary corpus from the spec: equality, one below, window exactly at the limit, window
   plus one, activation block, one past activation, max uint64, zero or unknown chain, and any field
   the encoding cannot represent.
4. Write the SAME table as one test per package, using that package's own helpers and mocks. Assert
   the spec expectation, log the actual verdict, and let the test print the divergence.
5. Run all packages. The implementation whose verdicts differ from the spec is the candidate; three
   implementations agreeing name the outlier.
6. Classify direction. Permissive (accepts invalid) is the payable safety class: ask what an
   unprivileged actor can then execute and how much value moves. Strict (rejects valid) is liveness
   only; state it as delayed inclusion, not fund loss.
7. Verify hash or checksum parity byte by byte: field order, field widths, domain or type byte. A
   mismatch here is worse than a boundary off-by-one because it lets one side validate a message the
   other cannot reproduce.
8. Close truncation classes with the encoding, not with tests: a fixed-width field makes values above
   its width unrepresentable, so the class cannot exist on that path.
9. Check the monitor before claiming novelty. If a component already compares the two verdicts, the
   divergence may be known, and a build-time gate can hide it entirely: the strict side rejects the
   input, so the permissive side never sees a job and the comparison never fires.

## Pitfalls

- The code comment is not the spec. A comment can state `init must be strictly before inclusion`
  while the spec says `<=`; cite the spec page, not the comment.
- Static configuration is not a divergence surface. A dependency set passed at construction with no
  setter changes only on restart; record it as a design property and move on.
- Guard the subtraction before testing the max boundary: check ordering (`init <= exec`) first, or the
  expiry subtraction underflows at max uint64 and the test proves nothing.
- Do not stop at one rule. The same pair can agree on expiry and disagree on equality; test the whole
  table before writing a verdict.
- A strict-side divergence is usually not payable. Quantify the delay and the self-healing path before calling it a bug.
- When the strict implementation runs first and prevents the input from reaching the permissive verifier, do not hand-build the verifier input. Gate the strict check behind an env var in a local harness, let the normal builder produce the execution info, run the verifier untouched, and keep a no-bypass control run. WHY: the verifier's acceptance is the finding; a patched strict side is only a fixture generator.
- If the strict side enforces several independent checks, prove each one the permissive side omits. Passing the first divergence does not cover the second; an extra check often hides behind the first rejection.
  calling it a bug.

## Reporting

- Deliver the spec quote, the file:line per implementation, the verdict table, and the impact per
  direction.
- Store the boundary tests next to the audit artifacts, one file per package, so a future session can
  re-run them in place instead of rebuilding the harness.
- `references/op-stack-interop.md` holds the OP Stack interop rule map, checksum packing, access-list
  widths, test commands and known result.
