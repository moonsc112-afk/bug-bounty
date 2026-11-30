# State handoff and asymmetric sibling validation

Two high-yield classes distilled from a 2026 Solana client bounty (Anza Alpenglow,
B612 writeup of 0xArno's findings) and restated for on-chain code. Both are
structural: they are found by diffing code paths, not by fuzzing inputs.

Read this when a target has upgraded logic (proxy, module swap, feature flag,
migration) or has more than one function enforcing the same invariant.

---

## A. Dead-writer state after a handoff

**Definition.** A state location that at least one live code path still writes,
but that no live code path reads any more (or the reverse: read but never
written since the handoff).

**Typical triggers.** Proxy upgrade where the old implementation's helper is
still reachable; a deprecated instruction kept callable for compatibility; a
feature flag that switches reads but not writes; a migration that copies state
to a new account without revoking write access to the old one.

**Why it pays.** Three impact shapes, in declining order of payout:

1. **Unbounded growth.** The legacy writer appends to a collection whose only
drain path lived in the code that was replaced. Attacker controls the append
rate.
2. **Accounting drift.** The stale value is consumed by a sibling component
(indexer, oracle adapter, liquidation path) that was not part of the upgrade.
3. **Permanent inconsistency.** The new path initialises from state that the
legacy writer keeps mutating, so the initialisation can be re-triggered with
different values.

### Solidity forms

1. Storage slot written by a legacy external function that the new
   implementation no longer reads. Enumerate writers and readers per slot
   *after* the upgrade, not before.
2. Array or mapping appended by a deprecated entrypoint; the new path has one
   cleanup loop that runs only on a path the attacker never takes.
3. `receive`/fallback, or an inherited hook, still writing a variable that the
   new logic derives independently from events.
4. A `selfdestruct`-era cleanup function kept for ABI compatibility that still
   zeroes a field the new logic treats as immutable.

### Anchor / Solana forms

1. Legacy instruction still accepts the same accounts and writes a field the
   new instruction computes from scratch.
2. A `Vec` or `BTreeMap` inside an account that only an old `close` or `drain`
   instruction clears, with the new close path skipping it.
3. Migration instruction that copies state into a new account and leaves the
   old account writable and rent-exempt.

### Procedure

1. Dump the layout: `forge inspect <Contract> storageLayout --json` for EVM,
   `solana account <ADDR> --output json` plus the program's `Account` struct
   for Solana.
2. For each slot or field, grep every writer across the post-upgrade tree:
   assignment, `delete`, inline assembly `sstore`, `Account::try_from` +
   `serialize`, `ZeroCopy` mutation.
3. Grep every reader. A location with writers and zero readers after the
   handoff is a lead.
4. For contracts with an upgrade history, repeat per version: the lead is the
   delta between version N and N+1, not the current code alone.
5. Prove impact before writing anything: growth needs a caller-controlled
   append plus the absent drain; drift needs a named consumer.

### Grep starting points

```bash
# EVM: who still writes this slot name?
grep -rn "<fieldName>\s*=\|delete\s\+<fieldName>" contracts/

# EVM: assembly writes
rg -n "sstore|mstore\(0x00" contracts/

# EVM: upgrade delta, which functions disappeared?
git diff <old-tag> <new-tag> --stat -- contracts/ | sort -t/ -k2

# Anchor: instructions that mutate but no longer read a field
rg -n "\bself\.[a-z_]+\s*=" programs/ | sed 's/:.*self\./ /' | sort -u
```

---

## B. Asymmetric sibling validation (parameter starvation)

**Definition.** Two functions enforce the same invariant, but only one of them
receives the data required to enforce it. The other can only compare an
endpoint and therefore accepts intermediates.

The class-level skill already states the rule "the missing modifier on the
sibling IS the bug". This is the same rule one level deeper: not a missing
modifier, a missing **parameter**.

### Shape

```rust
fn validate_full(proof: &[u8], expected_len: usize, root: &Hash) -> bool {}   // complete
fn validate_short(proof: &[u8], root: &Hash, target: &Hash) -> bool {}        // endpoint only
```

The short verifier walks the proof, lands on the correct root, and never
learns how long the proof was meant to be. A proof truncated at any level still
lands if the attacker chooses the starting node.

### Solidity forms

1. `verify(bytes32[] proof, uint256 index, bytes32 leaf, bytes32 root)` in one
   path vs `verifyShort(bytes32[] proof, bytes32 root)` in its sibling: claim
   vs claimFor, deposit vs mint, airdrop vs refund, withdraw vs emergencyWithdraw.
2. `require(proof.length == EXPECTED)` present in `claim()` and absent from the
   batch `claimMany()` that loops the same helper.
3. Length or index bound checked on `abi.decode` input in one entrypoint, and
   skipped when the same data arrives as raw `calldata` slice elsewhere.
4. Signature verifier that binds `nonce` and `chainId` in one path and only
   `owner` in the recovery helper.

### Rust / Anchor forms

1. Two `Accounts` structs for the same logical operation, one carrying the
   expected count or length, the other not.
2. A Merkle verifier with a `max_depth` argument at one call site and a bare
   `while` loop at another.
3. A repair or rebuild path that validates the resulting root but not the
   depth of the structure it built.

### Procedure

1. List the invariants the protocol claims: proof length, index range, nonce
   freshness, supply conservation, per-user cap, deadline.
2. For each invariant, list every function that touches it.
3. Diff the parameter sets and the `require`/`constraint` lines. Any enforcing
   function that lacks the parameter is a lead.
4. Check reachability. An `internal` short verifier called only after the full
   one is not a lead; an externally reachable one is.
5. Build the differential: same input through both paths, one rejects, the
   other accepts. That test is the finding.

### Grep starting points

```bash
# Every verifier-like function and its parameter list
rg -n "function .*[Vv]erif|function .*[Vv]alidate|fn .*verif|fn .*validate" -A2 contracts/ programs/

# Length checks: which callers have one?
rg -n "proof\.length|expected_len|max_depth|MAX_DEPTH" -B3 -A3

# Sibling pairs by verb
rg -n "function (claim|claimFor|withdraw|emergencyWithdraw|deposit|mint|refund)\b" -A4
```

---

## C. Poisoned reference from partial verification

**Definition.** Variant of B with a persistence step. The partial check accepts
an intermediate value, that value is cached as the canonical reference, and
correct data is rejected against it afterwards.

On-chain shapes: cached Merkle root, checkpoint hash, "last known good" state
root, price reference written on first observation, per-epoch root set from a
value that was never fully validated.

**Detection.** For every cached reference, ask two questions: what validated it
at the moment it was written, and can it be re-validated or overwritten later?
If the answer is "partially" and "no", an attacker who controls the first
observation pins the protocol to a wrong reference.

**Impact bar.** Pin without recovery is a liveness/DoS finding. Pin that changes
which data is accepted is a loss-of-funds finding. Pin that only wastes gas is
not reportable.

---

## Distinguishing from benign patterns

- A writer whose only consumer is an indexer or event subscriber is not
  dead-writer state. Confirm no on-chain reader exists before calling it.
- Documented legacy support with a `deprecated` flag and a guard that no-ops is
  intentional, not a bug.
- A short verifier that is `internal` and only reachable after the full one is
  not a lead.
- A monolith that reads and writes the same slot from one function is normal;
  the class needs a *split* between writer and reader.

## Do not report

- A lead with no impact path: growth no permissionless caller can trigger, or
  drift no component consumes.
- A pattern match with no reachable caller.
- A finding that requires an admin to misconfigure, or that assumes admin malice.
- Dead-writer state whose only effect is extra gas on a path the attacker
  cannot invoke.

## Evidence required before submission

- A differential test: the same input through the full and the short verifier,
  one rejects and the other accepts (class B), or a unit test proving the legacy
  writer still fires after the upgrade (class A).
- For growth: a loop with a caller-controlled append rate plus a demonstration
  that the drain path is unreachable.
- A named commit, tag, or version for the code that contains the pattern, since
  both classes are upgrade-shaped and get fixed silently.

## Source

Distilled from the B612 writeup of 0xArno's findings in the Anza Alpenglow
bounty (Aug 2026). Bug 1 was dead-writer state across the TowerBFT to Alpenglow
handoff: the new vote path stopped reading notices while the old listener kept
appending them. Bug 2 was a Merkle-proof length check present in one repair-reply
validator and absent in its sibling, so a shortened proof was accepted as the
reference and correct data was then rejected.

Reported values (400 SOL and 714 SOL) are the authors' claims. They are
consistent with Anza's published DoS range of 315 to 1,250 SOL but were never
published in an advisory, so treat them as a pricing reference, not as
corroborated fact.
