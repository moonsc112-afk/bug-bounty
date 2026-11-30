# OS core and state-diff audit

Files: `os.cairo`, `execution/execute_transactions.cairo`, `execution/execute_transactions_inner.cairo`, `state/state.cairo`.

## os.cairo

- `main` reserves one range-check cell, runs all blocks, validates compiled class facts, serializes output, then relocates transaction range checks after the OS range checks.
- The closing checks are `assert_not_equal(initial_range_check_ptr, range_check_ptr)` and `assert [initial_range_check_ptr] = range_check_ptr - reserved_range_checks_end`. A backward transaction pointer makes the subtraction a large field element and fails the range check; a pointer that did not advance fails the not-equal check. This self-validation is the core soundness argument for the split.
- `n_blocks` comes from a hint. A malicious prover can set it to zero or a huge value, but the serialized output must still match the batch being proven. Treat a mismatch as verifier rejection, not an OS bug.
- `should_allocate_aliases` returns `TRUE` in the sequencer OS, so the alias branch cannot be skipped by a hint.
- `get_os_global_context` binds both OS modes: when the public-keys hash differs from the default it recomputes the config hash with the default keys and uses that as `virtual_os_config_hash`, otherwise the two are equal. Do not chase a "config hash not bound to the proof" theory without reading this branch.

## execute_transactions

- `tx_type` comes from `LoadNextTx`. Known types branch to their handlers; anything else is asserted to be `DECLARE`. The declare handler still loads and validates the transaction, so a forged type is not a bypass.
- Transactions use a separate range-check pointer. The OS pointer cannot be moved by contract code, and the final relocation binds the two segments.
- SHA256 and SHA512 segments are finalized after execution, and RC96 holes are filled. No unchecked pointer arithmetic found here.

## state.cairo

- State changes are squashed, aliases allocated, commitments computed for contract state and class trees, and the global root derived from both.
- The alias branch asserts the alias contract storage entry and appends it to the squashed dict, then re-squashes to sort. The comment assumes no transaction can access the alias contract storage; the Patricia update enforces that assumption.
- No unchecked class hash or nonce write found in this file. Heavy validation lives in `state/commitment.cairo`, `state/squash.cairo`, and the Patricia code.

## Syscall guards around `__execute__`

Three syscall implementations share `EXECUTE_ENTRY_POINT_SELECTOR`, and only two
of them are meant to reject or require it. Read all three before claiming a
bypass:

- `execute_call_contract` rejects `request.selector == EXECUTE_ENTRY_POINT_SELECTOR`
  and writes a failure response (not a revert), so a contract cannot reach an
  account's `__execute__` through `call_contract`.
- `execute_library_call` carries no such guard, and that is correct: it keeps
  `contract_address` equal to the caller's own address, so `__execute__` code
  runs against the caller's own storage rather than a victim's.
- `execute_meta_tx_v0` REQUIRES the selector, because its purpose is invoking an
  account's `__execute__` with a replaced signature and caller = OS (address 0).
  A finding here needs a target account whose `__execute__` does not verify a
  signature over the tx hash; absent such an account class on mainnet it stays a
  hypothesis, and its PoC has to run the OS.

The struct fields differ per path, which is the trap: the deprecated syscalls
request exposes `function_selector`, the newer request struct exposes `selector`.
A guard comparing the wrong member still compiles and silently stops guarding.
Open the struct the syscall actually casts, not a sibling file's usage. The
deprecated path carried exactly this defect until a fix commit changed
`request.selector` to `request.function_selector`.

Check a guard's fix date against the program start date. A guard repaired at the
pinned ref before the program opened is not claimable however real it was; record
commit and date in the report and close it instead of building a PoC.

## Entry point and class loading

- `select_execute_entry_point_func` uses the `CheckIsDeprecated` hint to pick the Cairo 0 or Cairo 1 path. Both branches validate the class hash: `find_element` in `deprecated_compiled_class_facts`, or `dict_read(contract_class_changes, class_hash)` followed by `find_element` in `compiled_class_facts`. A wrong branch guess fails the proof.
- A missing class hash in `execute_entry_point` returns 0 from `dict_read`; `find_element` then searches for key 0 and raises if absent. The lookup is the safety net against executing an undeclared class.
- `find_element` raises when the key is absent and checks the index against `n_elms`, so a missing compiled class fact is an abort, not an out-of-bounds read.
- Calldata is range-checked against `SIERRA_ARRAY_LEN_BOUND`, gas against `ENTRY_POINT_INITIAL_BUDGET`, and builtin pointers are reconstructed from return values rather than a hint. `compiled_class_facts` are validated after execution by recomputing the BLAKE compiled class hash.

## replace_class divergence

`blockifier::syscalls::syscall_base::replace_class` enforces two rules:

```
let compiled_class = self.state.get_compiled_class(class_hash)?;
if !is_cairo1(&compiled_class) {
    return Err(SyscallExecutionError::ForbiddenClassReplacement { class_hash });
}
```

The OS `execute_replace_class` enforces neither. The undeclared case is blocked later because no compiled class fact exists. The declared-Cairo-0 case reaches `deprecated_execute_entry_point` when the class hash is in the deprecated facts. Both variants are confirmed by flow tests: the OS accepts `ClassHash(0x1234)` and a declared Cairo 0 class, while the unmodified blockifier control rejects them with `Class with hash ... is not declared` and `Cannot replace V1 class hash with V0 class hash`. Treat this as a state-transition divergence, not a loss-of-funds path.

## OS-level replace_class PoC via flow tests

Do not hand-build `CentralTransactionExecutionInfo` / `OsBlockInput` first. The existing flow-test crate can produce the execution info if the rejecting layer is the one you gate.

1. Add a test to `crates/starknet_os_flow_tests/src/tests.rs` that creates a Cairo 1 test contract, invokes `test_replace_class(Felt::from(0x1234))`, runs `build_and_run()`, and asserts the decompressed state diff has `address_to_class_hash[contract] == ClassHash(0x1234)`.
2. Patch `blockifier::syscalls::syscall_base::replace_class` so the declared/`is_cairo1` checks are skipped only when `SNOS_ALLOW_UNDECLARED_REPLACE` is set. Leave `execute_replace_class` and every Cairo OS file untouched.
3. Run with the env var. A passing run prints a state diff containing `ClassHash(0x1234)` and `class_hash_to_compiled_class_hash: {}`.
4. Run the same binary with the env var unset. Blockifier must fail with `Class with hash ... is not declared`; that control run proves the divergence is in the OS rule, not the test setup.

The PoC is research-grade: the patched blockifier only manufactures the execution info a malicious sequencer could supply. It proves the OS accepts the transition, not that an unprivileged user can trigger it. Do not call it loss-of-funds without a victim contract that exposes an unchecked `replace_class`.

Build prerequisites for the flow-test crate: `sudo apt-get install -y libclang-dev pkg-config libssl-dev`, `LIBCLANG_PATH=/usr/lib/llvm-18/lib`, and the repo `sequencer_venv` on PATH so `cairo-compile` exists. A debug build of the crate needs roughly 10 GB of target space; check `df -h` and remove multi-GB logs under `/workspace` before starting.

## On-chain upgrade index for replace_class impact

When the OS divergence needs a real victim, index upgrade events before reading source:

1. Compute the event selector as `starknet_keccak("Upgraded") & (2^250 - 1)`. For `Upgraded` it is `0x2db340e6c609371026731f47050d3976552c89b4fbb012941663841c59d1af3`.
2. Query a recent block range with `starknet_getEvents` and filter `keys: [[<selector>]]`, `chunk_size: 1000`. Paginate with `continuation_token`; a public node may return the whole range in one page. One million mainnet blocks produced a few hundred events, so this is cheap.
3. Batch `starknet_getClassHashAt` 50 addresses per JSON-RPC batch, then fetch only the unique class hashes with `starknet_getClass`. Do not call `starknet_getClassAt` for every address; the Sierra payload is large and the batch becomes slow.
4. `starknet_getClass` returns `abi` as a JSON string, not a list. `json.loads` it before walking for names, otherwise every class looks like it has no functions.
5. ABI names such as `upgrade`, `upgrade_to`, `owner`, `admin`, and `getImplementationHash` only describe surface. Confirm the wrapper with source, or Starkscan's Contract > Code > Control panel, before calling it public. An owner or admin surface is not proof of gating, and its absence is not proof of a missing check.
6. Event-only indexing misses upgrades that never emit `Upgraded`. Scan `starknet_getStateUpdate` for the block range and collect `state_diff.replaced_classes`; this catches silent and proxy-admin replacements. A short window with zero replacements is not a clean bill. Record how many blocks were scanned and widen the range or use an indexer before concluding there is no non-event caller.

The sampled mainnet set was dominated by Braavos accounts and OpenZeppelin upgradeable variants, all with owner, admin, or self-call surfaces. No public arbitrary upgrade was found. Record that as a negative result, not as a clean bill for every instance.

### Access-control probe without a transaction

After the ABI pass, call the write entry point through `starknet_call` from caller zero. `starknet_call` executes the function body but cannot commit state, so the access check runs before the write and its revert identifies the gate.

- Selector: `starknet_keccak("upgrade") = 0xf2f7c15cbe06c8d94597cd91fd7f3369eae842359235712def5584f8d270cd`.
- Calldata: `[0x1234]` for a one-argument `upgrade`; `[0x1234, 0x0]` for a class hash plus an `Option` or array argument. If every call returns `Failed to deserialize param #2`, inspect the ABI inputs instead of treating the instance as safe.
- `Option<(ClassHash, Span<felt252>)>` is a special case: even valid `None` and `Some` encodings can fail on a public RPC ABI decoder. Mark the instance unprobed, not gated. Use a local node that agrees with the class ABI, or route the call through an account `__execute__` so the target calldata is not decoded by the RPC.
- Reverts: `Caller is not the owner` means an owner wrapper; `INVALID_CALLER` is the Braavos account gate; a nested `INVALID_CALLER` means a proxy-admin forwarding path. Any `OK` or a class-hash error means the access check was reached and needs source review.
- Proxy-admin classes may expose only `__default__`, `__l1_default__`, and a constructor. Resolve `getAdmin` and `getImplementationHash`; a contract admin is itself a gate, not a public upgrade entry point. The two mainnet proxy-admin instances shared an admin contract with nonce `0x4555` and no public `upgrade` ABI.
- Rank candidates by balance before reading source: batch `starknet_call` to the STRK, ETH, and USDC `balanceOf(address)` selectors, then normalize decimals (18/18/6). The largest holder in the sampled set held 100,620 STRK and returned `Caller is not the owner`.

Count the probe outcomes per class. A batch of 269 addresses produced 251 Braavos `INVALID_CALLER`, 6 OpenZeppelin `Caller is not the owner`, 10 eth_712 deserialization failures, and 2 proxy-admin nested `INVALID_CALLER`, with no unguarded success. Record deserialization failures as unprobed, not gated.

## Cross-layer alias rules (Cairo OS vs Rust blockifier)

The alias/compression rule exists twice: Cairo in `state/aliases.cairo` and Rust
in `crates/blockifier/src/state/stateful_compression.rs`. Comparing the
constants alone produces a false divergence, so compare the EFFECTIVE predicate,
including each helper's early return:

| Rule | Cairo OS | Rust blockifier |
|---|---|---|
| Skip contract | `should_skip_contract`: `address <= 15` (MAX_NON_COMPRESSED_CONTRACT_ADDRESS) | `allocate_aliases_in_storage` processes only `address > 15` for storage keys |
| Alias for the contract address | `maybe_allocate_alias_for_key`, returns early for `key < 128` | `insert_alias`, returns early for `key < 128` |
| Alias for a storage key | only for contracts `> 15`, key `>= 128` | `should_compress_storage_key`: `key >= 128 && address > 15` |

`should_compress_address` in Rust tests `>= 128` while Cairo's constant is 15,
which reads like a gap for addresses 16..127. It is not: Cairo's
`maybe_allocate_alias_for_key` also skips keys below 128, so both layers alias
the storage keys of such a contract and leave its address literal. Reachability
confirms it: only 1, 2, and 3 are system addresses, and a deployed address is a
hash, so 16..127 is a ~2^-244 event.

WHY this matters: a flow test for this alias rule would not have decided
anything, because no branch differs. Comparing the two predicates costs minutes.

## Status

The range-check split is the most security-critical part and has a coherent self-validation argument; the `__execute__` guards are consistent once the request structs are read, and the alias branch is a build-time constant rather than a hint. The alias rule matches the Rust implementation once early returns are read (table above), so it is closed. Audited after this note: `state/commitment.cairo`, `state/squash.cairo`, `execution/transaction_impls.cairo`, `execute_syscalls.cairo`, `syscall_impls.cairo`, `entry_point_utils.cairo`, and `execute_entry_point.cairo`.

The replace-class divergence is confirmed at proof level for both variants: an OS flow-test run accepted an undeclared `ClassHash(0x1234)` state diff and a declared Cairo 0 class, while the unmodified blockifier control rejected both. The on-chain `Upgraded` index and `starknet_call` probe found only owner, admin, or self-gated upgrade paths in 269 addresses, so it remains a soundness issue, not a demonstrated loss-of-funds path.
