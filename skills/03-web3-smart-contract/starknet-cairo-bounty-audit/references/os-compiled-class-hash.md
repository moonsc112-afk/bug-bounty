# OS compiled-class hash audit notes

Files: `crates/apollo_starknet_os_program/src/cairo/starkware/starknet/core/os/contract_class/blake_compiled_class_hash.cairo` and `compiled_class.cairo`.

## Flow

`compiled_class_hash` hashes the class version, external entry points, L1 handlers, constructors, and the bytecode tree. `bytecode_hash_node` uses hints to choose leaf or internal node. Skipped segments force their first felt to `-1`, which is not a valid Cairo opcode, and leave the rest unconstrained. `validate_compiled_class_facts` checks entry point ordering, asserts the bytecode ends with the `ret` marker plus a builtin-costs pointer, recomputes the hash with `full_contract=FALSE`, and compares it with the fact hash.

## Candidate issues to check

1. `bytecode_hash_internal_node` only range-checks `segment_length` against 2^128, not against the remaining `data_length`. An oversized hint length would underflow the subtraction and advance the pointer past the bytecode.
2. `is_leaf`, `is_leaf_and_loaded`, and `load_segment` come from hints and are tested against `FALSE`; any nonzero value takes the true branch.
3. `validate_entry_points` runs for external functions and L1 handlers but not constructors.
4. `bytecode_length` is used for the end-marker reads before an explicit bounds proof.
5. `guess_compiled_class_facts` takes `n_compiled_class_facts` from `LoadClassesAndBuildBytecodeSegmentStructures`; check whether the OS input constrains that count.

## Hint-layer mitigations

Read the Rust hints before reporting any of the above:

- `IterCurrentSegmentInfo` takes the length from a `BytecodeSegment` built by `create_bytecode_segment_structure`, which slices the real bytecode and asserts `total_len == bytecode.len()`. Issues 1 and 4 are therefore a trust-the-hint-layer gap, not a standalone finding.
- `Felt::from(bool)` means the production hint emits exactly 0 or 1, so issue 2 is not reachable with the real hint processor.

Issue 5 is closed. `load_classes_and_create_bytecode_segment_structures` sets `n_compiled_class_facts` to `hint_processor.compiled_classes.len()`. That map is `StarknetOsInput.compiled_classes`, keyed by class hash. `load_class` in the hint layer and `assert compiled_class_fact.hash = hash` bind the key to the recomputed hash, so a fake class needs a hash collision; omitting a used class makes execution fail and omitting an unused one is harmless. No count check is missing. Move on to `os.cairo` or the transaction/state-diff path.

## Impact framing

A class-hash soundness break can make a malicious class look like a known class, which can be critical. A canonicalization gap in constructor ordering is unlikely to qualify. The bounty pays critical only for direct loss of funds and high only for network shutdown or chain split, so a theory without a runnable OS input is not submission-ready.
