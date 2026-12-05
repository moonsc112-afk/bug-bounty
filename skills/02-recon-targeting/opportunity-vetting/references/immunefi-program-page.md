# Immunefi program page: field map and scope-change verification

The program page is the primary source for reward terms and for the exact scope
list. Both routes are server-rendered, so plain `urllib` with a browser
User-Agent returns the full payload (~250-300 KB). The Jina prefix is a fallback
for readable prose only: it can answer 403 on this host, and it never exposes
the per-asset timestamps that scope-change claims depend on.

A markdown extractor or search-index copy can serve an older cached snapshot.
It has returned the previous `Maximum Bounty` and an older `Last Updated` while
the live page already carried the revised tier table. When any figure differs
between routes, re-read `/information/` in a browser and trust the render whose
`Last Updated` matches the page body; quote the stale route only as evidence of
what a third party may still be repeating.

- Terms, reward table, known issues, prohibited activities:
  `https://immunefi.com/bug-bounty/<slug>/information/`
- Scope list: `https://immunefi.com/bug-bounty/<slug>/scope/`

## Parse the flight data

Do not trust a single `raw_decode` on the `"assets":[` array. One asset
`description` carrying a stray escaped quote aborts the whole array, and assets
added by a later update can carry integer ids (`{"id":"101574",...}`) instead
of the `db_` UUID prefix, so splitting on `{"id":"db_` drops them and the
shortened list still looks complete. After unescaping the payload the same way
as the rest of the flight data, split on `{"id":"` and regex each field:
```python
for seg in u.split('{"id":"')[1:]:
    url = re.search(r'"url":"(https?://[^"]+)"', seg)
    typ = re.search(r'"type":"([a-z_]+)"', seg)
    add = re.search(r'"addedAt":"([^"]+)"', seg)
```

Each asset carries `id`, `url`, `type` (`smart_contract`,
`websites_and_applications`, `blockchain_dlt`), `addedAt`, `description`,
`isSafeHarbor`, `isPrimacyOfImpact`. Both program routes embed a second
`"assets":[`, so run the split over `/information/` and `/scope/` and take the
union; only the scope route stays current after a scope update.

- `addedAt` is the authoritative add date. To verify an aggregator's "+N new
  targets" claim, count entries whose `addedAt` date prefix matches the
  announcement's UTC day, then list their `description` and chain. The explorer
  host inside `url` says Ethereum mainnet versus which L2.
- Placeholder assets named "Primacy of Impact" point at `https://immunefi.com`
  and inflate a naive count by one per asset type. Exclude them before quoting
  scope size.
- The footer prints `Total Assets in Scope N`. Use that number rather than an
  aggregator's `Assets in scope` field, which can be ten entries off because it
  counts differently or lags the fetch. Reconcile it against the unique `url`
  count from your own parse and treat a mismatch as a parse failure, not as the
  program's real scope.
- Never quote scope size or per-asset names from a rendered or Jina read of the
  scope page. When the embedded JSON is malformed the markdown extract splices
  fields into asset names (a bare `", "isPrimacyOfImpact` fragment can end up
  inside a row) and can show a fraction of the real list. The payload plus the
  footer count are the only two sources that agree with each other.
- Assets are grouped by type in the rendered page but flat in the array, so
  count per type in Python rather than reading the rendered labels.

## Economics fields worth reading

Around the program object in the same payload:

- `isPayToSubmit` / `payToSubmitFeeUsdc`: the per-report fee, non-refundable.
  Quote the fee from here; an aggregator's "Fee per report" is a derived field.
  Price it against the tier table before recommending a hunt: a fee worth a
  tenth of the Medium tier makes a speculative submission negative expected
  value, so the operator needs a reproduced finding before paying it.
- `totalPaidAmount`, `medianResponseTimeInMinutes`: payout history and
  responsiveness, the evidence for "can it pay and does it answer". An absent
  field is "not published", never "zero".
- `blockedWhitehatLevels`, `blockedWhitehatLevelFeeUsdc`: entry restrictions by
  researcher level, invisible in the rendered page. The level counts PAID
  reports on Immunefi itself and has five bands, so a strong reputation on
  another platform does not lift it. When `novice` and `junior` are listed, the
  operator's own dashboard level is the first gate in the verdict and the first
  numbered step, because below the floor the platform refuses the submission
  before any triage happens.
- `knownIssues[]`: unescape `\"knownIssues\":[` and `raw_decode` it. It is more
  complete than the repeated rendered table, so rebuild the do-not-report list
  from the array before proposing a hypothesis.

## Verify a scope-add or scope-remove event

- `https://bugbounty.fyi/changes.rss` caps at 100 events and shortens each
  change to "... and N more", which hides the addresses.
- `https://bugbounty.fyi/changes?q=<program>` renders one row per address at the
  same timestamp, so it recovers the full added and removed lists.
- A `scope_added` burst is normally paired with `scope_removed` at the same
  second: the project swapped implementation addresses under the proxies.
  Report the net change, and show with `eth_getCode` that the removed contracts
  are still deployed and only left the scope.

## Verify a "tier added" or "reward raised" claim against an archived page

The current primary page proves only what is true now, not that a tier is new.
An aggregator can log a rewritten reward table as "tier added" when the same
severity and ceiling were already published months earlier.

1. Enumerate archived snapshots with the Wayback CDX API:
   `https://web.archive.org/cdx/search/cdx?url=immunefi.com/bug-bounty/<slug>/information/&output=json&filter=statuscode:200&from=<year>&to=<year>&fl=timestamp,digest&collapse=digest`
2. Fetch a snapshot well before the announcement using the raw form
   (`https://web.archive.org/web/<timestamp>id_/https://immunefi.com/bug-bounty/<slug>/information/`).
   Parse `programRewards` from the flight data when present; otherwise strip
   tags around "Rewards by Threat Level" and read each severity's Max and Min.
   Some snapshots are JS shells with no reward data: try another timestamp from
   the CDX list instead of concluding the tier did not exist. Space repeated CDX
   calls, they rate-limit with 429.
3. Compare the archived tier set with the live tier set and name the real delta,
   including any tier that DISAPPEARED. Dropping a Medium tier while keeping
   Critical and High unchanged is a narrowing, not a raise or an addition.
4. When a change feed logs "tier added" followed within hours by "max removed"
   for the same figures, re-fetch the primary information page with a cache
   busting query plus `Cache-Control: no-cache`, then cross-check with
   `r.jina.ai/<same URL>`. If both still show the figures, report the feed pair
   as aggregator bookkeeping around a table edit and keep the primary numbers as
   current. Do not report a payout cut that the platform page does not show.
5. For any reward-only claim, read the newest per-asset `addedAt` and say
   explicitly whether surface was added. An unchanged tier plus no new assets
   means no new hunt surface, whatever the announcement calls it.
6. Confirm a real cut in one place and expect the other to lag: the live
   `programRewards` table and the page's `Last Updated` field are the authority,
   while the sponsor's own bug-bounty page and the post's generated card image
   can keep the previous ceiling for months. When the table shows a lower
   maximum than the sponsor page, report the cut, name the stale page, and date
   it from the platform field plus a public changelog or news item that states
   the old and new figures. The inverse, a sponsor page ahead of the platform,
   stays a claim until the table confirms it. WHY: a sponsor's marketing page is
   not the program terms, so a post that copies it repeats a stale ceiling even
   when every number on that page was once true.

## Price the funds at risk, not the headline maximum

The critical tier on a DeFi or infrastructure program is usually a percentage of
funds at risk with a hard cap, so the cap is reached only when the affected
vault is large. Before calling a fresh surface valuable:

1. Read live balances with `eth_getBalance` on every in-scope contract that can
   hold value, on the chain named by its explorer link.
2. Separate vault from router: an L1 lockbox can hold the whole bridge balance
   while the L2 bridge and liquidity pool sit at zero, or the reverse.
3. Compute the percentage against the vault balance and compare with the cap. A
   vault several times the cap means any valid drain pays the maximum; an empty
   pool means a valid L2-only bug is worth little.
4. Check migration state first: a zero balance on the old portal while a new
   lockbox holds the ETH means the money has already moved, so the old contract
   is no longer the payout story.
5. Prove deployment, not intent, for a non-EVM component: read `declare_id!` and
   the `[programs.mainnet]` table in `Anchor.toml`, then `getAccountInfo` on a
   public RPC. A null account means the code is not live under those keys, so
   the impact has to be reproduced on a local validator and the report cannot
   lean on on-chain TVL.

## Date the code, not the listing

`https://api.github.com/repos/<org>/<repo>/commits?path=<file>&per_page=6`
returns per-file history with author dates and messages. Audit-fix commits
("... audit findings"), pause-logic changes and reverts show how much of the
surface is already reviewed, which is the honest counter to an aggregator's
"fewest eyes" framing. Cross-check the project's own audit index: the platform's
Audits table can list fewer reports than the docs do. Then open the PDFs: a
filename and a report title describe the engagement, not its coverage. Read the
Target/Files table on the first pages, because a generically titled report can
cover a component tree that every filename suggests is outside it, and calling
an audited component unaudited flips the whole verdict.

## Rules that recur on these programs

- PoC required at every severity: fork-based (`anvil --fork-url`) for deployed
  contracts, an in-repo acceptance test for cross-domain flows.
- Testing on mainnet or public testnets is prohibited, local forks only.
- KYC before payout, usually a tax form (W-9 or W-8), so the payout rail is a
  stated gate in the verdict rather than a footnote.
- Payout asset can be USDC on Ethereum while the program is denominated in USD.
- Primacy of Impact on contract and blockchain types means the impact is judged,
  not the asset; testnet and mock files stay excluded.
