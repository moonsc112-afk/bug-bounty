# USDT0 (Immunefi) status, closed 2026-12-04

SKILL.md cannot take the update because it is already over the 100k character limit; this file is the authoritative USDT0 entry.

## CLOSED 2026-12-04, no payable finding

Coverage: Lockbox ETH, Arbitrum, Optimism (PASS2), Plasma, Sei, Ink (P1-TRIO), Hedera, Tempo, MegaETH, Stable (P1-EXPANSION), Stable converter source (P1-DEEP), Stellar views and OneSig signers, IOTA Move state via CLI (P1-NONEVM). Scope guard expanded to 42 EVM rules from the page's embedded assets payload (47 entries: 42 EVM, 4 non-EVM, 1 meta).

Why no submission: all EVM legs are standard OFT with mint/burn gated to `oftContract`, proxies under the 3-of-5 Safe, and LayerZero 3-of-3 DVN on every pathway. Stellar is active and clean: peers to eight chains correct, pause false, no rate limit, OneSig 5 signers threshold 3 matching the EVM Safe. IOTA is frozen: only peer 30101 (ETH IOTA adapter), other peers dead, rate limit 0 blocks transfers per `try_consume_rate_limit_capacity` disassembly.

Only unfinished review: Tempo source is not public (repo 404, Sourcify no match, explorer HTML-only). Audits GA-36/GA-58/OZ-17 report zero findings; token mint from a random caller reverts `Unauthorized`.

Reopen only on a new deployment or proxy upgrade, a newer source commit, IOTA unfreeze or mesh re-peer, a new page asset, or Tempo source becoming public.

Do not re-run the closed legs. Artifacts: `E:/audit/usdt0/CLOSEOUT-2026-12-04.md` plus the P1 files in the same directory.
