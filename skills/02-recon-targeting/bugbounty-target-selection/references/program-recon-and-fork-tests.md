# Program recon and deployed-contract fork tests

## HackenProof public program-list filters (no login)

When a `dashboard.hackenproof.com/user/programs?...` link redirects to login,
reproduce its gates on the public list:
`https://hackenproof.com/programs?kyc=false&reputation=<N>`. The Requirements
popup exposes KYC (Any/Yes/No), PoC, Reputation points required (Up to N) and
Submission fee (Up to N); the URL updates with the applied params. Do this for
read-only target recon instead of asking the operator to log in. Login and
submission remain the operator's own work.

Pitfall: the public result count includes FINISHED and PAUSED programs.
Classify every card by its status badge and shortlist only LIVE ones. A headline
count of 158 can mean 20 submittable bounties.

Pitfall: the Hidden Gems carousel above the results reuses the same card class
as the real list. Scope extraction to the results wrapper, not the whole page,
or the first ten cards are duplicates outside the filtered set.

Pitfall: the title link's `innerText` carries only the program name. Payout,
paid, submission count and updated date are sibling nodes inside the surrounding
`<article>`. Extract from the card root and read the `<dt>/<dd>` pairs, otherwise
every numeric field comes back empty.

Browser extraction pattern: results cards are `<article>` nodes inside the
results `<div class="_wrapper_...">`. Read name from `h3`, status from the badge
span, updated date and submissions from `<dt>/<dd>` pairs, up-to and paid from
the payout `<dl>`, tags from `ul[aria-label=Tags] li`. Paginate with
`button[aria-label="Page N"]` and poll until the card-slug set changes before
scraping each page. Append each page to a JSONL file and aggregate after the
last page so a timeout does not lose earlier pages.

### Whole-list sweep from the SSR Nuxt payload (no browser)

For a platform-wide ranking, skip card scraping. `https://hackenproof.com/programs`
and `?page=N` embed the list in `<script id="__NUXT_DATA__">` as a devalue array.
One request per page returns ten programs with `slug`, `name`, `state`, `status`,
`startDate`, `lastUpdated`, `endDate`, `submittedReports`, `reward`, `rewardPaid`
and `tags.types/languages`. `total_items` and `next_page` live in the
`programs-api-bounty` object; loop pages until the collected count equals
`total_items` (332 items is 34 pages) and append each page to JSONL before
aggregating.

```python
import urllib.request, re, json
def payload(page):
    u = 'https://hackenproof.com/programs' + (f'?page={page}' if page > 1 else '')
    h = urllib.request.urlopen(urllib.request.Request(
        u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=45).read().decode('utf-8', 'ignore')
    d = json.loads(re.search(r'id="__NUXT_DATA__">(.*?)</script>', h, re.S).group(1))
    WRAP = {'ShallowReactive', 'Reactive', 'Ref', 'ShallowRef', 'Computed', 'Unwrap', 'Set', 'Map'}
    def rv(v):
        if isinstance(v, int) and not isinstance(v, bool) and 0 <= v < len(d): v = d[v]
        if isinstance(v, list):
            if v and isinstance(v[0], str) and v[0] in WRAP and len(v) == 2:
                return rv(v[1])
            return [rv(x) for x in v]
        if isinstance(v, dict): return {k: rv(x) for k, x in v.items()}
        return v
    return rv(d[0])['data']['programs-api-bounty']
```

Pitfall: devalue integers stored at an array slot are literal values, while
integers used as object fields or array elements are one-hop references.
Dereference exactly one hop; recursing into the returned integer reads an
unrelated slot and turns a report count of 59 into 35795. Python `bool` is a
subclass of `int`, so exclude booleans explicitly or a `True` chip resolves to
the wrong object.

Pitfall: unwrap `["Reactive", n]` and `["ShallowReactive", n]` before field
access, or the program list is a list and `['programs']` raises TypeError.

Pitfall: the public list is ordered by published date, so the first page is not
the newly updated set. Sort locally by parsed `lastUpdated` (`%d %b %Y`), and
classify `state` (`published`, `paused`) plus `status` (`PAUSED`, `NEW`, null)
before ranking; a paused program is not submittable.

Pitfall: the card's headline `reward` can exceed the program-page payload's
`maxReward`, so label which figure is quoted.

Confirm the gate on each finalist page from its own Nuxt payload object
containing `minReputation`, `kycRequired`, `kycRequiredForPayment`,
`pocRequired`, `submissionFee`, `maxReward`, `publishedDate` and `updatedAt`.
A null `minReputation` means no rep gate, not a zero shown on a card.

Pitfall: `lastUpdated` is a metadata field, not a per-asset scope date. A large
share of programs can share one date after a bulk platform refresh, and the
scope table has no Added-on column, so a "most updated scope" answer must say
the exact changed asset cannot be proven without a before/after snapshot. Pair
the ranking with `startDate` so refreshed old programs are not presented as new
listings.

Confirm each finalist's rep chip from raw HTML instead of trusting the filter:

```bash
curl -s -L -A 'Mozilla/5.0' "https://hackenproof.com/programs/<slug>" \
  | tr '\n' ' ' \
  | grep -oE '.{0,90}(points required|Reputation|KYC required|paid report).{0,90}' \
  | head -6
```

Pitfall: the filter cannot see free-text scope gates. Open the finalist page
and grep its rules for `KYC`, `paid report` and `access to the code` before
calling the program accessible.

### Targeted lookup for one protocol

The unfiltered `/programs` page renders only a featured subset (about 20 cards),
and `?search=<name>` is not applied server-side, so absence from that page is
not proof the protocol has no program. Guess the slug and fetch the page
directly: normalise the name to `[a-z0-9-]`, then try in order `<base>`,
`<base>-protocol`, `<first word>`, `<first-word>-protocol`,
`<first-word>-smart-contracts`. Most variants 404 immediately.

A hit contains `Program is:` in the raw HTML. Parse the header directly:

```python
rep = re.search(r"Reputation.*?(\d+)\s*points required", html, re.S)
poc = re.search(r"PoC.*?(Required|Not required)", html, re.S)
rewards = re.search(r"Total rewards:.*?\$([\d,]+)", html, re.S)
status = re.search(r"Program is:.*?<!--\[-->\s*([a-z ]+?)\s*<!--", html, re.S)
```

Report `(status, total rewards paid)` beside the advertised maximum: a live
program with `$0` total rewards after hundreds of submissions is a payout-history
signal the docs' headline cap does not override.

## HackerOne scope from the daily feed

When a HackerOne scope page renders an error shell or a text reader returns no
readable table, use the daily community feed instead of re-fetching the same
page. It carries the complete asset arrays plus per-asset rules.

```bash
curl -sSL 'https://raw.githubusercontent.com/arkadiyt/bounty-targets-data/main/data/hackerone_data.json' \
  -o h1_data.json
gh api 'repos/arkadiyt/bounty-targets-data/commits?path=data/hackerone_data.json&per_page=1' \
  --jq '.[0] | [.commit.committer.date, .sha[0:10]] | @tsv'
```

```python
import json
d = json.load(open('h1_data.json', encoding='utf-8'))
team = next(t for t in d if t['handle'] == '<slug>')
for side in ('in_scope', 'out_of_scope'):
    for a in team['targets'][side]:
        print(side, a['asset_identifier'], a['asset_type'],
              'bounty=', a['eligible_for_bounty'],
              'submit=', a['eligible_for_submission'],
              'max=', a['max_severity'])
```

The fields that change the verdict are `eligible_for_bounty` (payable),
`eligible_for_submission` (report intake), `max_severity`, and `instruction`
(staging suffixes, known issues, third-party ownership notes). Compare the
parsed in-scope count with the program page's own "Assets In Scope" chip: a
lower count means a parse or mirror-format problem, not a smaller scope.
Record the feed commit date in the note so a later session can separate a fresh
asset addition from a stale snapshot. Cross-check the prose rules on the
program page and its `policy_versions` diff; the JSON does not carry them.

Pitfall: `in_scope` alone is not a payout grant. A newly added asset can carry
`eligible_for_bounty: false` with `eligible_for_submission: true` and
`max_severity: none`. Label it submission-only and do not spend deep time on it
for a loss-of-funds-only operator.

Pitfall: named known-finding tables and "do not test" product lines live in the
policy prose and its version diff, not in the asset flags. Read them before
ranking a repo or host that appears in-scope: a technically valid bug in a named
known class is a rejection, not a finding.

Pitfall: headline reward posts can contradict each other on the same date, for
example the same cap described with and without user interaction. Quote the
maximum as discretionary and keep the conflicting wording beside it instead of
presenting a fixed tier.

## HackerOne duplicate risk from the directory GraphQL

The opportunity list is a Cloudflare SPA whose rendered cards omit the two fields
that predict duplicate risk. Read them from the same public GraphQL the directory
page uses. The POST needs `Origin` and `Referer` from `https://hackerone.com`; a
browser-impersonating client passes where a plain request 403s.

```python
q = """query D($n:Int,$o:FiltersTeamFilterOrder,$w:FiltersTeamFilterInput){
 teams(first:$n, secure_order_by:$o, where:$w){
  edges{node{handle name launched_at resolved_report_count base_bounty
   minimum_bounty_table_value average_bounty_lower_amount
   average_bounty_upper_amount submission_state state}}
 }
}"""
v = {"n": 100,
     "o": {"launched_at": {"_direction": "DESC"}},
     "w": {"offers_bounties": {"_eq": True}}}
```

Shape notes: `secure_order_by` values are input objects wrapping
`{_direction: DESC|ASC}`, not `{field, direction}`. `where` accepts
`offers_bounties`, `launched_at`, `submission_state`, `state`, `handle` and
`team_industry`. `__schema` introspection is disabled on this endpoint but
`__type(name:"...")` answers, which is how an input shape is recovered without
guessing. About 100 programs come back per request, enough to cover a year of
launches.

The per-team scope CSV is public and unauthenticated, and carries `created_at`
and `updated_at` per asset plus per-asset report counts on the rendered scope
table:

```
https://hackerone.com/teams/<handle>/assets/download_csv.csv
```

Use the CSV's OLDEST `created_at` to separate a genuinely new program from a
private program that just went public. Launch date alone lies: a team listed this
month can already show 100 or more resolved reports and a full leaderboard
because it ran privately for a year. Oldest asset date plus
`resolved_report_count` is the tell, and the fix is to rank the source-code assets
by their own per-asset resolved counts instead of program age.

Rank by duplicate risk, not by launch date:

| Signal | Low risk | High risk |
| --- | --- | --- |
| `resolved_report_count` | 0 to 5 | 100+ |
| oldest asset `created_at` | same program year | years earlier |
| per-asset resolved count on source code | 0 | spread across assets |
| thanks list | a handful of names | full leaderboard |

A low report count is not the same as an open field. Read the policy chips: a
Signal or reputation requirement can block a program with zero reports, and a
paid listing with no published minimum plus "this program does not offer
bounties" is a VDP sibling, watch-only.

Cron: the scheduler only accepts a script path relative to the Hermes scripts
directory, so put a two-line `.sh` wrapper there that `cd`s to the real script
and keep the real file under the audit tree. The diffing state is a JSON of
handle to last-seen counts; one sorted query per run makes the job silent when
nothing moved.

## Immunefi explore-page JSON prefilter

`https://immunefi.com/bug-bounty/` is a Next.js RSC page. The whole program list
lives inside one `self.__next_f.push([1,"..."])` chunk, not in plain HTML JSON.
`html.unescape` alone leaves the key escaped, so a search for `"bounties"` misses.
Extract the chunk, JSON-decode it, normalize the remaining escapes, then
bracket-match the plain array:

```python
import re, json

chunks = re.findall(r'self\.__next_f\.push\(\[1,(".*?")\]\)', h, re.S)
blob = ''.join(json.loads(c) for c in chunks)
b = chr(92)
blob = blob.replace(b + '"', '"').replace(b + b, b)

def match_array(s, start):
    depth = 0; i = start; instr = False; esc = False
    while i < len(s):
        c = s[i]
        if instr:
            if esc: esc = False
            elif c == b: esc = True
            elif c == '"': instr = False
        else:
            if c == '"': instr = True
            elif c == '[': depth += 1
            elif c == ']':
                depth -= 1
                if depth == 0: return i
        i += 1
    raise ValueError('unbalanced')

i = blob.find('"bounties":')
st = blob.find('[', i)
bounties = json.loads(blob[st:match_array(blob, st) + 1])
```

Per-program fields worth filtering on: `slug`, `project`, `launchDate`,
`updatedDate`, `kyc`, `maxBounty`, `proofOfConceptType`, `isPayToSubmit`,
`payToSubmitFeeUsdc`, `features`, `tags.language`, `tags.ecosystem`,
`performanceMetrics.totalPaidAmount`, `vaultBalance`, `pausedAt`,
`inviteOnly`. Use these to shortlist by code/program freshness, toolchain fit,
KYC, payout size and submission cost before opening individual information and
scope pages.

Pitfall: `updatedDate` is bulk-refreshed across nearly the whole list, so it cannot rank scope freshness:
over a hundred smart-contract programs can share a date inside one week. Sort by `launchDate` for
program age, and read repo commit history for code freshness.

Pitfall: `tags.featured` "Launched Recently" is stale marketing metadata and still appears on programs
listed years ago. Never treat it as a freshness signal; `launchDate` is the only date field that holds.

Pitfall: `audits` and `pocPerTypeAndSeverity` are usually null in the explore JSON, so audit depth has
to come from the program page's Audits section or the audit repo tree, not from this prefilter.

Pitfall: paginated third-party trackers show only a slice of programs and can
be a page behind. The explore-page JSON gives the full set in one fetch, so use
it first and reserve page-by-page reading for finalists.

Pitfall: `vaultBalance` and `totalPaidAmount` are often null. `vaultBalance` is
populated only for programs tagged `Vaults`; a blank TVL elsewhere is missing
data, not zero. That means payout history is not verifiable from this data;
state that plainly instead of implying a program pays just because it is listed
on a strong platform.

Pitfall: the rendered table shows only the first ~10 rows even when the header
says "View 151 Bounties"; never infer the program count from the table. The JSON
array is the full set.

Pitfall: `proofOfConceptType` carries subtypes (`required`, `runnable`,
`step_by_step`) and disagrees with the page tags for a few programs. Use
`tags.general` containing `PoC Required` for the platform's own PoC filter, and
`KYC Required` / `KYC Not Required` for KYC.

### Audit depth and post-audit commits

Two commands settle whether a finalist is already picked over:

```bash
gh api repos/<org>/<audits-repo>/git/trees/<branch>?recursive=1 --jq '.tree[].path' | grep -i <protocol>
gh api "repos/<org>/<repo>/commits?per_page=12" --jq '.[] | [.commit.author.date[0:16], .commit.message | split("\n")[0][0:80]] | @tsv'
```

Count distinct audit firms rather than PDFs: one tag carrying eight firms is a verified-negative machine
and ranks below a fresher program with two. When the repo publishes "audited code" tags, list the
commits after the newest audit date; each one is fresh surface. Fetch a single commit's patch with
`gh api repos/<org>/<repo>/commits/<sha>` and read `.files[].patch`, because the message alone does not
say whether the change is a logic rewrite or a formatting fix. Then confirm the deployed instance runs
the tag you are about to audit; a PoC against HEAD is unpaid when mainnet runs an older tag.

## Immunefi scope and information payloads

The scope page carries the COMPLETE asset list inside the same RSC blob, so no
category tab or `Show all` click is needed. Unescape the blob as above, then
bracket-match `"assets":[`:

```python
i = blob.find('"assets":[')
st = blob.find('[', i)
assets = json.loads(blob[st:match_array(blob, st) + 1], strict=False)
```

Per asset: `type` (`blockchain_dlt` / `smart_contract` /
`websites_and_applications`), `url`, `description` (display name), `addedAt`
(the per-asset "Added on"), `isPrimacyOfImpact`, `isSafeHarbor`, `fund`.
`strict=False` matters: free-text impact descriptions carry raw control
characters and a strict `json.loads` raises after 200 chars. Sort by `addedAt`
and `isPrimacyOfImpact`: a program listed in February can add eight Solidity
addresses in July and a token in September, and those later arrivals are the
fresh surface.

The information page adds two structures the explore JSON does not have:

- `programImpacts`: array of `{severity, assetType, description,
  isEligibleForRewardByImpact, discretionaryRewardAmount}`. Filter by
  `assetType` for the slice your toolchain can hunt; read every non-null
  `discretionaryRewardAmount` (fixed High payouts hide there).
- the longest `N:T<hex>,` text chunk holds the prose reward formulas ("10% of
  funds directly affected, capped at USD X, minimum Y"), the repeatable-attack
  reduction, the per-component out-of-scope list and the SLA table.

Pitfall: the funding math lives in that prose, not in `maxBounty`. A headline
`maxBounty` can belong to one component while the slice you can actually hunt
pays a fraction of funds at risk with a floor and a much lower cap. Quote the
formula for YOUR asset type, not the program maximum.

Pitfall: a platform page can carry copy-paste residue from another program
(the SLA block naming a different project). Treat the numbers as real and the
hygiene as a signal, not as grounds to dismiss the program.

## Rank a whole platform by scope freshness

When the ask is "the most recently updated programs", `updatedDate` is a bulk
metadata refresh and cannot answer it. Fetch each program's scope page and rank
by the newest per-asset `addedAt`. The scope page serves the RSC payload to a
plain request with a browser User-Agent, so no browser is needed:

```python
h = urllib.request.urlopen(urllib.request.Request(
    f"https://immunefi.com/bug-bounty/{slug}/scope/", headers={'User-Agent': 'Mozilla/5.0 ...'}),
    timeout=40).read().decode('utf-8', 'ignore')
# then the same chunk -> blob -> '"assets":[' bracket-match as above
```

Budget and cache: one full sweep is ~150 requests, roughly 1s each. Batch about
60 per call, sleep 0.4-0.5s between requests, retry a 429 twice after a 3s pause,
and rewrite the whole per-slug cache to a JSON file after every batch so a
5-minute call timeout never loses earlier pages. Skip programs with a non-null
`pausedAt` before fetching.

Classify each program before quoting it:

- **The newest `addedAt` is often not a contract.** A website, docs or DApp asset
  can carry the latest date, so count `type == "smart_contract"` separately and
  name the newest smart-contract asset. Reporting a web asset as fresh scope
  misleads on toolchain fit.
- **`smart_contract` covers deployed addresses AND repo links.** Build a small
  host map: `etherscan/basescan/arbiscan/bscscan/polygonscan/blockscout/*scan`
  plus protocol explorers = EVM; `solscan`/`explorer.solana` = Solana;
  `explorer.hiro.so` = Stacks/Clarity; `moveregistry.com` = Sui Move;
  `github.com` = repo scope whose real language needs `gh api repos/<o>/<r>/languages`.
  Without it a Clarity or Move program looks like a normal Solidity listing.
- **Scope date and `launchDate` answer different questions.** A program can add
  scope before its listing date, so the newest asset can predate launch. State
  both; do not merge them into one "updated" claim.
- **`programImpacts` amounts are usually null**, so severity tiers still have to
  come from the prose reward chunk. The explore `maxBounty` stays a headline, not
  the payout for the slice that gets hunted.

Present the ranked table with: max bounty, smart-contract asset count, the
newest date plus how many assets arrived then, toolchain, KYC and submit fee.
Mark the rows outside the operator's toolchain explicitly and offer the next EVM
or Solana entries from the same ranking so the ask is answered without a second
round trip.

### HackerOne: rank by scope `created_at` from the directory GraphQL

The anonymous GraphQL endpoint accepts a scope sweep without login. Send a full
desktop browser User-Agent: a short `Mozilla/5.0` gets a Cloudflare challenge
instead of JSON. Page the public opportunities first (size 100), then query each
team's scopes. The opportunity query:

```graphql
query DiscoveryQuery($query: OpportunitiesQuery!, $filter: QueryInput!,
                     $from: Int, $size: Int, $sort: [SortInput!]) {
  opportunities_search(query: $query, filter: $filter, from: $from,
                       size: $size, sort: $sort) {
    total_count
    nodes { ... on OpportunityDocument {
      id handle name offers_bounties last_updated_at state submission_state
      minimum_bounty_table_value maximum_bounty_table_value
      structured_scope_stats resolved_report_count
    } }
  }
}
```

Variables: `{"query": {}, "filter": {}, "from": 0, "size": 100,
"sort": [{"field": "last_updated_at", "direction": "DESC"}]}`. `size` caps at
100; paginate with `from` until `total_count`. Dedupe by handle: a 449-row
total reduced to 445 unique handles in one sweep, so the headline count is not
the unique program count. The `sort` value is a LIST of
`{field, direction}` objects, and the field name is `last_updated_at`; a wrong
field such as `updated_at` returns the generic "Something went wrong processing
your request" error with no schema hint, so do not read that error as a broken
endpoint.

The team scope query:

```graphql
query ScopeQ($h: String!) {
  team(handle: $h) {
    structured_scopes(first: 10, archived: false,
      order_by: {field: created_at, direction: DESC}) {
      total_count
      nodes { asset_type asset_identifier created_at eligible_for_bounty
              eligible_for_submission max_severity }
    }
  }
}
```

`structured_scopes` accepts `order_by.field: created_at` but NOT `updated_at`
(an `updated_at` value returns an invalid-value error). `last_updated_at` on
`OpportunityDocument` can lag scope edits by weeks, so use it only as a
first-cut sort. Rank the final table by the newest scope where both
`eligible_for_submission` and `eligible_for_bounty` are true. The newest asset
is often watch-only (a login or docs URL), so skip it and take the newest
payable one. Filter the search to `offers_bounties` when the operator only
wants paid programs, and name the VDP rows separately.

The sweep is cheap: four workers handled roughly 450 team queries in about 30
seconds with no 429. Cache every team response to JSON before formatting. Treat
the ranking as a changed-surface map, not a hunting queue: run the workspace
ledger and verdict register before naming a row as fresh.

Pitfall: `first: 3` is not enough to decide a team has no fresh payable scope.
The newest three assets can all be watch-only (docs, login hosts, acquisitions),
so when none carries both flags, re-query that team with `first: 10` to `15`
before excluding it. A payable asset can sit one or two rows below the visible
cut and still be the freshest surface on the program.

### HackerOne policy history and merge detection

`https://hackerone.com/<handle>/policy_versions` returns the full policy
history as JSON without login. Read `new_policy`, `target_signal`, and
`timestamp`, then diff consecutive entries. This exposes a program merge
("Merging X and Y programs") before it is obvious in the rendered policy, the
exact version where a product moved from out-of-scope to in-scope, and any
target-signal or safe-harbor change.

Do not treat a fresh scope as fresh hunting ground until that history shows
where the asset came from. A merge inherits the other program's report corpus,
so duplicate risk is high on day one even when the asset timestamp is new.

### HackerOne program deep-dive: policy, bounty table, scope map

After a program survives selection, one GraphQL call returns the policy prose,
the reward table, and every structured asset. Fetch it before writing the
deep-dive:

```graphql
query TeamPolicy($h: String!) {
  team(handle: $h) {
    id name handle
    policy
    bounty_table {
      low_label medium_label high_label critical_label use_range
      bounty_table_rows(first: 100) {
        edges { node {
          name low medium high critical
          low_minimum medium_minimum high_minimum critical_minimum
          structured_scope { asset_identifier }
        } }
      }
    }
    structured_scopes(first: 100, archived: false,
      order_by: {field: created_at, direction: DESC}) {
      total_count
      nodes { asset_type asset_identifier created_at
              eligible_for_bounty eligible_for_submission max_severity }
    }
  }
}
```

`policy` is the full program-rules prose, often 10 KB or more; save it to a
file and read the "Ineligible/Known Issues" section first. `bounty_table_rows`
are per asset group, and `structured_scope.asset_identifier` is the group
label, not an asset. Map each group to the policy's named asset family before
quoting a payout. Snapshot stats come from the opportunity node
(`resolved_report_count`, `awarded_report_count`, `awarded_reporter_count`,
`cached_response_efficiency_percentage`, `first_response_time`); signal and
safe-harbor flags come from `team { signal_requirements_setting { target_signal }
declarative_policy { protected_by_gold_standard_safe_harbor } }`.

Deliver one durable markdown per program with five sections:

1. Snapshot: state, scope count, bounty range, resolved/awarded reports,
   response efficiency, signal gate, IDV, safe harbor, disclosure.
2. Scope map: group by product/family; mark each asset eligible, watch-only,
   or ambiguous; include `created_at`, max severity, and type.
3. Rules: reward table, fixed payouts, report requirements, SLA, duplicate
   rule, test plan, and every scope ambiguity.
4. Known issues: the policy's exclusion list plus public CVEs, advisories and
   research. Search the vendor's GitHub security advisories and NVD for the
   product and its renamed/acquired components; a public CVE is a known issue
   even when the policy is silent. Separate "already burned" from "still open".
5. Hypotheses: ranked, each with asset, first test, payout tier, and rejection
   risk. A hypothesis without a first test is a wish list.

Pitfall: the policy prose and the structured assets can disagree. A product can
be named in the prose as part of the family while the only matching executable
asset carries `eligible_for_bounty: false`. Treat the flag as payment truth,
quote the prose, and flag the ambiguity; do not anchor the report on the
ineligible asset.

Pitfall: a fresh asset can land in a lower-paying group. Read the bounty row's
group label and the policy's family definition; a critical on the new asset can
pay a fraction of a critical on the old asset.

### HackerOne disclosed reports for a team

Read disclosed reports for a team through the search index:

```graphql
query H($q: String!, $from: Int, $size: Int, $sort: SortInput!) {
  search(index: CompleteHacktivityReportIndex, query_string: $q,
         from: $from, size: $size, sort: $sort) {
    total_count
    nodes { ... on HacktivityDocument {
      severity_rating disclosed total_awarded_amount
      report { _id title url disclosed_at }
      team { handle name }
    } }
  }
}
```

Variables: `{"q": "team_handle:<handle>", "from": 0, "size": 100,
"sort": {"field": "disclosed_at", "direction": "DESC"}}`. `sort` is a single
object here, not a list; `submitted_at` is not sortable. A long-running program
returns its whole historical corpus, so filter `disclosed: true` or read titles
before treating an old report as current product prior art.

## Fresh-program survey and escaped JSON snapshots

For a fast launched-recently survey, import the local `bugbounty_monitor.py` as a
module and call `parse_ssr_rows(fetch(SCAN_URL.format(plat[0], '')))` for every
platform. `PLATFORMS` entries are tuples, so use `plat[0]`; passing the tuple
to `.get` fails. Dedupe by slug before ranking.

Some platform pages, notably Sherlock bug-bounty pages, embed the full program
object in the HTML as escaped JSON. Find the blob around the escaped payout key
(`\\"payout\\":`), bracket-match it, then unescape `\\"` to `"`. The object
carries exact reward tiers, per-severity deposit amounts, update timestamps and
the complete scope address list with display names. Transcribe those addresses
into a scope-guard file instead of scraping the rendered table; the table may
be client-side and incomplete. Map network names such as `ETHEREUM` and
`ARBITRUM` to chain ids, put addresses only under In Scope, and keep reward and
policy prose under Special Rules.

Pitfall: a program's reward may be paid directly by the protocol in its own
token rather than from platform escrow. Name that counterparty and asset in the
vetting note; platform triage is not a payment guarantee.

## Sherlock post-launch bounties: public listing cards behind a login wall

Only the singular program route and the audit-engine backend are gated. The audit-engine routes exist (`api-audit-engine.sherlock.xyz` plus `/v1/bug-bounty/programs` and `/v1/bug-bounty/programs/{number}`), but an anonymous request returns HTTP 200 with `{"error":"Sign in to use the studio.","code":"unauthenticated"}`, so read the body instead of treating a 200 as data.

The plural detail route is anonymous. The public listing links each program to `https://app.sherlock.xyz/bug-bounties/<n>`, and that page renders the program without a session. Drive it in a browser and read `document.body.innerText`. The Scope tab is a `<button>` whose exact text is `Scope`, not an anchor: a text-matched anchor click goes to `/bug-bounty/reports` and the sign-in page. Click the button, wait for the URL to become `?tab=scope`, then read the text again; the panel lists `Repositories` as `owner/repo` and `branch @ shortsha`. The Details tab carries the reward table, severity definition, general notes, known issues, audits and chains.

The anonymous source for the program list is the public listing page. It server-renders one JSON card per program inside the RSC payload; unescape the `"` pairs and regex each card:

```python
import re, json, urllib.request
h = urllib.request.urlopen(urllib.request.Request(
    "https://app.sherlock.xyz/bug-bounties",
    headers={"User-Agent": "Mozilla/5.0"}), timeout=40).read().decode("utf-8", "replace")
raw = h.replace(chr(92) + '"', '"')
cards = [json.loads(m.group(0)) for m in
         re.finditer(r'\{"number":(\d+),"title":"[^"]*".*?"logo_url":"[^"]*"\}', raw)]
```

Each card carries `number`, `title`, `max_payout_cents`, `display_currency`,
`live_since`, `last_updated`, `ready` and `severities[]` with
`deposit_amount_cents`. That covers payout, accepted tiers, deposit and
page-update date for every program in one fetch; per-program prose and scope are on the plural detail route above. A detail page whose title renders `null Bug Bounty`
is a stale ID from before the migration, not a live program.

When the plural route is unavailable (an old ID or a removed program), two aggregators fill the gap without login:
`bbradar.io/program/Sherlock:bounty-<n>` records the in-scope target count, a
dated snapshot and 7-day scope movement (+N/-N), and
`bugbounty.fyi/programs/<slug>` mirrors the last policy text, scope list and
deposit/severity chips. Both lag the live page and can still link the dead old
URL, so quote the snapshot date and treat them as leads, not scope truth.

With a signed-in session the detail object adds the full `description` prose (reward table, severity examples, eligibility, AI clause,
disclosure rules) plus:

- `severities[]`: `{severity, deposit_amount_cents}` per tier.
- `scope.contracts[]`: `network`, `address`, `display_name`, plus optional
  `audited_repo_name` / `audited_commit_hash` / `audited_file_path`.
- `scope.repos[]`: `repo_name`, `branch_name`, `commit_hash` and `files[]`, the
  explicit per-file allowlist. Bucket the list by crate to size the surface
  before cloning anything.
- `invite_only`, `deposit_exempt`, `ready`, `submission_severity_notice`.

Program numbers change with a platform migration: an old
`audits.sherlock.xyz/bug-bounties/<id>` does not keep that number on
`app.sherlock.xyz/bug-bounty/programs/<n>`. Resolve the mapping from the page
redirect or an aggregator that logs the move, and re-read the new payload
instead of reusing the old scope note.

Deposit economics live in the platform docs, not the program JSON. The default
is 250 USDC native on Polygon (`0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359`).
Refunds are generous: valid, duplicate, already-known and ordinary-invalid
reports all refund; only spam, AI-generated or low-quality reports and rule
breaches (live-network testing, early disclosure) forfeit. On programs reviewed
by an outside triager the deposit instead goes to that triager. So the deposit
is a capital lock, not a per-report fee, and the clause to price is the AI one.

Scope pin versus release: the Scope tab pins a `commit_hash` per repo while the
eligibility prose often requires the latest release running on a live network
and names the release tag. Measure the gap before auditing:

```bash
gh api 'repos/<org>/<repo>/compare/<pin>...<branch>' --jq '{ahead:.ahead_by, behind:.behind_by, files:(.files|length)}'
gh api 'repos/<org>/<repo>/releases?per_page=10' --jq '.[] | [.tag_name, .published_at, .prerelease] | @tsv'
gh api 'repos/<org>/<repo>/releases/tags/<tag>' --jq '.body'   # protocol version, live-network dates
```

Audit the release tag, cite the tag and the pin, and treat any fix already in a
public commit as ineligible even when it is not deployed. A file allowlist is
not the package boundary either: a Move or framework package named only by
address stays payable when the list carries no source file for it, so audit the
deployed package and cite the address.

## Cantina list API and streamed RSC payloads

Ranking a whole platform? Use its own list API rather than lazy-loaded cards.
The Cantina client calls `GET /api/v0/opportunities` on the same origin (empty
baseUrl):

```bash
curl -s 'https://cantina.xyz/api/v0/opportunities?status=live&limit=100'
```

That returns `groups` (currentBounties/currentCompetitions), aggregate stats and
`items[]`; `limit=100` returns all live programs, not the ten the UI first loads.
`kind` separates `public_bounty`, `private_bounty`, `public_contest`.

Discover the same endpoint on another Next.js app by extracting every
`<script src="/_next/static/chunks/...">` from the page, downloading the chunks
and grepping for the client method name (for example `listOpportunities`) to read
its `path:` and `method:`. Download with Python urllib, not a shell xargs loop:
App Router chunk paths contain parentheses from route groups and break `sh -c`.

A single bounty page carries the full program object in the streamed RSC payload:

```python
import re, json
chunks = re.findall(r'self\.__next_f\.push\(\[1,(".*?")\]\)', html, re.S)
blob = ''.join(json.loads(c) for c in chunks)
b = chr(92)
blob = blob.replace(b + '"', '"').replace(b + b, b)   # chunks can be double-escaped
```

Fields worth reading: `timeframe.start/end`, `status`, `totalFindings`,
`totalRewardPot`, `submissionFee`, `kycRequired`, `joined`, `createdAt`,
`assetGroups[].rewards[].maxReward` and `assetGroups[].outOfScope`.

Pitfall: rendered text alone can hide status. A page telling the researcher to
sign in can still be `status: live` with a start date years back. Read `status`
and `timeframe` from the payload or API before saying a bounty has not started.

Pitfall: when brace-matching an object out of an RSC blob, the nearest UUID
before the target key is often a nested object (company, asset group). Iterate
candidate starts backwards and keep the match whose text contains the key.

Pitfall: aggregate `maxReward` across in-scope asset groups and skip
`outOfScope: true`. Reading only `assetGroups[0]` reports empty tiers for
programs whose first group is the default out-of-scope group. Empty tiers in the
API mean unknown, not no payout; label them that way.

## Program rules in the streamed payload

The bounty object and its instruction text are separate stream chunks. Rules,
reward tables, out-of-scope lists and AI clauses arrive as plain-text chunks
marked `N:T<hex>,<text>` rather than as JSON strings, so the object-extraction
regex will not find them. Extract them from the unescaped blob with:

```python
parts = []
for m in re.finditer(r'\b(\d{1,4}):T[0-9a-f]+,', blob):
    start = m.end()
    nxt = re.search(r'\b\d{1,4}:[T\[]', blob[start:])
    end = start + (nxt.start() if nxt else len(blob) - start)
    parts.append(blob[start:end])
text = max(parts, key=len).replace(chr(92) + 'n', chr(10)).replace(chr(92) + '"', '"')
```

Pitfall: some programs expose no `assetGroups` or `rewards` in the API at all;
the only authoritative reward table is inside that instruction text. Search it
before calling a tier unknown or unpaid. Likewise the in-scope surface type comes
from asset group names/descriptions, not from the pot or the program title.

## CertiK Hunt public API and account gate

This platform gates at the account level, but its public JSON routes still
expose the catalog and the gate state. Vet from those instead of the marketing
page:

```bash
curl -s https://hunt.certik.com/api/programs
curl -s https://hunt.certik.com/api/programs/<slug>
curl -s https://hunt.certik.com/api/challenges
curl -sL 'https://hunt.certik.com/explore/<slug>?tab=scope'
curl -sL https://hunt.certik.com/docs/getting-started
```

The list route returns `maxBounty`, `poolTotal`, `escrowed`, `kycRequired`,
`pocRequired`, `severityRewards`, `assetsInScope`, `assetCount`, `findings12mo`,
`paidYtd`, `publicMetrics`, `liveSince`, `skills` and `assetTypeBadges`. The
detail route adds `program`, `accessed` and `publicSections` with `rewards`,
`scope` and `rules` booleans. All three false means the public figure is
marketing only, and the rendered page then shows "Locked" panels plus a
banner saying the researcher cannot submit to that program yet. `poolTotal:
null` beside a non-null `maxBounty` means a per-report cap, not a shared pot;
quote it as max bounty.

Levels are Challenger (challenges only), Sentinel (program detail) and
Vanguard (report submission). New accounts and manual invite codes start at
Challenger, promotions are manual and no automatic threshold is published.
The application route is `/apply?program=<slug>` and asks for a name, a
verified CertiK email, Telegram/X handles, a GitHub/Immunefi/HackerOne/Code4rena
profile and optional ranking. Tell the operator to apply for the highest rung
with a track record; account-side submission stays with them.

Draft that application as field values, not an essay: the form has no free-text
field, so the ranking line is the only place ability is visible. Fill it with
reproducible evidence (a public harness with measured precision and recall, a
fork PoC for a drafted report) and never state a payout the linked profile
cannot confirm. The reviewer opens every link, and one invented number voids the
application. If approval lands on the lowest rung and no challenge is open to
climb it, reply on the approval thread asking for the rung that precedes
submission, quoting those same links: with the challenge ladder empty, that ask
is the only lever.

Pitfall: `lifecycleStatus: "live"` on a challenge can coexist with a past
`endsAt` and `submissionsClosed: true`. Read the close timestamp and the flag,
not the status string, before telling the operator a challenge can lift them
a rung.

Pitfall: marketing homepage hero cards can render a countdown and an "Enter
challenge" button as static elements (`stage-mock-button`) with no live data
behind them. Confirm any open challenge against `/api/challenges`.

## Mantis public bounty enumeration

`mcp__mantis__list_bounties` with `asset_type: "smart_contract"` and
`status: "published"` returns the published on-chain set; do not trust aggregator
counts for this platform. A large result is spilled to a file, so parse the saved
JSON with a small script and print only name, slug, status, updatedAt,
`org.verified`, rewards, and assets instead of re-requesting the same API. Use
`assets[].inScope` and each asset's `notes` (contract name, chain id, explorer URL)
to build the scope-guard file, and read `description` for audits, known issues and
severity criteria before ranking. A program can be published but belong to an org
already closed on another slug, so match by the exact slug and asset list before
carrying any prior verdict over.

## Fork-test recipe for a deployed target

1. Pin a recent block and pick an archive-capable RPC. Verify with one
   `eth_getBalance` at the pinned block before writing any test. The public
   publicnode endpoint can refuse historical reads; a public archive endpoint
   such as `https://eth-mainnet.public.blastapi.io` answers without a key.
2. Pull verified source and ABI from Blockscout API v2
   (`https://eth.blockscout.com/api/v2/smart-contracts/<address>`). Read the
   exact function signatures, constants and epoch lengths from source. Never
   guess selectors or parameter order for the test interfaces.
3. Find funding sources from `https://eth.blockscout.com/api/v2/tokens/<addr>/holders`.
   Screen each candidate with `eth_getCode`: a top holder is often a contract
   with no plain `transfer`, so pranking it silently fails. Pick an EOA holding
   the token with a little native balance for gas.
4. Declare minimal Solidity interfaces in the test file and call the cheatcode
   interface at `0x7109709ECfa91a80626fF3989D68f67F5b1DD12D`. This avoids a
   forge-std install and keeps the harness self-contained.
5. Fund test users with `vm.prank(whale); token.transfer(user, amount)` followed
   by `approve` on the target. Do not patch storage slots when a whale transfer
   reproduces real balances.
6. Assert expected reverts with `try ... catch` on the pranked call. Custom-error
   selectors are easy to mistype on a first pass, and try/catch survives that.
7. For time-dependent logic, `vm.warp` to epoch boundaries computed from the
   contract's own epoch length, not arbitrary offsets. End-of-epoch accounting
   frequently needs one more deposit or checkpoint to advance `lastTokenTime`
   before the final epoch becomes claimable; warp past that boundary again.
8. Run `forge test -vv` after exporting the Foundry bin directory onto PATH,
   because the bare `forge` on this host is a different CLI. Keep the test
   project under the durable audit tree, not in a pruned scratch directory.
9. Write a TRACE file containing the RPC, pinned block, forge version, each
   test's purpose and result, and the exact remaining untested edges. Record a
   verified-negative with the test count so a later session does not repeat the
   same campaign.

Pitfall: keep optional `foundry.toml` keys minimal. Newer Foundry rejects a
string value for `cache` during config parsing, before any compilation starts.

Pitfall: a documented stale value in a contract is still a behaviour to verify,
not a dismissal. When source comments admit a limitation such as stale committed
balance or zero-supply epoch allocation, test whether an unprivileged actor can
turn it into a loss above the program's floor; if the failing fill or claim
reverts atomically, report it as a documented limitation rather than a payable
finding.

Non-Ethereum EVM chains follow the same recipe. Rootstock (RSK) is chain id 30;
`https://public-node.rsk.co` and `https://mycrypto.rsk.co` both answer
`eth_chainId`, and `https://rootstock.blockscout.com/api/v2/{smart-contracts,addresses,tokens}/<hash>`
serves verified source, `coin_balance` and token balances without a key. Read
balances from the in-scope PROXY address: the implementation holds no funds, so
its balance is never the funds at risk.

## Confirm a scope asset is Live before selecting it

An asset added to the scope page is not necessarily deployed. For an address
scope, one `cast code <addr> --rpc-url <rpc>` per entry settles whether code
exists (a return longer than `0x` means deployed); it does not prove the
instance holds funds or is wired into the live proxy. Check three
things: the scope entry's pinned repo (a private `*-dev` repository whose public
link 404s is a red flag), the protocol's own deployment manifests across every
listed network, and a deploy script that only *prepares* an address rather than
proving execution. Absence from every first-party manifest plus a private-repo
pin means the asset is "Latest audited": record it as not yet PoC-able and move
to the next finalist. A QA audit report for the file also does not establish
deployment. Third-party notes that call the change a scope delta with unknown
runtime identity are corroboration, not the primary source.

When the scope is a list of repositories rather than addresses, the burden moves to you: find the
deployed instance from the protocol's docs or address book and confirm its code matches the pinned tag
or commit. Repo-only scope plus an "issues in code that is not deployed are out of scope" clause means
a correct PoC against a branch mainnet does not run is unpaid.

## Deployment-manifest addresses may be uninitialized implementations

Factory-based protocols publish implementation or template addresses in their
sdk deployment files. Before treating one as a fork target, read back a few
initializer-dependent getters (`name()`, `symbol()`, `owner()`, fee handler,
valuation handler, `asset()`, last request id). All-zero or empty returns mean
you are looking at an uninitialized implementation, not the stateful instance.
Why: the real per-fund proxy is created later by the factory and is the only
address that holds user funds. Find it from factory deployment events or the
protocol's fund registry, then repeat the state reads and the fork on that
proxy. Reading source from the implementation address stays valid; reading
state from it does not.

## Event-log recon RPC caps observed on this host

When Blockscout rate-limits a logs endpoint with 429, `https://rpc.mevblocker.io`
accepts `eth_getLogs` in 10,000-block chunks and survived an 8-worker threaded
scan from block 25,000,000 to head. It then returned 429 after several hundred
requests, so use it for bounded chunked scans, not as an unlimited fallback.
Other observed limits: publicnode 403 on historical reads, drpc 100 blocks,
blastapi 10 blocks, Ankr requires an API key, arb1 mainnet RPC accepted a
2,000,000-block window. Chunk to each provider's real cap and aggregate logs
from a file so a timeout does not lose earlier pages.
