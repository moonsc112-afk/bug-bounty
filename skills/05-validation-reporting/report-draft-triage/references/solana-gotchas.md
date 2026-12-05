# Solana and Anchor class gotchas

Reference for `report-draft-triage`. Built for loss-of-funds programs: the test
for every class is a victim, an asset and a delta. For each class: **minimum
proof**, **common N/A**, **overclaim traps**.

Apply only the section matching the claimed class. `finding-validation-gate` still
owns whether the finding is real, in scope, deduped and payable.

Programs often exclude client-side and wallet issues, validator or governance
behavior, and anything requiring the upgrade authority. Check the exclusion list
before grading any class below.

---

## Missing signer check

**Minimum proof**
- A transaction where an account that must authorize the action does not sign,
  and the instruction still succeeds.
- The authority field is read before and after, and the asset or lamport delta is
  asserted.
- The runnable command (`anchor test`, `solana-program-test`, or a local validator
  script) and the transaction signature.

**Common N/A**
- The instruction is permissionless by design and the account is only a payer or
  a read-only reference.
- Anchor `Signer<'info>` on the field already enforces it.
- A later constraint or CPI rejects the call before any state change.
- The account is a PDA, which cannot sign a transaction by construction.

**Overclaim traps**
- "Anyone can drain the vault" without a funded vault and an asserted balance
  delta.
- Missing signer on an instruction only reachable through a program CPI that
  already checks the signer.
- A missing signer on a read-only path rated Critical.

---

## Missing owner or type check

**Minimum proof**
- A fake account owned by another program (often one the attacker deploys) with
  the same data layout is passed where a protocol account is expected.
- The program reads or writes it, and the resulting asset movement or corrupted
  state is asserted.

**Common N/A**
- Anchor `Account<'info, T>` on the field checks owner and discriminator.
- The account is `UncheckedAccount` but a manual `owner ==` check or a
  `has_one` constraint follows.
- The account is only used for a read that no value depends on.
- The fake account fails deserialization because the layout does not match.

**Overclaim traps**
- "Account takeover" from a type confusion with no value moved.
- A type confusion on a devnet or test program.
- Claiming arbitrary write from a fake account when the program only reads a
  boolean.

---

## PDA derivation and bump

**Minimum proof**
- An account created or accepted under a different derivation than intended:
  missing seed component, attacker-chosen bump, or two logical objects sharing
  one PDA.
- The collision is shown with two concrete key sets and the resulting state
  (shared balance, overwritten authority, or a second valid account).

**Common N/A**
- The program uses `find_program_address` and stores the canonical bump in the
  account data, then re-derives and compares it.
- The seeds include every distinguishing field (user, mint, market id).
- A different bump produces an on-curve address and `create_program_address`
  refuses it.

**Overclaim traps**
- "Anyone can create an account at the protocol's PDA" when the seeds include a
  field the attacker cannot choose (a program-owned authority).
- A seed collision with no second account and no shared state.
- A non-canonical bump rated High with no duplicated or overwritten object.

---

## Arbitrary CPI

**Minimum proof**
- An instruction that takes a program account and calls `invoke` on it without
  checking its key, and the attacker passes a program they control.
- The fake program returns success, and the victim state or asset is changed by
  the call the protocol believed was legitimate.
- The fake program is shown in the test, not described.

**Common N/A**
- Anchor `Program<'info, Token>` checks the key.
- A manual `require_keys_eq!` before the CPI.
- The program id is a constant in the instruction builder and not an account.
- The CPI target is derived from a PDA the attacker cannot create.

**Overclaim traps**
- "Arbitrary code execution" from a program the attacker already fully controls
  calling its own code.
- A fake-CPI PoC that moves nothing.
- A missing program check on an instruction that can only be reached by the
  protocol's own CPI.

---

## Duplicate accounts and aliasing

**Minimum proof**
- The same account passed twice where two distinct accounts are required, and the
  double effect asserted: a transfer to self that credits twice, a borrow and a
  collateral account that are the same, or a `from`/`to` alias that inflates a
  balance.
- The resulting balance or state delta in token units.

**Common N/A**
- The program compares keys (explicit `a.key() != b.key()` constraint or a
  manual check).
- Anchor's account resolution rejects the second mutable borrow at runtime.
- The alias produces no net change (self-transfer).

**Overclaim traps**
- "Double spend" from a self-transfer that leaves the balance identical.
- An alias that only changes an event log.
- A duplicate-account bug on a path with a per-account cap that makes the
  inflation negligible.

---

## Account close and revival

**Minimum proof**
- An account closed in a way that keeps its data readable, then reused or
  re-initialized as if still valid, with the stale authority or balance shown.
- Or the same transaction closes and re-funds the account, and the program treats
  it as initialized.
- The reviving transaction signature and the state read after it.

**Common N/A**
- Anchor `close` transfers lamports and wipes the data.
- The program checks `data_is_empty` or the discriminator before reuse.
- The account is closed to a destination and never referenced again.
- The program's `init_if_needed` re-checks the owner and the version field.

**Overclaim traps**
- A revival that only lets the attacker re-create their own account.
- "Drain" from a closed account with no balance.
- A close bug that needs the victim's signature to close.

---

## Token account validation

**Minimum proof**
- A token account of the wrong mint, wrong authority, wrong delegate or wrong
  close authority accepted, and the credited or transferred amount asserted.
- For a delegate path: the approved delegate moves more than the owner intended,
  or a leftover delegate can still act after the approval was meant to end.

**Common N/A**
- Anchor `Account<'info, TokenAccount>` plus a `token::mint` constraint on the
  field.
- The program reads the mint from the account and derives everything else from
  it.
- The account is only read for its balance, and the value is not credited.

**Overclaim traps**
- "Anyone can withdraw the vault" from a wrong-mint account that only breaks an
  unrelated display value.
- A wrong-mint credit on a pool with no redeemable asset.
- A delegate issue where the owner themselves granted the delegate.

---

## Token-2022 extensions

**Minimum proof**
- A supported Token-2022 mint whose extension changes the accounting or the
  authority model, with the effect asserted: a transfer fee making received
  amount smaller than recorded, a transfer hook reentering, a permanent delegate
  moving or burning the protocol's tokens, or a confidential transfer path the
  program mishandles.
- The mint and its extensions shown in the test output.

**Common N/A**
- The program rejects Token-2022 mints or extension-bearing mints explicitly.
- The adapter measures `balanceOf` deltas, which absorbs the transfer fee.
- The hook program is the protocol's own and is checked.
- The program excludes non-standard tokens by name.

**Overclaim traps**
- "Reentrancy" from a transfer hook on a token the protocol cannot hold.
- A fee-on-transfer discrepancy of a few units rated High.
- "Permanent delegate can drain users" when the delegate is the user's own
  authority or the program excludes the configuration.

---

## Oracle (Pyth, Switchboard)

**Minimum proof**
- A stale, wide-confidence or wrongly scaled price driving a concrete action:
  over-borrow, mispriced mint, or a skipped liquidation, with the asset delta.
- The feed account, `publish_time`, `confidence` and `expo` quoted from the run.
- The allowed staleness window taken from the program's own constant or docs.

**Common N/A**
- The program checks `publish_time` against `Clock::unix_timestamp` within its
  stated window.
- A confidence band check rejects the wide round.
- The exponent is applied at the exact line, and the decimals match the mint.
- A fallback oracle or a deviation guard.

**Overclaim traps**
- "Price manipulation" from a stale round the program never reads for that
  market.
- A wrong `expo` scaling reported without showing the mispriced amount and the
  resulting loss.
- "Oracle failure" on a feed whose published price is correct but whose
  confidence is wide, with no rejected action.

---

## Integer handling

**Minimum proof**
- A reachable arithmetic path where the operation wraps or truncates, with the
  inflated or deflated value used in a transfer or a share calculation, and the
  asset delta asserted.
- The Cargo profile quoted: overflow checks on or off, since Anchor's default
  template sets `overflow-checks = true` and many programs override it.

**Common N/A**
- `checked_*`, `saturating_*` or `u128` intermediates on the path.
- The wrap needs a value the total supply cannot reach.
- The arithmetic is in a view or an event, with no state effect.

**Overclaim traps**
- "Infinite mint" from a `u64` underflow on a path with a later cap.
- A truncation of a fee below one lamport rated High.
- An overflow claim with no reachable caller able to set the operand.

---

## remaining_accounts and account ordering

**Minimum proof**
- An instruction that trusts `remaining_accounts` for transfers, balances or
  authority, with an attacker-supplied account accepted, and the asset movement
  asserted.
- The exact index the program trusts and what it fails to check.

**Common N/A**
- The program validates each remaining account's owner, mint and key.
- The accounts are only passed to a CPI that performs its own checks.
- The list length is bounded and each entry is compared with a stored key.

**Overclaim traps**
- "Arbitrary transfer" from unvalidated remaining accounts when the CPI target
  still checks the authority.
- A missing length check rated High with no state effect.
- An ordering assumption that is enforced by the IDL client.

---

## DoS, panic and compute

**Minimum proof**
- A victim's claim or withdrawal that cannot execute, with the account state and
  the blocker (a panic on input, an unbounded loop, an account that cannot be
  passed, an exhausted compute budget) shown.
- Every alternate path enumerated and each shown blocked.
- The attacker's cost stated.

**Common N/A**
- A retry path or a permissionless cleanup instruction exists.
- The panic needs an account only the program can create.
- The instruction is admin-gated and the program excludes admin risk.
- Compute failure that the client can fix by raising the compute budget.

**Overclaim traps**
- "Permanent freeze" from a panic that clears when the caller fixes its input.
- "All users blocked" from one instruction while another path stays open.
- A DoS rated High on a program that pays only loss of funds.

---

## Upgrade authority and program data

**Minimum proof**
- An unprivileged actor obtains upgrade or program-data authority, and a follow-on
  upgrade or state change is executed.
- Or the authority is an address whose key the program itself exposes, and the
  takeover is shown, not assumed.

**Common N/A**
- The program is immutable.
- The authority is a multisig or a governance program, and the program excludes
  admin risk.
- The authority can only be changed by itself.

**Overclaim traps**
- "Anyone can upgrade the program" when the authority is a trusted multisig.
- "Critical" for a hot-wallet upgrade authority. That is centralization, which
  most programs exclude.
- A program-data exposure that reveals no key material.

---

## Instruction introspection and sibling instructions

**Minimum proof**
- A program that trusts another instruction in the same transaction (the instructions sysvar, `load_instruction_at_checked`, `get_instruction_relative`) and acts on an instruction the attacker crafted, with the resulting state or asset delta.
- Or a sibling instruction that mutates an account between two calls the program assumes are adjacent, with the intermediate read shown.

**Common N/A**
- The program never reads the instructions sysvar.
- The introspected instruction is checked against an expected program id, discriminator and account list.
- State is re-read after the CPI instead of trusted from before it.
- Anchor account constraints re-validate on entry.

**Overclaim traps**
- "Reentrancy" framing on Solana, where the runtime forbids recursive CPI into the same program. Name the actual mechanism.
- An introspection gap with no state change.
- A sibling ordering the program already re-reads.

---

## Sysvar spoofing

**Minimum proof**
- An attacker-supplied account with a `Clock`, `Rent` or `Instructions` layout passed where a sysvar is expected, the program reading a forged field, and a gated action succeeding because of it.
- The forged value and the real sysvar value quoted side by side.

**Common N/A**
- `Clock::get()`, `Rent::get()` or a `Sysvar<'info, T>` field, all of which check the sysvar id.
- The account key is compared against the known sysvar address before use.
- The value read gates nothing, prices nothing and credits nothing.

**Overclaim traps**
- "Time manipulation" with no effect on a transfer, a price or eligibility.
- A forged clock that only changes a log line.
- A sysvar path unreachable without the upgrade authority.

---

## Account data length and realloc

**Minimum proof**
- A reallocation that leaves stale bytes read as live data, a shrink that revives an authority after the data is zeroed, or a write past the allocated length, with the state change and the asset effect asserted.
- The discriminator or version field shown before and after the realloc.

**Common N/A**
- `realloc` zero-initializes the new bytes and the version is checked after.
- Accounts are fixed size, or the length is constant per account type.
- The program closes and re-creates rather than reusing the buffer.
- The stale bytes are never read on a value-bearing path.

**Overclaim traps**
- "Arbitrary write" from a length mismatch that only touches an unused field.
- A revival that lets the attacker re-create only their own account.
- A stale read with no authority or balance effect.

---

## Usually not payable (state the exclusion first)

- Client-side or wallet issues, including a dApp that signs a malicious
  transaction the user approved.
- Validator, leader, or network-level behavior.
- Centralization: upgrade authority, admin freeze, program-owned pause.
- A panic or failed transaction with no locked funds.
- Known issues from the program's audit bundle, disclosed reports or changelog.
- A finding on a closed, deprecated or devnet-only program.
- Rent or lamport dust with no aggregatable loss.
- A bug that needs the victim to sign a payload an honest client would never
  produce.
