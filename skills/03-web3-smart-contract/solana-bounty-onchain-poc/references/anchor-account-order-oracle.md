# Anchor account-order oracle (no IDL)

Use this when a deployed Anchor program has no usable IDL/source and you need the account list for a handler. The program itself is the oracle: each rejection names the field and the constraint it failed. The goal is to recover the order with the fewest sends, not to permute 24 accounts.

## Procedure

1. Confirm the handler discriminator by execution. Build the instruction with `sha256("global:<snake_case>")[..8]`; `Custom(101)` means the name is absent, `Custom(102)` means the name is dispatched but the args are wrong.
2. Start with one instruction vector: `payer` as a real signer, then one dummy account in every remaining slot. Mark every non-PDA slot `is_signer: true`.
3. Send under LiteSVM `with_sigverify(false)` with dummy signatures. Read the first `AnchorError caused by account: <field>` and its error number.
4. Classify the error and fix only that field:

| Error | Meaning | Next move |
|---|---|---|
| `AccountNotSigner 3010` | `<field>` must sign | put a signer at that position |
| `AccountDiscriminatorMismatch 3002` | `<field>` is a typed account, or the typed account is at the wrong slot | put the correct account type; if it still fails, move it one slot |
| `AccountOwnedByWrongProgram 3007` | `<field>` needs a specific owner | pass the token/program-owned account, not a system placeholder |
| `ConstraintSeeds 2006` | `<field>` is a PDA and the address is wrong | parse the expected key from the log, or derive the PDA |
| `InvalidProgramId 3008` | `<field>` is a program id | pass the exact program address |
| `ConstraintTokenOwner 2015` / `ConstraintAssociated 2009` | token account owner/ATA gate | pass the canonical ATA or the owner account the field names |

5. Repeat until the handler succeeds or reaches a state gate that is not an account-order problem.

## Signer mask

Mark every candidate slot `is_signer: true` on the first pass. `AccountNotSigner` names the field wherever it sits, so this separates signer gating from type and position errors. A common wasted loop is marking only the obvious wallet, then reading `AccountNotSigner: payer` and assuming slot 1 is payer, when the field is actually later and the wallet is not where you thought. Remove the flags once the order is known.

## PDA-first structs

Some `*_index` fields are early slots, not metadata at the tail. A `user_user_index` account can be slot 0-2, ahead of `payer` and the wallet; the first account checked by a `*_many` withdraw is often the user-index PDA. When the error names `user_user_index` and the UserIndex account is already correct, move it one slot rather than changing its type. The name in the error is the field, not proof that the account at your assumed slot is the field.

## ConstraintSeeds

Anchor prints two keys for a seeds failure: `Left:` is the key you passed, `Right:` is the expected PDA. Parse `Right:`, retry with that address, and do not pre-create the account: the handler's own init CPI must create it, or the retry fails `system_program Allocate: already in use`. Parse `Left:` and you feed your own key back, reproducing the same error.

When no name-based seed candidate matches a known account, suspect a numeric `user_index`, a stored bump, or a component you have not decoded from account data. Check the account's own bytes before adding more string combinations; a 42-byte meta account that stores a payer pubkey is not seeded by the user id you assumed.

Always run the same instruction against a fresh harness with the canonical seed before blaming the live account. If the fresh harness passes `escrow_meta` with `["escrow_meta", user_id]` and the live target fails the same seed, the target mapping is wrong or that target's meta was created with a different seed. Do not conclude the program is broken from the live failure alone.

## Slot-shift trap: InvalidProgramId on system_program

`InvalidProgramId 3008` is not always a wrong program constant. When the named field is `system_program` but `Left:` is a token account or another non-program account, the slot is simply occupied by the wrong account type; do not replace it with the system program id and do not insert a new account at that index. Inserting shifts every later account by one and surfaces a fresh `ConstraintSeeds 2006` on a PDA that was previously correct, which reads as a second, unrelated bug. Recover the intended order from a mined transaction for the same instruction, or move the candidate one slot at a time while keeping every later account in place.

## Receipt-type and many-receipt traps

A `*_many` instruction name does not prove it consumes the many-receipt. A cancel-many path can consume a vector of single V2 receipts while the funded account is a `DepositManyReceipt`, so the receipt slot answers `AccountDiscriminatorMismatch` and the real path is the matching `*_many` withdraw. Read the receipt discriminator before building the exploit and pick the instruction whose receipt type matches the funded account.

## Close/rent paths

Before building a rent-refund or receipt-close PoC, read the close handler's first account check. A close path that opens with an `admin` signer constraint is not user-reachable, and rent alone is too small to carry a bounty. A close path is a finding only when it moves a meaningful token balance or bypasses a lock.

`FunderMismatch 6018` ("Cannot return rent-exemption fees to account that did not fund them") is a verified negative for funder substitution: the rent refund is bound to the account that paid it. Do not treat a close/withdraw path as rent theft after this error.
