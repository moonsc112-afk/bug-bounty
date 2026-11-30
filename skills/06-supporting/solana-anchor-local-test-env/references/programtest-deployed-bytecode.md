# ProgramTest against deployed Solana bytecode: account-set reconstruction

Use when a local PoC must call an instruction on dumped program bytes and the harness keeps failing on Anchor account constraints before reaching the branch under test. The goal is a positive control that reaches the target logic, not a clever interpretation of an early constraint error.

## Procedure

1. Fix the instruction identity first. Derive the discriminator as `sha256("global:<snake_case>")[:8]`, then confirm the snake_case name from the program's `pub fn` and the camelCase name from the official SDK IDL. A handler filename is not the dispatch name.
2. Find a real successful transaction for that exact instruction: call `getSignaturesForAddress` for the program, fetch candidates with JSON encoding, decode each instruction's `data` as **base58**, and keep one whose first eight bytes equal the discriminator. Save its slot, block time, full `accountKeys`, instruction account indices, and signer/writable flags from the message header. A cached metadata file from an earlier session must pass this same discriminator and account-count check before reuse.
3. Dump every instruction account with `getAccountInfo` (base64 encoding) into a fixture directory with a separate `.owner.txt`. Missing accounts are legitimate for PDAs with no allocated data; keep them as zero-data accounts with the system owner.
4. Populate ProgramTest in the transaction's exact account order. Register every executable with `add_program`: the target program, the DEX, the token programs, the oracle, and any native helper that appears in the account list. For a helper whose only requirement is executability, a small already-present `.so` can be registered under that helper's key. Do not also add those program keys as ordinary non-executable accounts.
5. Substitute the historical signer with a generated payer and patch every occurrence of the old authority pubkey in **all** dumped account data, especially global config and strategy/user state. Rotate authority fields over time: patch every candidate authority found in the config, not only the one named in the old transaction.
6. Set the clock from the transaction block time. If a cooldown check blocks, advance the timestamp just past the cooldown while keeping the slot, and rebase any synthetic timestamps to the advanced clock.
7. Tune caller arguments to the CURRENT account state. When the program logs expected and actual prices or ticks with a max-deviation error, solve for the argument that lands inside the band instead of reusing a historic value; pool state drifts between the reference transaction and the dump.
8. Read failures in this order, fixing the harness before interpreting any of them as protocol behaviour: `InstructionDidNotDeserialize` means a missing instruction argument; `InstructionFallbackNotFound` means wrong discriminator; `InvalidProgramId` or `InvalidProgramExecutable` means a program account is missing or not executable; `ConstraintHasOne` means authority substitution is incomplete; cooldown errors mean the clock is too early; price-deviation errors mean the argument must be retuned.
9. Record a verdict only when the variants reach their own distinct error codes, and include at least one variant that passes the target gate and fails later. If every variant stops at the same pre-gate constraint, the harness is not ready and the lead stays parked.

## Pitfalls

- Decode JSON-encoded transaction data as base58. Base64-decoding it yields a plausible twelve-byte blob with an unrelated discriminator and a false `InstructionFallbackNotFound`.
- Rebuilding a harness from an older saved transaction is the most common source of phantom findings. Verify discriminator and account count before writing any PoC code against it.
- A program account added twice, once via `add_program` and once as a normal non-executable account, fails `InvalidProgramId` even though the correct program is registered.
- One authority pubkey is rarely the only one stored in config state. Search the whole dump for every candidate and replace all of them.
- A fail-closed conclusion needs the unset, stale, and future variants to return their specific errors. A single generic early failure proves nothing about the gate.
