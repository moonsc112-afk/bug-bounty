# Vetting a self-hosted bounty program

Use when a program runs its own submission site instead of a platform with escrow. The checks below turn a claim into a verified program before any hunting time.

## 0. Prove the portal is not a front-end demo

A demo SPA renders the same programme cards, reward tiers and "Live" badges as a real portal. Settle the payer before reading terms:

1. Parse the app's own state. Enumerate `localStorage` keys and parse each JSON value. Programmes carrying `sample: true`, ids matching `demo-*`, or seeded reports and payments (`status: "Simulated"`, `network: "simulated"`) mean the whole catalogue is fixture data. This is the decisive signal, stronger than any page copy.
2. Grep the served bundle: `curl -s <bundle> | grep -o 'demo-[a-z-]*' | sort -u` and count `sample:!0`. A bundle that hardcodes the whole catalogue has no backend behind it.
3. Do not trust a 200 from `/api/config`. A static SPA answers every path with `index.html`, so `/api/*`, `/health` and `/trpc` all return 200 with `Content-Type: text/html`. A real config route returns JSON carrying programme ids, escrow address or mint and fee. Check the content type and first bytes before calling it an API.
4. Resolve every named in-scope asset. A scope that lists only labels (`foo_markets program`, `api.project-demo.xyz`) and gives no program id, repo, IDL or address has nothing to compile, fork or call. Stop: an untestable scope cannot produce a payable finding.
5. Price the operator. RDAP the domain age, read the X profile via `https://api.fxtwitter.com/<handle>` (followers, tweets, join date), and if a token is named in the docs or embedded in the bundle, price it on DexScreener. A weeks-old domain plus a four-figure market cap and sub-dollar 24h volume cannot fund a six-figure escrow.
6. Record the watch trigger: bundle no longer carries `sample:true` or `demo-*`, scope gains program ids, repo or addresses, `/api/config` returns JSON, or the account and domain mature with a launch announcement.

A docs line such as "in this prototype a reviewer can also record a Simulated payout" is the operator admitting the state; quote it in the verdict.

## 1. Pull the program's own endpoints

Self-hosted sites are single-page apps. Read the JSON APIs behind the page instead of trusting the rendered text:

- `/api/config` returns the real parameters: target repos, terms version, deposit amount, deposit token mint, escrow program id, deposit script URL and its SHA-256.
- `/api/terms` returns the full terms markdown. Save it; the rendered page can lag.
- `/severity.json` or the equivalent returns the reward matrix the UI uses.

If an endpoint is missing, treat the program as unverified until the operator or the team confirms it.

## 2. Verify the deposit gate on chain

A deposit is a real cost gate, not marketing. Confirm all four:

1. Download the deposit script and check its SHA-256 against the published value.
2. `getAccountInfo` the escrow program: it must be executable and owned by the loader.
3. Read one recent deposit transaction: the token mint, the amount transferred and the depositor wallet. This proves the advertised amount is what the backend enforces.
4. Price the token with a live DEX quote and state the deposit in USD. `amount` in the config is usually human units; a 6-decimal token with `amount: 5000` is 5,000 tokens, not 5,000 base units.

Then read the refund and forfeiture clauses. A deposit described as "non-refundable by default" in the UI can still be returned on a good-faith close in the terms; quote the clause and treat the deposit as a sunk cost when forfeiture covers out-of-scope, known-issue and non-running-PoC reports.

## 3. Read the clauses that decide the work split

- **AI-generated reports.** Note disclosure, human-verification and final-authorship requirements. A clause that forfeits unverified AI output or bans autonomous submission means the agent drafts and proves, the operator writes and submits.
- **Testing bounds.** Local fork only, no mainnet or public testnet, no Guardian/node infrastructure. A PoC touching a live network can forfeit the report.
- **Payout mechanics.** Stablecoin vs project token, KYC, tax forms, sanctions screening, payment delay and any annual cap.
- **Discretion and dispute.** Final-determination language, arbitration venue, liability cap and response SLA.

## 4. Resolve the scope shape

A self-hosted program usually lists repositories, not addresses. Record:

- repo URL, branch and whether HEAD (including unreleased code) is in scope;
- tag restrictions (for example `v1.x` and `v2.x` only, while the newest tag is `v3`);
- the known-issue corpus (every audit report linked from the repos) and every out-of-scope pattern document;
- whether the fresh feature you intend to hunt is actually deployed. Call the feature's getter on the live proxy, or read the program's `ProgramData` deploy slot and compare it with the feature's commit date. Unreleased main-branch code is usually a Low "future stage" finding at best.

## 5. Write the scope file before the first clone

Capture the program URL, terms version, reward matrix, deposit cost in USD, testing bounds, KYC/payment terms and the exact in-scope repos/branches. A future session must be able to answer "is this payable?" from that file alone.
