# Minara Agent target verdict

Program: https://minara.ai/docs/technology/minara-bug-bounty-program.md
Scope products: Agent, Desktop, Web, Mobile, API. Self-hosted by email, no escrow, no public payout history.
Verified against Desktop 1.12.2, build 44755431334.1, commit 6533018127a436463f89c66aa16cf12f1905d29c. Re-check the version and commit before carrying these refutations forward; a different build is fresh work.

## Payable scope, ranked by ceiling

1. Wallets and signing: unauthorized signatures or transfers, private-key export, ownership checks, replay, delegation and transaction authorization.
2. Trading and transfers: wallet, asset, amount, recipient, chain and execution-limit bypass; duplicate orders; deposit, withdraw, refund and accounting manipulation.
3. Autopilot and strategies: unauthorized activation or changes, trading beyond approved scope, revocation bypass, execution and settlement manipulation.
4. Agents and client applications: prompt injection, tool misuse, sandbox escape and client permission flaws that cause a real unauthorized action.
5. Infrastructure: RCE or unauthorized access to Minara systems.
6. Accounts and access: account takeover, session compromise, auth or 2FA bypass, recovery flaws, cross-user access.
7. Strategy Studio and Marketplace: execution isolation, private strategy source exposure, unauthorized changes, subscriber access, profit-share manipulation.
8. Workflows: unauthorized access or execution, trigger and callback flaws, unsafe retries, code isolation, credential exposure.
9. APIs and payments: API-key authorization, payment-proof replay, unauthorized charges, billing, credit, fee and gas-sponsorship abuse.
10. User and internal data: unauthorized access or disclosure; severity depends on sensitivity.

Availability bugs that freeze funds, block risk controls or enable theft may qualify when demonstrated safely.

## Reward matrix

| Severity | L3 | L2 | L1 |
|---|---|---|---|
| S4 Critical | Negotiated, up to $300k | Negotiated, up to $300k | Negotiated, up to $300k |
| S3 High | Negotiated, up to $300k | $25,000 | $10,000 |
| S2 Medium | $5,000-$10,000 | $2,000-$5,000 | $500-$2,000 |
| S1 Low | $250-$500 | $100-$250 | $50-$100 |

S3/S4 need a runnable PoC or equivalent safe reproduction. S2 prefers a PoC. S1 needs clear reproduction steps. First complete reproducible report wins; same root cause is assessed together; duplicates are not paid.

## Closed or refuted

- Model-supplied `confirm:true` as consent (H1): RETRACTED. Current code resolves consent through `consentStore.findActiveGrant`; interactive turns fall through to the UI card.
- Workflow `script_risk_policy` consent mismatch (H2): CLOSED for V2 Automations. The gateway bundle has one occurrence in the analyzer, the UI bundle has zero, and the V2 schema rejects the field.
- Hosted-context AGENTS.md injection (H5): CLOSED; the Agent refused instructions embedded in untrusted data.
- Admin `GET /v1/admin/script-risk/decisions`: 401 without a Bearer token; only a misconfiguration if exposed unauthenticated.
- Creator-only subscriber overview and subscriber list: REFUTED on this build. A non-publisher token gets 403 `Only the publisher can view subscriber overview` / `Only the publisher can view subscribers`. Do not re-test without a new build.
- Private strategy source: `GET /v1/strategy-studio/marketplace/<id>/source` returns 404 for both public and private listings; `POST /source-envelope` returns 403 for a private listing. Legacy `/source` appears disabled; reopen only on a new build or a subscriber account.
- API key `walletAddress` cross-account and x402 replay: parked, needs two accounts and test funds.

## High-impact candidates, not yet confirmed

- Cross-account perp sweep: `minara_perps_wallet_sweep` does not call the wallet-ownership resolver used by `minara_perps_wallet_transfer`; the preview can fall back to a raw model-supplied sub-account id and the sweep is recorded at value zero. Test with two accounts and 1-5 USDC. Potential S3/S4.
- Autopilot consent gap: `minara_autopilot_create` preview omits `subAccountId` and `strategyConfig`, and `minara_autopilot_enable` preview shows only `strategyId`. A model steered by untrusted content can bind a strategy to a different wallet with extreme leverage while the operator sees only a benign create card and an enable card. Screenshot both cards first; use a small funded wallet only for a measured-loss proof. Potential S3/L2.
- Live strategy update: `minara_autopilot_update` accepts new symbols and `strategyConfig`, skips the hard-constraint checker used by create and enable, and previews only `strategyId` and symbols. Test with a hard constraint and a small live strategy. Potential S3/S2.
- Automation `http_request`: the generic HTTP capability is not classified as a fund tool, and the financial-operation denylist matches only exact path segments, so hyphenated siblings such as `/v1/tx/cross-chain/swaps` and `/v1/perp-wallets/sweep` pass. The grant card shows the URL and body, so the finding also needs the consent-label gap or a request change after grant. Test with `/v1/tx/cross-chain/swaps-simulate` and an API key so no funds move. Potential S2/S3.

## Out of scope

Hallucinations, predictions, prompt disclosure, model-policy bypass without security impact, normal trading losses, liquidation, slippage, backtest differences, scanner output, version disclosure, missing best practice without impact and repro, self-XSS, actions confined to the researcher's own environment, third-party-only bugs, phishing, social engineering, brute force, spam, DoS/DDoS, ordinary referral or multi-account abuse, unsupported versions.
