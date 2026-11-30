# Share-token / LST audit checklist

For liquid-staking tokens, ERC4626 vaults, lending-pool tranches and any
protocol that mints a *share* against pooled assets. Work these in order; each
is a real loss-of-funds class.

## 1. Share/asset rounding direction
- assets->shares on deposit and shares->assets on withdraw must round DOWN
  (the user gets fewer), never up. Compute in wide integer math (U256) then
  cast down; a down-cast after mulDiv is a silent truncation bug.
- Round-trip fuzz both directions: `convertToAssets(convertToShares(x)) <= x`
  and `convertToShares(convertToAssets(y)) <= y`.
- Round-UP variants legitimately exist for internal accounting (e.g. a debt
  index); confirm which path uses which, do not assume all round the same way.

## 2. First-depositor / donation inflation
- Mitigation is a nonzero initial share supply (mint an INIT amount to the
  contract at init) OR a virtual assets/shares offset (VAS).
- If neither is present, test: donate -> tiny first deposit -> the next
  depositor's shares round to 0 -> their deposit is captured.

### 2b. Supply-floor dead-share confiscation
When the mitigation is a minimum-supply floor that mints dead shares on profit,
audit the mint amount, not only the floor. A `ceil(profit * supply / totalAssets)`
mint is at least one whole share for any positive profit, and one share is worth
`totalAssets / supply`. At a high share price the dead mint takes far more than
the profit, i.e. holders' principal or yield, and the dead shares can never be
redeemed.
- Repro: effective supply 1, `totalAssets` 1e24, profit 1 wei. The floor mints
  one dead share; the sole holder loses about half the assets in one trigger.
  The value taken is roughly `totalAssets / supply`, not the profit.
- Reachability: check whether the report/harvest path is exempt from the floor
  and whether unlocked buffer shares are excluded from effective supply. A large
  profit reported to a small external supply creates the vulnerable state; a
  normal large depositor keeps supply above the floor.
- Repeatability: a per-block accrual latch allows one dead share per block, so
  about `floor - supply` blocks walk supply to the floor.
- Test assertion: after one trigger `valueTaken <= profit`, and over a range of
  supply/profit/price values `deadShares * price <= profit`. `Rounding.Down` or
  a mint capped by the profit value fixes the over-mint.
- Impact: permanent freeze of unclaimed yield is High on programs that pay it;
  principal is Critical. State the effective supply and share price in the
  report, because the finding is only live in that state.

## 3. Cross-contract callback ACL (the classic critical)
- Every callback an external counterparty invokes (staking-pool balance,
  unstake result, token receiver) must authenticate the caller: `#[private]`
  in near-sdk, a msg.sender / predecessor check in Solidity, a signer check on
  Solana. A missing check = forged balances or state from an attacker contract.
- Internal share mint/burn helpers must NOT be reachable as external endpoints.

## 4. Reward / fee distribution conservation
- Total minted == total allocated; the last recipient absorbs rounding dust.
- Any bps/weight table must be capped (sum <= 100%) AND its setter access-
  controlled; an uncapped table lets a privileged caller over-mint and dilute
  holders.

## 5. External accounting sync (slashing / loss) - the dead-edge check
- When a remote balance can DECREASE (slashing, loss), the sync path must
  either mirror the decrease first or safe-revert. Confirm the decrease is
  REACHABLE on the target chain before treating it as a finding: "reverts on
  slashing" is a non-issue on a chain with no active slashing, and safe-revert
  is not fund loss.
- Mirror stake/unstake success AND failure callbacks symmetrically, and keep a
  guard flag that blocks overlapping actions per position.

## 6. Reentrancy
- Share mint/burn around external calls: check for a reentrancy guard and that
  the share price is not read after an external call.

## 7. Low-decimal price floor and zero average withdraw price

Share vaults often derive `PRECISION = 10 ** asset.decimals()`. A 0-decimal ERC20
gives `PRECISION = 1`; a 1-decimal asset gives 10. A redemption fulfilled at the
default slippage floor can then compute `averageWithdrawPrice = assets * PRECISION / shares`
as 0 under floor rounding even though the user has a positive claimable balance.

- Failure shape: the vault burns the user's shares, moves the fulfilled assets
to escrow, stores a zero average price, and `withdraw`/`redeem` revert on the
zero-price check. The escrow has no sweep and the cancel path is already cleared,
so the principal is frozen. A same-controller top-up plus a non-default full-price
fulfillment may restore claimability; disclose that workaround.
- Test: create the vault through the live permissionless factory with a 0-decimal
token, deposit, request redeem, and fulfill at `minAssetsOut` (the default floor).
Assert `totalSupply == 0`, escrow holds the fulfilled assets, `averageWithdrawPrice == 0`,
`maxWithdraw > 0`, `maxRedeem == 0`, and every claim path reverts. Repeat for 0, 1
and 2 decimals and for a mature vault with yield.
- Invariant: after any fulfillment with `assetsOut > 0`, `averageWithdrawPrice > 0`;
if `claimableWithdraw > 0` then `maxRedeem > 0` or the claim path must not revert.
- Scope: absence of a live 0-decimal vault is a liveness fact, not a kill when
`createVault` is permissionless. The code accepting `decimals() == 0` is the defect;
disclose the mock asset and request High, or Critical when the program names
permanent freezing and accepts the factory-created instance.

Verdict note: a standard, well-constructed LST that passes 1-7 is a legitimate
verified-negative - record it and move on.
