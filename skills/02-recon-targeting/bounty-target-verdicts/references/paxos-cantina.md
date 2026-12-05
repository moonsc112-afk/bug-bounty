# Paxos (Cantina) — PARKED 2 Dec 2026, verified negative, do not submit

> Pass 1 (EVM) and pass 2 (Solana) ran 2 Dec 2026 and both closed verified-negative. A deep RE
> rebuild with Solana 1.18.18 / platform-tools v1.41 reproduced the deployed .so byte-identically
> from HEAD `90325c5` (sha256 `081d1df9...`), closing the Solana provenance gap. Do not campaign
> and do not re-run the same passes.

Shared post: @BugBountyFYI status 2127436256048988359 (30 Nov 2026) claims "New bug bounty
program: Paxos, fresh scope, no duplicates yet, up to $1,000,000". Verdict: two core claims false.

Program: `https://cantina.xyz/bounties/6a6ef71c-383d-4357-85c1-a0d1dbb6659b`, company `paxos`.
- `createdAt` 2026-02-15, `timeframe.start` 2026-03-27, no end, status live. Launch announced
  27 Mar 2026 by Paxos and Cantina blogs, so 8 months old at the post date, not new.
- `totalFindings: 144`, so "no duplicates yet" is false.
- `kycRequired: true`, `submissionFee: 20.00` (Cantina deposit, refundable except spam/AI/inflated).
- `totalRewardPot: 1000000`, `currencyCode: USDG`, aggregate payout cap $2M/year, all maxima
  discretionary and reclassifiable by Paxos.
- Core Smart Contracts: Critical $1M, High $250k, Medium $25k, Low $5k.
  Web/API: Critical $50k, High $15k, Medium $5k, Low $1k.
- 7 repos: paxos-token-contracts, pyusd-contract, usdg-contract, usdp-contracts,
  paxos-gold-contract, cross-chain-contracts, solana-programs.
- Web assets: dashboard/pax-admin prod and sandbox, api/auth-api/oauth/ws, FIX gfix hosts, paxos.com.
- Live supplies (Ethereum, 2 Dec 2026): PYUSD 1.327B, USDG 380.1M, PAXG 442,844.87, USDP 20.59M.

Audit depth: every repo ships audit PDFs, Zellic (stablecoin, PAXG V2, signature validation,
Bitmap Nonce Delegate, Mint Controller + patch), Trail of Bits (PYUSD, USDP, PAXG, cross-chain),
Halborn (domain separator, token contracts), ChainSecurity and Nomic Labs (USDP, PAXG), CertiK (PAXG).
Well-audited, so verified negatives are the expected outcome.

Competition evidence: public repo `Tejanadh/paxos-security-research` (28 May 2026) targets this
program with (1) USDG OFTWrapper non-upgradeable missing inbound rate limit `0x147BdE4F...`,
status "ready for submission", and (2) USDG V3 payout-group share divergence, not submittable at
live multipliers (~1.0076x). Both surfaces are now public.

Policy kills: program excludes "issues whose only impact is incorrect calculation or distribution
of on-chain rewards in the USDG contract" (rewards code touching balances/mint/burn/transfer/roles
stays in). Cantina's framework, adopted by the program, lists "Most issues related to rate
limiting", admin errors, malicious admin, known issues and automated-tool reports as out of scope.

Fresh slice (the only defensible work; all verified negative in the pass section below): `BitmapNonceDelegate.sol` (commit 11 Nov 2026, EIP-7702 nonce
grouping, Zellic report shipped beside it) and PAXG V2 (commit 28 Apr 2026, Zellic). Solana
`minter-controller` (rate limit, whitelist, admin transfer) matches the WSL Anchor toolchain.

Do not confuse with `E:/audit/paxos-labs/`: that is Paxos Labs on Immunefi (Transit/PAXGy, 15
addresses), parked 25-26 Nov 2026 with verified negatives and an F-01 byte-match failure. Different
org, different scope.

Artifact: `E:/audit/paxos-cantina/VERDICT-PAXOS-CANTINA.md`.
Re-check: Cantina opportunities API item, `totalFindings`, repo commits for paxos-token-contracts.

## Pass 1 and 2 (2 Dec 2026): both verified negative

- Bitmap Nonce Delegate: Zellic 3 informational; 96/96 tests pass on Foundry 1.9.0 but need
  `--hardfork prague` (default Cancun fails EIP-7702). No deployment address in repo/docs and
  Blockscout Ethereum search is empty, so the "deployed and actively used" gate fails. Unpayable.
- PAXG V2: live impl `0x7da4c5D9...` verified, deployed source matches HEAD (43 exact, one
  `virtual` keyword diff in ClaimableRewardsBase, one test-only file missing). Zellic Apr 2026 had
  one informational (cancelPermits frozen asymmetry), fixed live. 12/12 fork tests at block
  26,541,876: migration slots, OFAC frozen mapping, frozen transfer, unprivileged mint, reinit,
  permit replay, EIP-3009 replay, cancel, domain separator. Verified negative.
- Solana minter-controller: live program `G1SRHec1...`, immutable, 25 recent MintToken txs; mint is
  PYUSD, rate capacity 500M. Live code is post-audit HEAD with `mint_to_checked` (audit scope
  `7fafbe6`). Exact rebuild with Solana 1.18.18 / platform-tools v1.41 from HEAD `90325c5`
  reproduced the deployed .so byte-identically (sha256 `081d1df9...`), so source equals bytecode.
  Admin and minter_authority are single EOAs and the mint multisig is m=1; centralization/key
  risk, excluded by policy. Verified negative.
- Artifacts: `E:/audit/paxos-cantina/PASS1-EVM-BITMAP.md`, `E:/audit/paxos-cantina/solana/REPORT.md`.
  Do not submit.
- Deep RE pass: deployed `.so` 341,400 B sha256 `081d1df9...` vs local HEAD build 284,960 B
  `3563b81e...` (cargo-build-sbf 2.2.1, platform-tools v1.44, rustc 1.79). Same syscall set,
  instruction names, embedded source paths and 440-byte entrypoint; MintToken handler structurally
  matches (deployed 0x23570, local 0x1b208) and the live tx confirms `ac89b70e` + `MintToChecked`.
  No hidden handler or foreign invoke. Exact match NOT proven: 22% `.text` delta and the 1.18.18
  rebuild did not complete. Artifact: `E:/audit/paxos-cantina/solana/DEEP-RE-PASS.md`.
