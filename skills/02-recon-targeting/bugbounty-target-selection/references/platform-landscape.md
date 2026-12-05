# Platform Landscape Outside the Five Majors

Use when the operator asks where else to hunt beyond the usual five, or when a
platform from a roundup needs a live/dead check. A roundup is a lead, not live
status: verify each venue on its own API or page and quote the snapshot date,
because pots, gates and wind-downs move.

Assumption: five majors = HackerOne, Bugcrowd, Immunefi, HackenProof, Sherlock.
State that assumption in the answer. If Cantina is already in the operator's
set, skip it. The useful output is the remaining live venues plus the dead ones,
not another list of the same five names.

## Live venues

| Venue | Model | Focus | Gate | Notes |
|---|---|---|---|---|
| Guardian Audits | Contest + managed bounty | EVM | KYC at payout; repo scope | Smaller pots, thinner field; contest API is public |
| Mantis | Ongoing bounties, escrow | EVM | No rep gate; KYC per program | Few programmes, good loss-of-funds clauses |
| CertiK Hunt | Invite-only bounties + challenges | EVM, DLT, Web/App | Account ladder: Challenger / Sentinel / Vanguard | Only Vanguard submits; no escrow, project pays directly |
| Cantina | Bounties + competitions | EVM | KYC via Persona; refundable deposit | Big names, crowded competitions |
| Sherlock | Bounties + contests | EVM, some Solana | 250 USDC deposit per report | Read the tier table; `/contests` and `/bug-bounties` differ |
| CodeHawks | Competitive audits | EVM | KYC on some contests | Low cadence; track-record venue |
| Immunefi Audit Competition | Time-boxed contests | EVM | KYC per program; PoC | Separate surface from Immunefi bounties |
| Sorona | Solana OSS uplift | Solana OSS | KYC via underlying program | 1.25x reward, add-on not primary |
| Anza | Self-hosted Solana core | Rust/C | KYC; SOL submission fee | Locked SOL payout |
| Firedancer | Self-hosted Solana core | C/Rust | KYC; 1 SOL non-refundable | USDC payout |
| Intigriti / YesWeHack | Web2 bounty platforms | Web/API | Application gates on many | Pivot only, not smart contract |
| huntr | AI/ML OSS bounties | AI/ML | Challenge rules | Cash prizes, not smart contract |
| Standoff 365 | Vendor bounties (RU segment) | Web/App/API, RU infra | Russian tax status ИП/self-employed per program; separate foreign-citizen route via Konsol | RUB; base program plus focused НС track; SPA pages |

## Dead or not a platform

| Name | Status | How to confirm |
|---|---|---|
| Code4rena | Winding down | Homepage says closing; bounties 0; submissions closed |
| Hats Finance | Hosted ops closed 31 Dec 2025 | App subdomain no longer resolves; contracts on chain behind IPFS; official wind-down post |
| Vigil | Demo front end | Footer says demo listings on devnet; `demo-*` records in the bundle; localStorage state |
| AuditOne | Certification software | Site no longer presents a bounty marketplace |
| Open Bug Bounty | No reward | Disclosure only, not a paid venue |

## APIs and fields

- **Guardian**: `GET https://api.guardianaudits.com/api/contests` lists contests; `GET /api/contests/<id>` returns `title`, `startDate`, `endDate`, `lifecycleStatus`, `rewardPools`, `requiresKyc`, `githubRepoUrls`, `customTerms` and `report`. Some entries return `rewardPools: null`; read the contest page for the pot.
- **Mantis**: `GET https://mantis.inverse.finance/api/v1/bounties` returns `bounties[]` with `slug`, `status`, `rewards[]`, `assets[]`; detail at `/api/v1/bounties/<slug>` adds `inScopeRules`, `outOfScopeRules`, `contactRules` and `knownIssues`. Count only `assets` with `inScope: true`.
- **CertiK Hunt**: `GET https://hunt.certik.com/api/programs` and `/api/programs/<slug>` (the detail adds `accessed` and `publicSections`); `GET /api/challenges` for the challenge ladder. Field map and gate checks in `references/program-recon-and-fork-tests.md`, section "CertiK Hunt public API and account gate".
- **Cantina**: `https://cantina.xyz/opportunities/competitions` shows live competitions and counts; `https://cantina.xyz/opportunities/bounties` lists ongoing bounties.
- **Sherlock**: `https://audits.sherlock.xyz/bug-bounties` lists programmes with payout and last-updated date; `/contests` is a separate track.
- **Immunefi**: `https://immunefi.com/audit-competition/` lists live and finished competitions with remaining time.
- **CodeHawks**: `https://codehawks.cyfrin.io/contests`; read each card's status (`Judging`, `Ended`, `Public`) rather than assuming a listed contest is open.
- **Sorona**: `https://sorona.xyz/programs`; each programme page states the underlying reward and the uplift.
- **Anza**: `https://bounty.anza.xyz/`; **Firedancer**: `https://bounty.firedancer.io/terms.html`.

## Standoff 365 (RU segment)

Operator: JSC Positive Technologies. Program pages live at
`https://bugbounty.standoff365.com/en-US/programs/<slug>`; the governing terms
are `https://standoff365.com/en-US/regulation-on-contests` plus the per-program
page. Bounties are paid in RUB through Konsol, within 30 days of a positive
assessment, with taxes withheld per Russian law.

- One vendor can publish two slugs: a base program (`/programs/<vendor>`, full
  severity table) and a focused "cyber trial" track (`/programs/<vendor>_ns`,
  НС = недопустимые события) that pays only a few named outcomes, for example
  full takeover of a supplied test seller account, full takeover of a test
  customer account, or unauthorized financial gain with a control transaction
  and a scalable-damage floor. The focused page explicitly routes every
  non-matching finding back to the base program, so file the report against the
  slug whose acceptance criteria it meets. Price the base severity table
  separately from the focused track's headline maximum.
- Gate: the program text can require Russian tax status (`ИП`, or self-employed
  under the Professional Income Tax regime). The platform help center documents
  a separate "Foreign citizen" payout path (Settings, Payment details, Foreign
  citizen, phone, Konsol registration, sign contract, accept task, sign act),
  but a platform-level route does not override a stricter program rule. Quote
  the program's own sentence and have the operator confirm eligibility in the
  account instead of resolving it from the help center alone.
- Duplicate risk: these vendors are heavily hunted. `hackadvisor.io/programs/<id>`
  publishes total paid, report and submission counts, average reward,
  last-90-day paid and hunter reviews for RU-segment programs, which is the
  fastest way to price a "fresh scope, no duplicates" claim. Cross-check it
  against the program page's own launch date.
- Reading the page: it is a client-side SPA with no server-rendered policy (the
  HTML is a shell carrying base64 fonts). A headless/cloud browser and the Jina
  reader can both land on "Site maintenance in progress" while a text extractor
  or a search-engine snippet still returns the full policy. When a reader
  truncates a section (the AI/LLM clause is commonly cut), query the exact
  section heading and read the engine's cached snippet, then cite the program
  page as the source.
- AI/LLM clause: these pages often permit a language model as an aid to the
  researcher's own analysis while rejecting templated reports without verifiable
  steps as Spam or "not a vulnerability", and treat repeated submission (for
  example 10 or more) as abuse that can restrict the account. Keep the PoC and
  reproduction human-verified.

## Re-verification commands

```bash
# Guardian contests
curl -s https://api.guardianaudits.com/api/contests -o guardian-contests.json
python -m json.tool guardian-contests.json

# Mantis bounties
curl -s https://mantis.inverse.finance/api/v1/bounties -o mantis-bounties.json
python -m json.tool mantis-bounties.json

# Code4rena status
curl -s https://code4rena.com/ -o code4rena.html
grep -o "winding down" code4rena.html

# Platform token, if any
curl -s https://api.dexscreener.com/latest/dex/tokens/<mint> -o token.json

# Domain age
curl -s https://rdap.verisign.com/com/v1/domain/<domain> -o domain.json
```

## Gate notes

- Cantina deposits are refundable for valid findings and for legitimately invalid reports; they are slashed for spam, low-effort/AI content and inflated severity. Read the per-program terms.
- Sherlock's default deposit is 250 USDC in native USDC on Polygon per report, refunded on close unless the report is spam, AI-generated or clearly out of scope.
- Mantis has no reputation gate and uses platform escrow; KYC follows the programme.
- CertiK Hunt gates at the account rung, not per programme: promotions are manual with no published threshold, and lower rungs see locked scope and reward tables. Its API shows `maxBounty` but no paid total or escrow, and the project pays directly.
- Guardian requires KYC at payout and pins scope to a GitHub repo per contest.
- Anza and Firedancer require KYC and charge a non-refundable SOL submission fee; payouts are locked SOL or USDC depending on the programme.
- Sorona is an uplift payer. It does not replace the underlying programme's scope, KYC or dispute process.

## Pitfalls

- A platform's marketing site can stay up after its hosted app dies. Check whether the app subdomain resolves and read the platform's own X for a wind-down post before recommending it.
- A contest in `Judging` is not open for submissions. Read `lifecycleStatus` or the card status, not just the presence of a reward.
- A listed maximum is not a paid maximum. Pair the pot with the gate, the deposit and the programme's paid history before ranking it.
- Do not repeat a roundup's figures. Re-fetch the platform's own API and quote the snapshot date; a pot can change or a programme can close between the roundup and the session.
