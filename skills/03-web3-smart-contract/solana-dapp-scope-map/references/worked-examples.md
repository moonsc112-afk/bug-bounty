# Worked examples

Numbers below were produced on 29 Nov 2026 by the pipeline in this skill.

## Drift to Velocity (relaunch, closed source)

- `app.drift.trade`: 27 programs. Core `dRiftyHA...` 6.67 MB, deployed 2026-06-29,
  authority `8jj7z...`. Vaults `vAuLTsyrv...` 2.26 MB, authority `Ad21qw...`.
- `app.velocity.exchange`: 28 programs. Core `vELoC1aud...` 5.24 MB, deployed
  2026-11-26. jit-proxy `J1TPRoXC...` 648 KB, deployed 2026-09-07. Vaults reused.
- All three first-party programs share the same upgrade authority `8jj7z...`, a system
  account with 2.3 SOL, not a multisig.
- Incident: 1 Apr 2026, about $295M, social engineering of multisig signers, not a
  contract bug. Relaunch as Velocity, USDT-settled, DFX recovery token.
- Bounty: old Immunefi page 404; Velocity page says bounties are paused. Critical is
  10% of funds affected, min $10k, max $100k. Audit duplicates are out of scope. PoC on
  a privately deployed mainnet program is required.
- Source: `velocity-exchange/velocity-v1` is not public; `protocol-v2` is archived.

### Audit as an exclusion list

OtterSec report, 382 pages, audit window 19 Jun to 20 Jul 2026, commit `9c330b1`.
154 findings: 0 Critical, 41 High, 109 Medium, 1 Low, 3 Informational.
All marked resolved. The report never mentions `jit-proxy` or the loader upgrade
authority, and does not cover the web app, SDK or keeper bots. Vaults code was in scope
(finding ADV-133 references the vaults program).

Practical result: the only surfaces not pre-covered are jit-proxy, the web app, and
post-audit changes to a closed-source binary.

## Orca (active bounty, open source)

- Bounty: max $500k, High flat $50k, Medium $10k, updated 2026-11-27. Assets in scope:
  `whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc` and
  `StaKE6XNKVVhG8Qu9hDJBqCW3eRe7MDGLz17nJZetLT`. Source `orca-so/whirlpools` builds
  and its `declare_id!` matches the in-scope asset.
- Map: `https://www.orca.so/trade` yields 17 programs. The root page yields zero, because
  it is a marketing site.
- Out-of-scope first-party programs the app calls: `iwhrL` Immutable Whirlpools
  (1.5 MB, no authority, deployed 2026-05-18), `wpAuto` (215 KB, 2026-07-06), `TACLk`
  (147 KB, 2026-10-16, also in the `/stake` bundle).
- TVL distribution: the public pool list returns 14,983 pools, $546.32M TVL, all under
  config `2LecshUwdy9xi7meFgHtFJQNSKk4KdTrcpvaB56dP2NQ`, whose owner is `whirLbMiic`.
  `iwhrL` has exactly 5 pools (filter `dataSize: 653`), with about $55k USDC visible in
  vaults and the rest unpriced tokens.

Result: the money sits in the in-scope program. The scope gap is real but small, so the
check is one `getAccountInfo` on the pool before building a PoC.
