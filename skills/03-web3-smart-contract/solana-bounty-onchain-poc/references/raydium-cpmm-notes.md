# Raydium CPMM: audit notes and local harness

Target: `raydium-io/raydium-cp-swap` (CPMM), `raydium-io/raydium-amm-v3` (CLMM), `raydium-io/raydium-amm` (AMM v4).
Bounty scope is source-based (Immunefi), mainnet testing is prohibited, PoC must be local.

## CPMM fee model (`curve/fees.rs`, `curve/calculator.rs`)

Denominator is `1_000_000`.

| Fee | Formula | Rounding |
|---|---|---|
| trade fee | `amount * trade_rate / 1e6` | ceil |
| protocol fee | `trade_fee * protocol_rate / 1e6` | floor |
| fund fee | `trade_fee * fund_rate / 1e6` | floor |
| creator fee on input | split of total fee: `total * creator / (trade + creator)` | floor |
| creator fee on output | `output_swapped * creator_rate / 1e6` | ceil |

When creator fee is on input, the curve charges `trade_rate + creator_rate` on the input and splits it; protocol/fund are computed on the trade-fee part only. When it is on output, the creator fee is subtracted from the user's output and stays in the vault, tracked by `update_fees`.

## Transfer fee (Token-2022) handling

- Input: `actual_amount_in = amount_in - transfer_fee` via `get_transfer_fee`; the curve is run on the net amount, and the vault receives exactly that net. Do not credit gross.
- Output: transfer the gross amount; the token program deducts the fee, and the slippage check uses the net received.
- Exact out: `get_transfer_inverse_fee` grosses the input up, then `max_amount_in` bounds it. The helper re-checks that the inverse fee matches `calculate_epoch_fee(epoch, net + fee)`.
- Invariant check uses `new_input_vault_amount` / `new_output_vault_amount` that exclude accrued fees, so it is conservative and cannot be used to bypass the check.

No bug found in this path; the classic drain (credit gross while vault receives net) is absent.

## Creator fee

- `initialize_v2(init_amount_0, init_amount_1, open_time, creator_fee_on: Option<CreatorFeeOn>)` enables creator fees at pool creation. `None` = disabled, `Some(side)` = enabled on token0, token1, or both.
- `collect_creator_fee_permissionless`: `creator` is constrained to `pool_state.pool_creator`; the payer only funds ATA creation. Share rate comes from the PDA `["creator_fee_share", creator, amm_config]` if it exists, else `amm_config.creator_fee_share_rate`.
- `settle_creator_fee(share_rate)` splits accrued fees, books the protocol share into `protocol_fees_*`, zeroes `creator_fees_*`, and checks overflow.
- `close_creator_fee_share` is admin-only and falls back to the config rate.
- Trust note: the share rate is applied at collection time, so an admin rate change applies retroactively to already-accrued fees. Design assumption, not a bug.

## CLMM `create_customizable_pool_v2`

Caller-controlled params are only `sqrt_price_x64`, `collect_fee_on`, `enable_dynamic_fee`. Tick spacing and all fee rates come from `AmmConfig`. Pool PDA is `["pool", amm_config, mint0, mint1, seed_index_le]` with `seed_index > 0`, so duplicate pools for the same pair are intentional. `pool_creator` is an unchecked account but only receives creator fees, not authority. `enable_dynamic_fee` reads `DynamicFeeConfig` from the last remaining account; only the admin can create one and its params are validated.

Hardening note: if enable_dynamic_fee is on, the config must be the LAST remaining account. Client-side ordering issue, not a vulnerability.

## Local test harness (Anchor 1.0 + surfpool)

- Anchor CLI 1.0.2 release binary (avm install fails), Solana 3.1.10, surfpool 1.8.0, Yarn 1.22.
- Build: `CPSWAP_LOCALNET_ADMIN=<wallet pubkey> PATH=<solana-3.1.10>/bin:$PATH ~/.avm/bin/anchor-1.0.2 build --ignore-keys -- --features localnet`.
- `--ignore-keys` is needed because the committed keypair does not match `declare_id`; the `localnet` feature only swaps the admin constant, not the program ID.
- `anchor test` spawns surfpool. Only the **first test per process** completes; later tests die with `TransactionExpiredBlockheightExceededError`. `skip_blockhash_check` and `slot_time` in `[test.validator]` do not help. Run one test per invocation: point `[scripts] test` at one file and add `--grep "<name>"`.

## Coverage reached (source build)

| Test | Result |
|---|---|
| swap base input without fee | pass |
| swap base input with fee (new single-test file) | pass |
| initialize pool with fee / Token-2022 transfer fee | pass |
| initialize pool without fee | pending (repo skips it) |
| deposit same liquidity | fail (surfpool expiry, reproduces alone) |
| deposit 100% transferFeeConfig | pass |
| withdraw half / all lp | pass |
