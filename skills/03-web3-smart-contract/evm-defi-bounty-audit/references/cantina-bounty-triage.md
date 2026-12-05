# Bounty triage (data extraction, ranking, paid history)

Use before choosing a Cantina target or paying a submission fee. Never trust the rendered page alone for status, rewards, or scope.

## Live inventory
- `GET https://cantina.xyz/api/v0/opportunities?status=live&limit=100` returns all live programs (bounties plus contests) in one response. Fields include `id`, `kind`, `timeframe.start/end`, `status`, `totalRewardPot`, `totalFindings`, `submissionFee`, `kycRequired`, `joined`, and `item.assetGroups`.
- The page advertises counts in `groups` (`currentBounties`, `currentCompetitions`). Reconcile the returned `items` count against those numbers before ranking.
- A bounty announced as upcoming can already be `live`. Check `timeframe.start` and `status` before setting any reminder or monitor.
- Rank by numeric signals, not by pot alone: `findings per day = totalFindings / days live`, pot size, program age, submission fee, and which severity tiers actually pay. Low findings/day plus a large pot is the strongest signal of an under-reported surface.
- Treat low findings/day as a prioritization hint, not evidence of an easy bug. A narrow scope, hard code, or unpaid severities produce the same signal.

## Scope and payout API
- `GET https://api.cantina.xyz/api/v0/bounties` needs no auth and returns `currencyCode`, `totalRewardPot`, `submissionFee`, and each `assetGroups` entry with exact `rewards`, `assets`, and the `Out-of-Scope Targets` description. Use it for caps, scope assets, and exclusions instead of scraping the rendered page.
- `GET https://api.cantina.xyz/api/v0/repositories/{repo_id}/findings` requires a signed-in researcher token. Public pages and the public API cannot check private findings, so duplicate checking is blocked until the operator logs in. State that limit before paying a submission fee.

## Instructions and rewards
- The HTML is Next.js streamed data. Join `self.__next_f.push([1,"..."])` chunks and JSON-decode each outer string. Long instruction text appears as a raw `NN:T<hex>,...` chunk, not a JSON-quoted string; extract from the chunk marker to the next chunk marker and unescape `\n` and `\"`.
- Some programs have no `assetGroups` or `rewards` in the API. Read the reward table from the instructions text before concluding a program does not pay. Cross-market and repeatable-attack caps also live only in the instructions.
- Build a known-issues checklist from the instructions before paying a fee. Audit reports named there are out of scope. Audit files present in the repo but absent from that list are reference-only until confirmed.
- Check `kycRequired` and `joined` before planning work; `restricted` means sign-in as a researcher is required.

## Paid history across platforms

Rank a shortlist by the platform's own paid figure before reading any code. Ceilings, pots, and reward tables are not history.

- **Immunefi**: the project page carries `performanceMetrics` in the streamed payload, double-escaped (`\\\"totalPaidAmount\\\":2749510.27,\\\"totalPaidReports\\\":49`). A regex anchored on the key alone fails because of the escaping; locate `totalPaidAmount` in the raw HTML and read the first number after the next colon, then the same for `totalPaidReports` and `maxBounty`. Fetch each finalist's page and tabulate the three. A program with no payouts reports 0 or omits the field, and that absence is the ranking signal.
- **Sherlock**: the scraped program state carries `payout`, which is the programme ceiling, not a paid total. Do not present it as paid history; take the paid figure from the contest or audit page.
- **Cantina**: neither the HTML nor the API payload exposes a paid total. Rank by findings/day, age, and paying severity tiers, and say plainly in the verdict that the paid total is unavailable instead of implying one.
- Paid history can invert a ranking made on testability. Re-rank before opening a lane and write the paid figures into the verdict, so the next session does not repeat the comparison or fall back to the cheap target.

## Sherlock bounty platform

- Live programs are at `https://app.sherlock.xyz/bug-bounties/<id>`; the old `audits.sherlock.xyz/bug-bounties/<id>` URL redirects through `/legacy/bug-bounty/<id>`. Read the program list at `/bug-bounties` when the old id is unknown.
- The page is server-rendered. `curl` the program HTML and regex every `0x[0-9a-fA-F]{40}` to recover the full scope set even when the Scope tab is virtualized. Dedupe the addresses and store a hash of the sorted set for a watchdog.
- Deposit is per severity on the submission form, not a platform constant. Read the `Severities it takes` block on the program page; the default is 250 USDC, but a program can set 10. Do not budget the default before checking.
- `Last updated` is metadata. Compare the scope address set, the detail text, and the known-issues list; a newer timestamp alone is not a scope change.

## On-chain cross-check
- Use the public market API for candidate asset addresses, paginate with `limit=100&skip=N`; `limit=1000` is rejected. Batch `eth_call` for getters such as `tokenPrice(address)` and `isRateLimited(address)` across all candidates, then report the exact counts.
- A zero hit for a configured price or flag is a live-state result, not a code-level vulnerability. Label it as a design observation unless an attacker-controlled loss path is demonstrated.
- When `debug_traceTransaction` is unavailable on public RPCs, replay the transaction with `cast run <tx> --rpc-url <archive-capable-rpc> --quick` and grep the trace for the internal call's decoded arguments. Blockscout v2 internal-transactions prove a call happened but their items omit `input`, so they cannot decode calldata. If neither path works, read the SDK or frontend that builds the data instead of claiming the calldata is absent or harmless. WHY: the parent transaction's calldata only shows the outer router call, so a contract-level conclusion needs the internal arguments from a replay or from the authoritative builder.
