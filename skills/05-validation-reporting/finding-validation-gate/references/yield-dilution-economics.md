# Yield-dilution economics

Use when a share-price, yield-index, or reward-distribution finding measures a
token delta and calls the delta profit. The gross delta is not the net impact.

## Why the gross delta misleads

A deposit that captures prior yield also increases the vault's stake while it is
present. That stake accrues the vault's secondary reward token (DBR, emissions,
points, or a similar stream). When the attacker redeems before the accrual is
distributed, the accrual stays in the vault and belongs to the remaining
holders. The attacker's net position is the gross token gain minus the value of
the secondary accrual they left behind.

## Procedure

1. List every value stream the attacker's capital generates while it is in the
   vault, not just the token redeemed. Include the secondary reward token and
   any points or emissions.
2. Add a second fork test that logs the secondary accrual before the attack and
   after the redemption. Read the vault's `claimable`, the reward token
   `balanceOf(vault)`, the staking `totalSupply`, the configured reward budget,
   and the per-DOLA reward cap. Do not rely on the primary PoC's token balance
   alone.
3. Compute the effective reward budget, not the configured budget. A cap such
   as `maxRewardPerDolaMantissa * totalSupply` usually binds first.
4. Compute the attacker's share of the accrual. The accrual on the whole stake
   is split by the attacker's share of the stake after the deposit, not by the
   deposit alone.
5. Value the accrual three ways: the protocol's own realized rate from the last
   distribution, the current marginal auction price, and the auction-curve sale
   of the accrual back to the pre-accrual reserve. State all three and the
   break-even price.
6. Compare the gross gain with the accrual value. If the offset equals or
   exceeds the gain at the realized rate, the PoC proves a transfer, not a net
   loss. Report informational or kill the finding.

## Formulas

```
maxBudget        = maxRewardPerDolaMantissa * stakeTokenTotalSupply
budget           = min(configuredBudget, maxBudget)
accrual          = budget * (stake / stakeTokenTotalSupply) * (dt / 365 days)
attackerAccrual  = accrual * deposit / stakeAfter
realizedRate     = lastDistributionRevenue / lastPeriodRewardAccrual
marginalPrice    = dolaReserve / rewardTokenReserve
breakEvenPrice   = grossGain / attackerAccrual
```

For an x*y=k auction, the DOLA received for selling `x` reward tokens from a
reserve `R` is `K/(R-x) - K/R`, with `K = dolaReserve * rewardReserve`. That is
the lower bound for the secondary token's realizable value when the sale pushes
the price down.

## Decision table

| Observation | Action |
|---|---|
| Offset exceeds gross gain at the realized rate | Informational or kill |
| Offset is within 20 percent of the gross gain | State the range and the break-even price; downgrade |
| Offset is materially below the gross gain at every valuation | The net gain is real; keep the severity claim |
| Secondary token has no market or claim path | State that the offset is unvalued; do not call it zero |

## Pitfalls

- Do not use the marginal price as the only valuation. It can overstate or
  understate the realizable value depending on the sale size and the curve.
- Do not assume the attacker keeps the secondary accrual. If the claim path is
  the vault's, the attacker cannot redeem it pro-rata before exit.
- Selling the shares instead of redeeming does not avoid the offset. The buyer
  captures the accrual, so the seller still leaves it on the table.
- Gas and the capital lockup are additional costs. A net gain near zero becomes
  a loss after gas.
- A product-docs sentence that calls the dilution intended is an
  intended-behaviour ruling. Quote it in the report and either rebut that exact
  claim or drop the finding.
