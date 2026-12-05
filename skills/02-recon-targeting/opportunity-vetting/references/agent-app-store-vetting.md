# Agent app store and local MCP app vetting

Use when a post promotes an "app store" for an AI agent, a local MCP app, or a
campaign that requires installing one. The question is usually "legit or not,
what does it pay", not a tier list. The same checks apply to any signed app
catalogue (AgentHub, MCP marketplaces, plugin stores).

## 1. Publisher identity

- Date the GitHub org: `api.github.com/orgs/<org>` gives `created_at`,
  `public_repos`, `followers` and `blog`. An org that predates the campaign by
  years, with dozens of repos, is a different claim from a fresh org.
- Cross-link all three: site footer to X handle, X bio to site, org `blog` to
  the same domain. A campaign account that appears only in the shared post is
  not linked.
- Date the app repo separately. A repo created days ago is not disqualifying
  when the org and product are older, but say plainly that the app is new and
  the security surface is unproven. Rapid changelog fixes are both a good sign
  of maintenance and a sign of immaturity.
- Confirm the legal entity if the site names one. Keep "real product" and
  "verified publisher" as separate verdicts.

## 2. Release integrity

GitHub serves two different tarballs for one tag. Hash the one the document
actually pins:

- Tag archive, usually the hash in the release notes:
  `https://github.com/<org>/<repo>/archive/refs/tags/<tag>.tar.gz`
- API tarball, usually the hash in the signed app index:
  `https://api.github.com/repos/<org>/<repo>/tarball/<tag>`

Compute SHA-256 of each and match it to its own source. Do not compare a
release-notes hash to the API tarball: the packaging metadata differs, so the
same tree produces different bytes and a false mismatch.

If the store publishes a signed list, download `index.json` and `index.json.sig`
from the latest release of the list repo. Confirm the app entry pins
`source.repo`, `source.tag` and `source.sha256`, and that the list is signed
with the key published in the store repo. CI must not hold the signing key; a
list signed by CI is a weaker claim than an offline key.

## 3. Manifest permissions

Read the app's `agenthub.json` (or the store's manifest) before install. List:

- `permissions.network`: every hostname and literal IP.
- `permissions.money` and `moneyTools`: which tools can spend.
- `permissions.processes` and `installScripts`: what runs outside Node.
- `keys` and `secrets`: which files hold key material and which env var is the
  passphrase.
- `paths.data`: where the wallet and node data live.

A manifest that declares `money: true` is not a red flag by itself. Check the
caps (per-wallet budget, per-spend confirmation) and whether mainnet is refused.
An undeclared network host is the red flag. For a P2P app, literal IPs and
bootstrap hosts are expected; list them so the operator can see them.

Check that the app's data folder is not the parent or child of another app's
data folder. A shared folder lets one app read another app's key files, which is
exactly the cross-app key read that folder isolation is supposed to stop.
Symlinks must be resolved before deciding.

## 4. Hub code checks

- The local page must bind `127.0.0.1`, not `0.0.0.0`.
- Enumerate outbound hosts with an `https?://` regex over `.mjs` and `.js`
  files, excluding tests and fixtures. Expect GitHub, the npm registry, a
  vulnerability feed (OSV, deps.dev) and the app's own relay. An unknown
  analytics or telemetry host is a finding.
- Check how installs run: `npm ci --ignore-scripts` first, dependency scan,
  then the agent review. Declared install scripts should run only after
  confirmation.
- Treat the Keys page as a key-concentration point: it aggregates every app's
  wallet. A malicious or compromised app can target that page. Recommend a
  fresh testnet wallet, never the main seed, and local passphrase entry only.

## 5. Campaign terms

- Read the app README and the official X post separately. The README often has
  mechanics but no prizes; the post often has prizes but no scoring.
- If the post says "full info dropping soon", the rules are not published.
  Record reward slots, entry path, scoring, leaderboard and deadline as
  separate fields, and mark missing fields "not published" instead of
  inferring them.
- Check whether the repo has a scoring or leaderboard route. No route plus no
  published formula means the ranking is discretionary, whatever the post
  implies.
- A prize that is the sponsor's own product (licence, seat, subscription) is
  demand generation. Price it, and do not treat scarcity ("only N licences")
  as value.

## 6. Gate liveness

For a manual allowlist or whitelist:

- Count the queue with the GitHub search API:
  `search/issues?q=repo:<org>/<repo>+"Validator whitelist request"` for the
  total, and `...is:issue+is:closed` for closures.
- Read the closed ones. An automated test closure is not an approval. A queue
  with hundreds open and only test closures means the gate is not being
  processed, whatever the announcement says.
- Read the app's own docs for the closure rule ("operator whitelists and closes
  the issue"). That turns the closure count into a real liveness signal instead
  of an inference.

## 7. Prize math

- Licence or seat reward: use the issuer's latest published sale price (tier
  price in tokens), multiply by the live token price, and state the date and
  source. If the token migrated 1:1, use the successor token and say so.
- Subtract the cost to exercise: hardware minimums, 24/7 uptime, stake and
  fees. A refundable stake is still capital lockup; a non-refundable fee is a
  cost.
- Check tickers and liquidity: number of exchanges and 24h volume. A micro-cap
  with one or two venues is a nominal valuation. Check for a resale market; if
  none, the presale price is the only anchor.
- Divide the total pool by the known entry count. A small fixed pool against
  hundreds of allowlist requests is a lottery, not a merit ranking. If the
  eligible count is login-gated, quote the assumption range.
- Compare the hardware minimum to the operator's RAM and free disk on the
  target volume. If the prize needs 24/7 uptime, offer a cloud offload instead
  of leaving the operator's main PC on.

## 8. Deliverable

- Lead with the verdict: legit, reward exists, cash or not, rules missing, gate
  stalled.
- Evidence: org age, cross-links, hashes, bind address, host inventory, issue
  counts.
- Then the numbers, the exercise cost and the risk.
- Then numbered options, with the sensitive steps (wallet creation, passphrase,
  login) left to the operator.
- Save the detail to `Documents`, one durable file per campaign, and deliver it
  with a `MEDIA:` line.
