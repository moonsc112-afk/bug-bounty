---
name: bounty-target-verdicts
description: "Use when picking a bounty target: check past verdicts."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [bug-bounty, audit, target-selection, verdicts]
    related_skills: [audit-competition-hunt, new-feature-bug-hunt, bugbounty-target-selection]
---

# Bounty target verdict register

Status index. Every entry keeps the same evidence and re-open rules as before; the full text lives in `references/`. Re-open an entry only when the target ships NEW code touching that surface (check commit dates, not listing dates).

## When to Use

Load this before choosing or starting a bug-bounty / audit-contest target, and before re-auditing
any surface of a previously examined protocol. It records what has already been verified-negative
so a session is not spent re-deriving the same dismissals.

Consult this BEFORE spending a session on a target. Each entry lists surfaces already
verified-negative with evidence, so they are not re-audited. Re-open an entry only when the
target ships NEW code touching that surface (check commit dates, not listing dates).

For Pendle Boros, see `references/pendle-boros.md`; its cash-swap candidate is blocked on an
off-chain relayer attestation, not ready to submit.

For live-only source-scope target notes, see `references/immunefi-source-scope-targets.md`.

Companion skills: `audit-competition-hunt` (acquisition/build/campaign procedure),
`new-feature-bug-hunt` (freshness verification), `bugbounty-target-selection` (rep gates).

## Register index

| Entry | Detail |
|---|---|
| [Parallel (Immunefi) - CLOSED 2026-11-24, no payable finding](references/verdicts-2026-11.md#parallel-immunefi---closed-2026-11-24-no-payable-finding) | `verdicts-2026-11.md` |
| [NEAR Intents (HackenProof, 2 programs x $300k): PARKED, 5 passes, no Critical](references/verdicts-2026-11.md#near-intents-hackenproof-2-programs-x-300k-parked-5-passes-no-critical) | `verdicts-2026-11.md` |
| [Aero / dromos-labs metadex (Sherlock 437, $500k Critical): EXHAUSTED, both repos closed](references/verdicts-2026-11.md#aero-dromos-labs-metadex-sherlock-437-500k-critical-exhausted-both-repos-closed) | `verdicts-2026-11.md` |
| [Inverse Finance (Mantis, Ethereum): JD-01 rejected; sDola JIT Low filed; otherwise exhausted](references/verdicts-2026-11.md#inverse-finance-mantis-ethereum-jd-01-rejected-sdola-jit-low-filed-otherwise-exhausted) | `verdicts-2026-11.md` |
| [Exactly Protocol (Cantina, Optimism + Base): PARKED 2026-11-23, no payable finding](references/verdicts-2026-11.md#exactly-protocol-cantina-optimism-base-parked-2026-11-23-no-payable-finding) | `verdicts-2026-11.md` |
| [LOVEH (AEREDIUM) and RAAC: surveyed 2026-11-21, no finding](references/verdicts-2026-11.md#loveh-aeredium-and-raac-surveyed-2026-11-21-no-finding) | `verdicts-2026-11.md` |
| [Hastra (self-hosted + HackenProof-style, up to $100k): surveyed 22 Nov 2026, no finding](references/verdicts-2026-11.md#hastra-self-hosted-hackenproof-style-up-to-100k-surveyed-22-nov-2026-no-finding) | `verdicts-2026-11.md` |
| [GMTrade / gmsol-labs/gmx-solana (Immunefi, $100k): surveyed 22 Nov 2026, no finding](references/verdicts-2026-11.md#gmtrade-gmsol-labsgmx-solana-immunefi-100k-surveyed-22-nov-2026-no-finding) | `verdicts-2026-11.md` |
| [Stake DAO (Mantis, new program 16 Nov 2026) - fork pass verified-negative](references/verdicts-2026-11.md#stake-dao-mantis-new-program-16-nov-2026---fork-pass-verified-negative) | `verdicts-2026-11.md` |
| [Zircuit Finance (self-hosted, up to $100k USDC Critical) - CLOSED 23 Nov 2026, no finding](references/verdicts-2026-11.md#zircuit-finance-self-hosted-up-to-100k-usdc-critical---closed-23-nov-2026-no-finding) | `verdicts-2026-11.md` |
| [Enzyme Onyx (Immunefi, scope pinned 2026-10): recon verified-negative, 3 passes](references/verdicts-2026-11.md#enzyme-onyx-immunefi-scope-pinned-2026-10-recon-verified-negative-3-passes) | `verdicts-2026-11.md` |
| [Flex (Mantis): ALREADY WORKED, submission filed 22 Nov 2026](references/verdicts-2026-11.md#flex-mantis-already-worked-submission-filed-22-nov-2026) | `verdicts-2026-11.md` |
| [CapyFi (Immunefi): PARKED, config/whitelist/oracle closed](references/verdicts-2026-11.md#capyfi-immunefi-parked-configwhitelistoracle-closed) | `verdicts-2026-11.md` |
| [Robinhood Chain (Cantina): PARKED 2026-11-28, deep pass negative; do not resume without new code](references/verdicts-2026-11.md#robinhood-chain-cantina-parked-2026-11-28-deep-pass-negative-do-not-resume-without-new-code) | `verdicts-2026-11.md` |
| [Klima Protocol v2 (self-hosted docs bounty, Base): SUBMITTED 2026-11-21](references/verdicts-2026-11.md#klima-protocol-v2-self-hosted-docs-bounty-base-submitted-2026-11-21) | `verdicts-2026-11.md` |
| [OnRe (Immunefi, Solana): CLOSED 2026-11-23, all reachable surfaces known or acknowledged](references/verdicts-2026-11.md#onre-immunefi-solana-closed-2026-11-23-all-reachable-surfaces-known-or-acknowledged) | `verdicts-2026-11.md` |
| [Merkl (Angle Labs, self-hosted `security@merkl.xyz`): 4 findings SUBMITTED 20 Nov 2026; addendum status with operator](references/verdicts-2026-11.md#merkl-angle-labs-self-hosted-securitymerklxyz-4-findings-submitted-20-nov-2026-addendum-status-with-operator) | `verdicts-2026-11.md` |
| [BrainChain (self-hosted, security@usebrainchain.com / GitHub advisory): SUBMITTED 23 Nov 2026, 2 LOW](references/verdicts-2026-11.md#brainchain-self-hosted-securityusebrainchaincom-github-advisory-submitted-23-nov-2026-2-low) | `verdicts-2026-11.md` |
| [Kamino #433 (Sherlock, Solana, $1M): S1/S2/S5 filed, S4b RETRACTED false positive, S4h Low only](references/verdicts-2026-11.md#kamino-433-sherlock-solana-1m-s1s2s5-filed-s4b-retracted-false-positive-s4h-low-only) | `verdicts-2026-11.md` |
| [Four previously untouched targets, pass 1 only (23 Nov 2026)](references/verdicts-2026-11.md#four-previously-untouched-targets-pass-1-only-23-nov-2026) | `verdicts-2026-11.md` |
| [ListaDAO (BNB Chain Bug Bounty): CLOSED 26 Nov 2026, no payable finding](references/verdicts-2026-11.md#listadao-bnb-chain-bug-bounty-closed-26-nov-2026-no-payable-finding) | `verdicts-2026-11.md` |
| [Paxos Labs (Immunefi): WORKED 25 Nov 2026, F-01 closed at byte-match](references/verdicts-2026-11.md#paxos-labs-immunefi-worked-25-nov-2026-f-01-closed-at-byte-match) | `verdicts-2026-11.md` |
| [Relay Protocol (self-hosted Pylon form, up to USD 100k): EXHAUSTED, no payable path](references/verdicts-2026-11.md#relay-protocol-self-hosted-pylon-form-up-to-usd-100k-exhausted-no-payable-path) | `verdicts-2026-11.md` |
| [Fractal Bitcoin (self-hosted, security@fractalbitcoin.io, rewards in FB): VERIFIED NEGATIVE, no payable finding](references/verdicts-2026-11.md#fractal-bitcoin-self-hosted-securityfractalbitcoinio-rewards-in-fb-verified-negative-no-payable-finding) | `verdicts-2026-11.md` |
| [Intuition and Royco (Immunefi) - WORKED, NO-GO both](references/verdicts-2026-11.md#intuition-and-royco-immunefi---worked-no-go-both) | `verdicts-2026-11.md` |
| [Monolith Stablecoin Factory (Mantis) - worked Nov 2026, two Medium submissions filed](references/verdicts-2026-11.md#monolith-stablecoin-factory-mantis---worked-nov-2026-two-medium-submissions-filed) | `verdicts-2026-11.md` |
| [SYMMIO (Sherlock #42, 808,808 USDC) - vetted 26 Nov 2026, PARKED, never hunted](references/verdicts-2026-11.md#symmio-sherlock-bug-bounty-5-808808-usdc---vetted-26-nov-2026-parked-never-hunted) | `verdicts-2026-11.md` |
| [Optimism (Immunefi, $2,000,042) - ETHLockbox pass 1, 26 Nov 2026](references/verdicts-2026-11.md#optimism-immunefi-2000042---ethlockbox-pass-1-26-nov-2026) | `verdicts-2026-11.md` |
| [Maple (Immunefi, USD 500k) - PARKED 22 Nov 2026, verified negative on core, config and fuzz](references/verdicts-2026-11.md#maple-immunefi-usd-500k---parked-22-nov-2026-verified-negative-on-core-config-and-fuzz) | `verdicts-2026-11.md` |
| [Sky (Immunefi, up to USD 10M) - PARKED 27 Nov 2026, v1.16 controllers inert](references/verdicts-2026-11.md#sky-immunefi-up-to-usd-10m---parked-27-nov-2026-v116-controllers-inert) | `verdicts-2026-11.md` |
| [Tether Bug Bounty (self-hosted, tether.io/bug-bounty) - VETTED 27 Nov 2026, PARKED as primary target](references/verdicts-2026-11.md#tether-bug-bounty-self-hosted-tetheriobug-bounty---vetted-27-nov-2026-parked-as-primary-target) | `verdicts-2026-11.md` |
| [Midas (Cantina, Solana + EVM) - M-01 known issue, no submission](references/verdicts-2026-11.md#midas-cantina-solana-evm---m-01-known-issue-no-submission) | `verdicts-2026-11.md` |
| [3F Grunt (Cantina, USD 250k) - remaining surfaces negative, G-02 PoC not eligible](references/verdicts-2026-11.md#3f-grunt-cantina-usd-250k---remaining-surfaces-negative-g-02-poc-not-eligible) | `verdicts-2026-11.md` |
| [Makina (Cantina, USD 500k) - P0/P1/P2 verified negative](references/verdicts-2026-11.md#makina-cantina-usd-500k---p0p1p2-verified-negative) | `verdicts-2026-11.md` |
| [Aera (Immunefi): PARKED 2026-12-03, 4 phases, no payable finding](references/verdicts-2026-12.md#aera-immunefi-parked-2026-12-03-4-phases-no-payable-finding) | `verdicts-2026-12.md` |
| [Symbiotic (Cantina): PARKED 2026-12-03, 4 phases, no payable finding](references/verdicts-2026-12.md#symbiotic-cantina-parked-2026-12-03-4-phases-no-payable-finding) | `verdicts-2026-12.md` |
| [Ostium (Immunefi): PARKED 2026-12-03, P0-P3, no payable finding](references/verdicts-2026-12.md#ostium-immunefi-parked-2026-12-03-p0-p3-no-payable-finding) | `verdicts-2026-12.md` |
| [Aster (Immunefi): PARKED 2026-12-03, P0-P1, no fresh surface](references/verdicts-2026-12.md#aster-immunefi-parked-2026-12-03-p0-p1-no-fresh-surface) | `verdicts-2026-12.md` |
| [USDT0 (Immunefi): CLOSED 2026-12-04, no payable finding](references/verdicts-2026-12.md#usdt0-immunefi-closed-2026-12-04-no-payable-finding) | `verdicts-2026-12.md` |
| [Bounce.Tech (self-hosted, HyperEVM): PARKED 2026-12-04, 6 passes, no payable finding](references/verdicts-2026-12.md#bouncetech-self-hosted-docs-bounty-hyperevm-999-parked-2026-12-04-6-passes-no-payable-finding) | `verdicts-2026-12.md` |
| [Lido Lend (Immunefi): PARKED 2026-12-04, P0-P5 exhausted, no payable finding](references/verdicts-2026-12.md#lido-lend-immunefi-max-usd-2m-parked-2026-12-04-p0-p5-exhausted-no-payable-finding) | `verdicts-2026-12.md` |
| [Rysk Finance (Immunefi): PARKED 2026-12-04, no payable finding](references/verdicts-2026-12.md#rysk-finance-immunefi-parked-2026-12-04-no-payable-finding) | `verdicts-2026-12.md` |
| [Nado (HackenProof, Ink): C-1 deleverage proven, report drafted, submission pending rep 100](references/verdicts-2026-12.md#nado-hackenproof-ink-c-1-deleverage-proven-report-drafted-submission-pending-rep-100) | `verdicts-2026-12.md` |
| [Wormhole (self-hosted, Critical up to USD 500k): PARKED 2026-12-04, no payable finding](references/verdicts-2026-12.md#wormhole-self-hosted-bountywormholecom-critical-up-to-usd-500k-parked-2026-12-04-no-payable-finding) | `verdicts-2026-12.md` |
| [Metric (Immunefi, max USD 500k): PARKED 2026-12-04, multiplier lane known issue, no payable finding](references/verdicts-2026-12.md#metric-immunefi-max-usd-500k-parked-2026-12-04-multiplier-lane-known-issue-no-payable-finding) | `verdicts-2026-12.md` |
| [Origin Protocol (Immunefi, max USD 1M): PARKED 2026-12-05, no payable finding](references/verdicts-2026-12.md#origin-protocol-immunefi-max-usd-1m-parked-2026-12-05-no-payable-finding) | `verdicts-2026-12.md` |
| [Alchemix v3 (Immunefi, max USD 150k): PARKED 2026-12-05, FluidLite pre-deployment candidate, no payable](references/verdicts-2026-12.md#alchemix-v3-immunefi-max-usd-150k-parked-2026-12-05-fluidlite-pre-deployment-candidate-no-payable) | `verdicts-2026-12.md` |
| [Fira UZR (Sherlock #46): P0 2026-12-05, GO P1, 9 contracts](references/verdicts-2026-12.md#fira-uzr-sherlock-46-p0-2026-12-05-go-p1-9-contracts) | `verdicts-2026-12.md` |
| [Fira Protocol V1 (Sherlock #47): P0 2026-12-05, GO P1 priority 2](references/verdicts-2026-12.md#fira-protocol-v1-sherlock-47-p0-2026-12-05-go-p1-priority-2) | `verdicts-2026-12.md` |
| [Seamless Leverage Tokens (Sherlock #39): P2 2026-12-05, PoC drain finding](references/verdicts-2026-12.md#seamless-leverage-tokens-sherlock-39-p0-2026-12-05-go-p1-limited) | `verdicts-2026-12.md` |
| [Extended (self-hosted, Critical up to USD 500k): PARKED 2026-12-05, no payable finding in public Solidity, engine private](references/verdicts-2026-12.md#extended-x10-ltd-self-hosted-securityextendedexchange-critical-up-to-usd-500k-parked-2026-12-05-no-payable-finding-in-public-solidity-engine-private) | `verdicts-2026-12.md` |

## Register notes

- Shortlists, cross-checks and scope-drift scan: `references/register-notes.md`
- Partial recon negatives: `references/partial-recon-negatives.md`
- Live-only source-scope notes: `references/immunefi-source-scope-targets.md`
- Pendle Boros: `references/pendle-boros.md`

## Register hygiene

Change an entry, then compare the LF-normalized length
(`len(open(path, newline="").read().replace("\r\n", "\n"))`) before and after, keep the delta at or below
zero by compacting the largest older entries in the same pass, and report both numbers. The 100,000 cap
counts LF-normalized text, so raw Windows byte counts overstate it by about one char per line.

When a patch reports a non-exact or context-aware match, re-read the lines above and below the edit.
Approximate matching can consume the tail of the preceding sentence and silently drop a clause.

A newer skill or later session on the same target is authoritative: point this register at it, put a
superseded-status line on older maps, and keep the entry as a verdict summary, not a second full map.

Status columns are snapshots at filing. Query the platform (`list_my_submissions`) before a follow-up or a
close, because a stale `new` is often already `duplicate` or `rejected`. Another session can write this file
mid-task: re-read before each patch, then verify section count and LF size, since a lost section produces no
error.

- A target-scan recommendation is a lead, not a GO. Before starting a target a scan names, re-read the current-month register entry and the local `engagement-status.md`; a scan's "no register entry" can be stale, and a parallel session may have parked the target the same day. For prior-work, search the audit tree and the session DB: `sqlite3 file:C:/Users/<user>/AppData/Local/hermes/state.db?mode=ro "select m.session_id,m.role,substr(m.content,1,220) from messages_fts f join messages m on m.id=f.rowid where messages_fts match '<target>' order by m.timestamp desc limit 40"`, excluding the current session id; corroborate every hit against the artifacts.

## Procedure lives in the companion skills

Do not re-derive campaign procedure from this register. It is in `audit-competition-hunt`:
acquisition and build (Windows npm git-dep workaround, public exports missing the test tree),
reading `SECURITY.md`/`Known_issues`/`audits/` first and mining accepted-behaviour entries for the
invariants they assert, working an audit finding as a lead plus the sibling-gap guard scan,
non-vacuous invariant campaigns, Anchor `init_if_needed` semantics, and Box offload quirks.
Code-age vs listing-age verification is in `new-feature-bug-hunt`; rep/KYC/deposit gates in
`bugbounty-target-selection`.

## References

- `references/verdicts-2026-11.md`
- `references/verdicts-2026-12.md`
- `references/register-notes.md`
- `references/usdt0-2026-12-04-correction.md` (authoritative USDT0 close-out)
