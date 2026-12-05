# Bankrun router-hook PoC

Use when a Solana router adapter's vulnerable code is an account close, lamport refund, or other `before_invoke` / `after_invoke` hook, and the real external DEX is not needed to prove the hook. The mock proves the router behavior only. Real eligibility still requires the real dependency and live state.

## Load a mock at the real external program ID

`startAnchor(path, extraPrograms, accounts)` accepts:

```ts
[{ name: "mock_pumpfun", programId: PUMPFUN_PROGRAM_ID }]
```

`name` is resolved to `target/deploy/<name>.so` relative to the Anchor workspace. Build a minimal SBF program there, then copy it into the router's `target/deploy/`.

A no-op mock is enough only when the adapter does not require a positive destination delta. Most swap processors reject zero output. Give the mock a tiny valid output path instead of weakening the router.

## Cheapest synthetic output: native WSOL

For a post-swap `actual_amount_out > 0` check, avoid mint authority and extra writable mint flags:

1. Use WSOL as both source and destination mint.
2. Have the mock send one lamport from a signer account to the destination WSOL token account.
3. Invoke SPL Token `SyncNative` on the destination (`data = [17]`).

The destination token amount rises by one. No mint instruction, no mint authority, and no extra token vault are needed.

A mock token transfer from an SA-owned creator vault is blocked by the router's `UnexpectedSaTokenAccount` allowlist. Do not route mock output through any SA-owned token account other than the source or destination explicitly allowed by the adapter.

## Close/refund hook pattern

A pumpfun-style buy adapter may:

1. Close the source token account in `before_invoke`.
2. Send all closed lamports to the authority PDA.
3. In `after_invoke`, refund the authority lamport difference to the payer.

To exercise it:

- Fund the authority PDA above `MIN_SOL_ACCOUNT_RENT` before the call. The post-CPI check subtracts the refund from the authority balance and requires rent to remain.
- Keep the victim SA account independently funded at genesis, and do not sign the attack transaction with the victim key.
- Expect the refund to be capped by `SOL_DIFF_LIMIT`; a larger source SA balance reverts the whole transaction.

If the router accepts a user-supplied `source_token_sa` without binding it to the payer, this hook sweeps any funded SA-owned token account. Scan the whole authority-owned set, not one mint:

```python
# SPL Token
filters = [{"dataSize": 165}, {"memcmp": {"offset": 32, "bytes": AUTHORITY}}]
# Token-2022: same memcmp, no dataSize filter
getProgramAccounts(token_program, {"filters": filters, "encoding": "jsonParsed"})
```

Read `info.tokenAmount.amount` and `info.state` from each row. Interpret the result before calling it a live loss:

- A non-WSOL token account with a nonzero amount cannot be closed; `CloseAccount` rejects it. Its balance does not help the attacker.
- A frozen zero-balance account yields only its rent.
- Only a WSOL SA account can return more than rent, because its token amount is backed by lamports. One lamport equals one unit.
- An empty WSOL result means a latent hardening gap, not a payable finding. A separate query for all mints can still return accounts and does not change that conclusion.

## Build the mock

A working minimal crate:

```toml
[lib]
crate-type = ["cdylib", "lib"]

[dependencies]
solana-program = "2.1.0"
```

```rust
entrypoint!(process);
fn process(_program_id: &Pubkey, accounts: &[AccountInfo], _data: &[u8]) -> ProgramResult { ... }
```

`cargo build-sbf` writes `target/deploy/<crate-name>.so`. Copy it to the router workspace as `target/deploy/<mock-name>.so`, then pass `{ name: "<mock-name>", programId: <real external program id> }` in `startAnchor`'s `extraPrograms`. Pin `solana-program` to a version the installed `cargo-build-sbf` accepts; 2.1.0 worked with Solana 3.1.10.

The mock receives the adapter's INSTRUCTION account order, not the remaining-account parse order. Build and copy one `.so` per adapter whose indices differ.

## Sibling adapters

The four adapters share the close shape, not the refund:

| Adapter | Mock dest | Authority | System | Token | Close target | Refund |
|---|---:|---:|---:|---:|---|---|
| Pumpfun | 5 | 6 | 7 | 8 | `swap_source_token` (last) | full authority diff to payer |
| Boopfun | 5 | 6 | 10 | 11 | `swap_source_token` (last) | full authority diff to payer |
| Sugar Money | 5 | 6 | 11 | 9 | `swap_source_account` (last) | full authority diff to payer |
| Moonit | 1 | 0 | 10 | 8 | `src_or_dst_token_account` (extra slot) | `TOKEN_ACCOUNT_RENT` only; remainder stays in authority |

Adapter-specific traps:

- Boopfun's instruction accounts are `mint, bonding_curve, trading_fees_vault, bonding_curve_vault, bonding_curve_sol_vault, destination, authority, config, vault_authority, wsol, system, token, associated`; a Pumpfun mock fails until system/token move to 10/11.
- Sugar Money's `before_invoke` uses its `wsol_program` account slot as the token program. Pass the Token program there, not the WSOL mint, or `CloseAccount` returns `IncorrectProgramId`. Its instruction accounts put token at 9 and system at 11.
- Moonit's `before_invoke` closes the extra `src_or_dst_token_account` slot, not the source slot. Pass the victim SA account in both slots to sweep the same account. Moonit has no full-diff `after_invoke`: it sends `TOKEN_ACCOUNT_RENT` (2,039,280 lamports) to the payer and leaves the victim's remaining balance in `authority_pda`. Report the victim loss and the attacker gain separately; the attacker does not capture the full victim balance.

A full-refund run leaves the authority at its pre-call rent balance. A Moonit run grows the authority balance by the victim remainder; that is the discriminator between the two shapes.

## Harness setup traps

- Refresh `recentBlockhash` from `context.banksClient.getLatestBlockhash()` on every send. A fixed `context.lastBlockhash` dies with `Blockhash not found` after enough setup transactions.
- Anchor IDL `bytes` args need a `Buffer`, not a JS array. `weights: [100]` fails with `Blob.encode requires ... Buffer`; use `Buffer.from([100])`.
- Create the victim's system account through `startAnchor` genesis accounts, not by funding it from the attacker payer, so the PoC has an independent funder.
- Token account rent must be present before allocate. A zero-lamport PDA cannot be initialized.
- Keep dummy accounts system-owned and out of the SA-owned token set.
- Assert the primitive with before/after balances and account existence. Report the mock explicitly and never present the result as mainnet exploitability.
