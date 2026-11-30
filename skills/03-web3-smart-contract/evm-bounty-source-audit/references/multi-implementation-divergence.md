# Multi-implementation divergence

Use when one protocol ships the same rule in more than one implementation and the program scopes
several of them: a Go service, a Solidity predeploy, a Rust prover, a client. The bug class is a
verdict mismatch, not a missing check inside one codebase.

## Why this class pays

The on-chain guard is often thin. A predeploy may validate only that a storage slot is warm in the
transaction access list, while the node decides whether that slot belongs there. If the node's
verifier is more permissive than the rule, a message that never existed can be executed; if a builder
is stricter, valid work is blocked.

Stricter component = liveness (transaction excluded, retry later). Permissive verifier = safety
(forged message accepted, payout-grade). Classify the direction before rating a finding.

## Procedure

1. Anchor on the spec text, not on either implementation. Extract the normative sentence per rule
   (timestamp, expiry, activation, dependency membership, chain id) and keep the link.
2. Enumerate the components and their implementing functions; build a rule by component matrix.
3. For each cell, read the exact comparator and boundary: `<` vs `<=`, `>` vs `>=`, equality at the
   window edge, activation plus block time, uint32 and uint64 limits.
4. Byte-compare any binding hash first: field order, field widths, zero padding, chain id width,
   type or version byte. A checksum mismatch between node and contract is the shortest path to a
   forged message, so close it before reading logic.
5. Check the encoding before claiming truncation. A fixed-width access-list entry cannot represent an
   out-of-range log index, so that truncation bug cannot exist by construction; chain ids above u64
   use an extension entry whose padding must be rejected.
6. Write in-package tests that call the unexported predicate on each side from one shared input table.
   The expected column comes from the spec, not from either implementation. Log spec versus actual per
   case so the report carries a matrix, not prose.
7. Confirm the out-of-spec component is reachable in the deployed configuration (flag on, service in
   the path) before rating it.

## Pitfalls

- Layering is not divergence. A builder may be deliberately stricter than the verifier to guarantee
  an access list; check whether the strict rule is documented policy and whether a second
  implementation matches the spec before calling it a bug.
- Check for a comparator service first. A monitor that already replays one component against the other
  means the class is known-ish and low novelty.
- Mocks that re-read state in the failure path need that state seeded. In the OP supernode package,
  invalid-head bookkeeping re-reads the block hash from the mock chain; pass the block ids to
  `newMockChainWithL1(src, l1, srcBlock)` or every invalid case fails with `block hash changed
  (possible reorg)` even though the verdict was right.
- Unexported predicates need an in-package test file; do not export production code just to test it.
- A component may add a rule the spec does not define (a timeout fit for access-list guarantees).
  Separate spec invariants from component policy in the matrix; only the former counts as divergence.

## Output shape

One table: rule, spec sentence, each component verdict, pass or fail, code reference. Attach the test
file paths and the measured campaign numbers so a later session can re-run the exact matrix instead of
re-reading both codebases.
