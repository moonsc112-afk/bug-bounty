# HackenProof catalog-wide discovery

Use when the question is "which programs can I submit to" rather than "what changed in this program". The public catalog is readable without login; the dashboard is not.

## 1. Enumerate the catalog

Fetch `https://hackenproof.com/programs?page=N` with a normal browser User-Agent and parse the `__NUXT_DATA__` payload exactly as in SKILL.md. The payload key is `programs-api-bounty`; its dict has:

- `programs`: list of 10 program summaries per page
- `total_items`: total program count
- `next_page`: next page number, or null on the last page
- `filter_attributes`: client-side filter names, not working URL parameters

Each summary carries `slug`, `name`, `status`, `submittedReports`, `reward` (headline max), `rewardPaid`, `tags`, `isAudit`, `startDate`, `endDate`. Paginate until `next_page` is null and dedupe by slug.

Do not trust query parameters such as `?reputation_up_to=80` or `?with_languages=Move` to filter the catalog. They do not change `total_items`; the app filters client-side. Fetch all pages and filter locally.

## 2. Narrow by asset type

`tags.types` is a list of lowercase labels such as `smart contract`, `web`, `apps`, `blockchain`. Keep the programs whose `tags.types` contains `smart contract`. The same summary's `tags.languages` and `tags.platforms` are useful for matching the operator's stack (Solidity, Rust, Move, SUI, Solana).

`status` in the summary is often `-1`; do not filter on it. The authoritative status is on the program page.

## 3. Fetch each program page for gates

Use the per-program parser from SKILL.md and read `minReputation`, `status`, `pocRequired`, `kycRequired`, `kycRequiredForPayment`, `submissionFee`, `maxReward`, `totalRewards`, `submittedReports`, and the `scopes` list. `minReputation` null or absent means no gate; parse strings defensively.

Eligibility filter for a rep-climb shortlist:

- `endDate` is null (unending) or in the future, AND the program page's rendered
  status line says "active now". Do not trust the payload `status` field alone:
  it is commonly `-1`, can read `LIVE` on a page marked FINISHED or PAUSED, and
  `NEW`/`PAUSED` programs are not submittable. Check every finalist page.
- `minReputation <= current reputation`
- at least one in-scope entry whose scope title is a code/smart-contract target, not only web/apps
- every file you intend to audit is absent from the page's OUT OF SCOPE tab. A
  repo-level scope URL can exclude specific files inside that repo (periphery
  staking, rewarders, testnet folders); an excluded file is not payable even
  when the repo root is in scope.

## 4. Rank for reputation, not headline size

Score by evidence and odds, not by `maxReward` alone:

1. `totalRewards > 0` (paid history) or a credible low-competition program with a public repo
2. low `submittedReports` relative to the size of the scope
3. no `submissionFee` or a small one
4. `pocRequired` false or a scope the operator can actually PoC
5. language/platform fit

A program with hundreds of reports and $0 paid is unproven however large the maximum. A program with tens of reports and a small but already-paid total is a better rep bet. Keep the table columns: program, rep gate, paid total, fee, reports, max, language, PoC/KYC, note.

Reputation is awarded per resolved report: Low +10, Medium +30, High +50,
Critical +100 (Informative +2, Duplicate +5). A 20-point gate gap therefore needs
one Medium, not a Critical. Before hunting a report for a small gap, check the
free profile bonus: avatar +30, country +10, bio +20, social +20 (up to 80). If
the operator's reputation already equals the profile maximum, that path is
exhausted and a resolved report is the only way up. Prefer a low-competition
live program with an accessible file over a large program with a high gate.

## Pitfalls

- A program listed under smart contracts can still have only a Web/Protocol scope entry; read the scope titles before counting it.
- The program page can show a higher gate than the catalog summary suggests; always fetch the page before promising eligibility.
- Do not rank by `reward` (headline max): it ignores the gate, the report volume, and whether anything was ever paid.
- If the operator is below a gate, say the gate first and give the shortlist as the way to close it. Do not propose submitting to the gated program.
- A scan filtered only on the summary or program `status` field returns finished
  programs. Many finished HackenProof programs keep `status: -1`, and the page's
  rendered "active now"/"FINISHED"/"PAUSED" line is the only reliable liveness
  source. Filter on `endDate` plus that line before spending an audit pass.
