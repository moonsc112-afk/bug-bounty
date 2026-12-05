# Register notes

Shortlists, cross-checks and scope-drift notes moved out of SKILL.md on 2026-12-04.

## Partial recon negatives

Pass-1 leads in `references/partial-recon-negatives.md`: USDT0, Cap, Hyperlane Mailbox, BlazePhoenix
contracts and web/MCP/SDK. Do not re-run without new code or a resolved scope question.


## Other parked targets (brief)

- **Stargate** (Immunefi USD 3.5M): lzMultiCall bypass reverts at ABI decode; intent code owner-gated;
  pools audited. No candidate. `E:/audit/stargate/`.
- **Origin** (Immunefi USD 1M): adapters validate inbound; wOETH Master/Remote accounting no double
  count or drain. No candidate. `E:/audit/origin/`.
- **1inch Solana** (Immunefi USD 500k): no drain; donation stuck-escrow disproven. `E:/audit/1inch/`.

- **Metric** (Immunefi $500k): oracle pusher audited by Zellic twice; solvency and binTotals negative
  over ~2.84M calls. `E:/audit/metric/`. SwapMath fix pending, out.
- Base Everest (Cantina $250k): Solidity exhausted (9 audits, Slither clean); pause 8/8, Rust nonce
  3M iterations clean. Rust/devnet blocked; use Docker/Box. `E:/audit/base-everest/`.
- **Arcadia**: verified-negative across CowSwapper, Metadex03, slippage, fork-state, debt, Merkl,
  UniswapV4/Slipstream/Staked/AlienBase, deep core 8192 calls, Robinhood 34/34, multi-bidder auction
  (5.543 WETH conserved); NotClaiming = recipient trust. `E:/audit/arcadia/`.
- **rNEAR / Rhea**: verified-negative pre-hack; post-hack burrowland KYC-gated. `E:/audit/rhea/RNEAR-TRACE.md`.

- **Alchemix V3 (Immunefi, max USD 150k)**: PARKED 28 Nov 2026, High conditional. Re7ETHMidas double-count window
  is real, and VaultV2 `maxRate` is bypassable by banked time: `accrueInterestView` uses elapsed since
  `lastUpdate`, so a quiet vault banks cap while the keeper clear does not reset it. Banked PoC PASS:
  Bob +0,698630136 ETH, remaining depositor -1,026595516 ETH on 30 ETH (3,42%). Live MYT
  `0x91b8657aea26Caa8A0E9D6DD4E24727Ccf32F822` has maxRate 100% APR, 999,89 WETH, idle ~24h, but Re7 is
  not among its 3 adapters (pre-deployment); strategy cap 20 ETH (~USD 60k). Evidence
  `E:/audit/alchemix/P1-NOTES-2026-11-28.md`, `E:/audit/alchemix-poc/`. Do not submit without a live Re7
  allocation and a keeper-race PoC; the team test already calls the window known.


## New target selected (28 Nov 2026)

- **Flux Finance (Immunefi, max USD 550k)**: P0 gate GO conditional, P1 28 Nov 2026
  early negative for High. Compound V2 fork with permissioned assets (OUSG); Comptroller
  function set is identical to Compound, custom logic is only KYC/sanctions in
  `CTokenModified`/`CTokenCash`. OUSG's `_beforeTokenTransfer` enforces KYC, so a non-KYC
  cOUSG holder cannot redeem; non-KYC cOUSG transfer is a compliance bypass, not loss of
  funds. Storage layout matches. Normalized `forge fmt` diff shows cToken accounting is
  identical to Compound; Comptroller changes are only 0.98e18 collateral-factor cap, ONDO
  reward address, and constructor admin. No High path. Park Flux. Evidence `E:/audit/flux/P0-GATE-SHEET.md`,
  `E:/audit/flux/P1-RECON.md`, diffs in `E:/audit/flux/diffs/`.
  - P2 accounting diff (28 Nov 2026) re-verified the same negative with tool evidence instead of reading:
    `forge inspect CErc20DelegatorKYC storageLayout` versus `CCashDelegate` shows 22 fields with identical
    slot and offset (only AST type ids differ), `ComptrollerStorage.sol` differs only by import path, and
    `ExponentialNoError` (newly inherited) has constants and structs but no state variable. CF cap 0.98,
    ONDO reward address and constructor admin remain the only Comptroller changes, all admin or config bound.
    PARK confirmed, do not reopen without new Flux-specific code. Artifact `E:/audit/flux/P2-ACCOUNTING-DIFF.md`.


## Shortlisted, recon only, not worked

These came from a live-platform survey and were vetted only to the gate, scope and
payout level. Do not treat them as worked surfaces or as parked negatives.

- **Rain (Cantina)**: `E:/audit/rain/p0-gate-sheet.md`, `engagement-status.md`,
  `p1-scope-brief.md`. Live since 16 Oct 2026, USD 100k pot, USD 5 fee, KYC required,
  32 findings at selection. Scope is WEBSITES AND APIs ONLY (`rain.xyz`,
  `raincards.xyz`, `raincards.com` plus subdomains), no smart-contract assets. Only
  Critical (unauthorized movement/theft of user or partner funds) and High pay; the
  operator's loss-of-funds criterion matches the Critical lane only. P0 conditional go.
  P1 is blocked on the operator joining and completing Cantina KYC; downstream phases
  are `[TOFILL]` placeholders. Do not test production beyond non-destructive actions on
  accounts the operator already controls, and do not open partner accounts.

- **Superform v2 (Cantina)**: RECOMMENDED fresh SC target from the 26 Nov 2026 scan.
  `E:/audit/sc-target-scan-2026-11-26/{P0-GATE-SHEET.md,RECOMMENDATION.md,API-EVIDENCE.md}`,
  now with P2 at `E:/audit/superform/P2-RECON.md` and `scope-addresses.json`.
  Live since 1 May 2026, 199 findings over 209 days, USD 100k pot plus $UP, USD 20
  deposit, KYC to join, no rep gate. Solidity SC only, payable asset `v2-periphery /src`.
  Scope says "latest main": main HEAD is `30027208` (5 May 2026), while the repo's default
  `dev` branch is 25 Nov 2026. Do not repeat the P0 error of treating dev as main; confirm
  branch in P1. README says `src/vendor/` NOT IN SCOPE while the page says all `/src`.
  P2 byte-matched 9 core deployments on Ethereum/Base/HyperEVM/Flare to the repo's
  generated bytecode after masking immutables and metadata; each source file is identical
  to its deployed source commit and to main.

  A later Base recheck covered 12 deployments: 11 match `main` (5 exact, 6 after masking);
  the docs-canonical SuperVaultBatchOperator `0x73d3f46d` is a `dev` V2 build (3,595
  bytes), not `main` (3,576 bytes at `0x3047601e`), so treat that operator as UNVERIFIED
  for `main`-scoped work. Post-audit surface is mainly
  `SuperVaultExecutor` (ERC4337 session keys), `SuperVaultBatchOperator`, Pendle PT V2,
  Morpho oracles, and SuperformGasOracle. Critical pays USD 20k-100k for explicit
  loss-of-funds classes. Confirm whether v2-core is separately payable before core-only work.
  P3 26 Nov 2026: Executor 16/16 negative; Strategy 19/19 unit, 9/9 invariants, fork PoC
  F-ST-01 Medium conditional (0-decimal asset permanently locks escrow assets; no live
  0-decimal vault). P1 27 Nov: F-VA-01 late-depositor fee overcharge confirmed on live Base fork
(100k deposit, 411.48 USDC loss, 10% fee, main commit 3002720); GO submit as High, distinct from
Octane rounding and GetRecon PPS frontrun. Zero live 0-decimal vaults, so F-ST-01 stays conditional.
Artifacts under `E:/audit/superform/findings/`.




## Sherlock scope-drift scan and new target gates (26 Nov 2026)

Reference: `references/symmio-and-sherlock-scan-2026-11-26.md`. 41 programs scanned: 30 with repo
pins, 11 address-only, 7 pins 404. Drift is a disqualifier, not a lead: a pin far behind HEAD
means the live code is not paid (SYMMIO: 1,224 ahead and 0.8.5 out of scope). Top drift: SYMMIO
1,224; Mellow 729; IOTA 284; 40acres 205; Midas 109; Union 102 (pin 2023). Scope near code by
payout: Aave V4 USD 2.5M (26 ahead), Cap USD 1M (0, stale), Scroll 250k (go-ethereum), Tenor
200k (9), Puffer 100k (11), USX 100k (0; parked 28 Nov 2026, see `references/usx-sherlock-273-2026-11-28.md`), Vesu 50k (1). Address-only, not worked: Veda USD 1M,
Moonwell 250k, Babylon/Paradex/Aero 500k each. Gate sheet: Superform v2 pays only `v2-periphery`
`/src` (v2-core OUT), Critical 20k-100k, 50/50 USDC/$UP, USD 20 fee, KYC; Royco 10% min 50k max
250k, 10 assets, six audits; Intuition 10% min 5k max 100k, 16 assets, TVL untracked, five audits
and a long known-issues list.

Follow-up 26 Nov: Aave V4 #300 Critical USD 100k-2.5M, 34 files, TVL USD 776.8M; pass1-5 verified-negative on pin, see `E:/audit/aave-v4/pass5-2026-11-27.md`. Tenor #407 20k-200k, 54 files, nine audits. Puffer #355 25k-100k, 53 files, 20+ audits. Superform fresh map: 255 commits and 274 files since
the Nov 2025 audit, but only 12 added and 1 modified in src (SuperVaultExecutor, BatchOperator,
UpOFT/UpOFTAdapter, Morpho and gas oracles); the PPS oracle files have zero commits.

Scoped-ref and delegation verification rules: `references/scope-ref-verification.md`. Resolve the
scoped ref with `gh api repos/<r>/commits/main`, never `pushed_at` (any-branch, makes an old main
look fresh), and pass that exact sha to any delegated review; then re-check the child's
`git rev-parse HEAD` and every "file absent" claim at the sha, because a child can clone a feature
branch and report the wrong tree. Sherlock keeps a 250 USDC deposit per report and forfeits it for
AI-generated reports, so the operator writes the final narrative.


## Cross-checking a shared target list against prior work

When handed a pasted list of bounty programs and asked which ones are untouched,
classify every entry from evidence, not from memory:

1. Parse each entry into (program name, platform, announcement URL or status id).
   Match by that identity, not by project name: a build/integration bounty and a
   bug bounty for the same protocol are different programs, and a closed build
   bounty does not mark the bug bounty as worked. One org can host several live
   bounties with different slugs and scope, so a rejection or parked verdict on
   one slug says nothing about a sibling slug: compare the exact slug and the
   in-scope assets before transferring a verdict.
2. Batch the history check. For more than a few targets, query the Hermes
   `state.db` read-only with sqlite3 (`sqlite3.connect('file:' + path +
   '?mode=ro', uri=True)`) and group `messages` by anchor, session and role
   instead of issuing one `session_search` call per name.
3. Anchor on distinctive strings: platform + program name, an announcement
   status id, or a repo path. Never substring-scan short generic tokens like
   `exactly`, `cosmos`, `metric` or `raac`, case-insensitive matches hit
   ordinary prose and unrelated strings, so every hit needs context checked.
4. Promote a hit to "worked on" only with artifact evidence: a clone under
   `E:/audit` or `E:/bug bounty`, a TRACE/notes/verdict file, a fuzz harness, a
   PoC, or an entry in this register. A mention in a research PDF, aggregator
   dump or scouting list is a mention, not work.
5. Report both buckets with counts and evidence paths, and label depth
   separately: surveyed with no finding, active campaign, or finding submitted.
   State plainly when a program appears only in a list.
6. Close with a short numbered set of next actions (vet one target, rank the
   untouched ones by PoC feasibility, or resume the active campaign); this user
   picks from numbered options.

Absence from this entry is not proof a target is untouched: check session history and `E:/audit` before claiming first pass. When the operator says a target ran in a cross session, locate that session and reconcile its artifacts instead of re-hunting. On a live diamond, `proxy()` and a version label are not authority: call `integrations()` and the proxy's `hasRole(CONTROLLER, controller)`. Keep the register under its size cap; when adding an entry, compact a stale paragraph in the same patch rather than appending.
Keep this register under the skill size limit: when adding a new verdict, compact
an older verbose entry in the same patch instead of only appending. WHY: a full
register stops accepting patches exactly when a new finding needs recording.


