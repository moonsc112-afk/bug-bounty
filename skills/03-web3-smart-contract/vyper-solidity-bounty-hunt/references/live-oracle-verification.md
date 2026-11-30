# Live collateral oracle review

Use when a new or endorsed market uses a yield-bearing ERC4626 collateral and a custom oracle wrapper. The goal is to decide whether the oracle can report above the collateral's realizable value, because that is what turns a new market into a borrow-and-default High.

## 1. Enumerate live markets, not repo markets

- Call `registry.get_all_markets()` at the start of every session. The list can grow with no repo commit change; a market endorsed after the audit is a fresh surface.
- For each TroveManager record `collateral_token()`, `borrow_token()`, `lender()`, `dutch_desk()`, `price_oracle()`, `minimum_collateral_ratio()`, `safe_collateral_ratio()`, `min_debt()`, `total_debt()`.
- A market with `total_debt() == 0` is latent, not yet a payable impact. Record it and re-test when debt or Lender deposits appear. Do not claim High from an empty market.

## 2. Trace the oracle chain end to end

Typical chain: TM `price_oracle()` -> wrapper `get_price()` -> Morpho oracle `price()` -> `BASE_FEED_1/2`, `QUOTE_FEED_1/2`, `SCALE_FACTOR` -> feed `latestRoundData()`.

- Confirm the returned scale against the market decimals: `10**(36 + borrow_decimals - collateral_decimals)`. Compare with a sibling market of the same decimal pair before interpreting the number.
- For every feed query `description()`, `decimals()`, `latestRoundData()` and read `updatedAt`. A feed that returns `block.timestamp` is fresh by construction; a Chainlink/RedStone feed needs a staleness check.
- Resolve EIP-1167 minimal proxies from the runtime code: `0x363d3d373d3d3d363d73<implementation>5af43d82803e903d91602b57fd5bf3`. Query the implementation, then fetch source from Blockscout `/api/v2/smart-contracts/<address>` (works for partially verified proxies) or Sourcify v2 `/server/v2/contract/1/<address>?fields=compilation,abi,sources`. Lowercase the address for Sourcify.

## 3. Cap direction test

A yield-cap engine may return `min(rawAnswer, cap)`. That construction never reports above the raw base feed, so it cannot overvalue collateral.

- Prove the direction: if `answer = min(raw, cap)`, then `answer <= raw` always. A donation large enough to push `raw` above `cap` makes the oracle report the lower `cap`, not the inflated `raw`.
- Donation inflation math: with assets `A`, supply `S`, attacker share fraction `f`, donation `X`, the attacker's own collateral value rises by `f * X`. Borrowing power rises by at most `LTV * f * X`, which is below the donation cost unless `f > 1/LTV`. The attacker cannot profit by donating to their own sole-held vault.
- Overvaluation requires `oracle > realizable value`. Either prove the base feed itself is stale or manipulable, or show a code path that returns the cap when `raw < cap`.
- Check `initialize` on the proxy: a second call must revert `InvalidInitialization`. An uninitialized proxy or implementation is the real risk, not the cap formula.

## 4. Payability

- Capped-downward oracle plus donation only causes under-reporting, which can trigger unfair liquidations. That is a different impact and needs its own victim and PoC.
- Do not convert a latent empty-market issue into a High. State the surface, the cap direction, and the missing funded impact.
