---
name: defi-bounty-predive
description: "Use before DeFi audits: target go/no-go and bug patterns."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [bug-bounty, defi, target-selection, audit, solana]
    related_skills: [bounty-target-verdicts, evm-bounty-source-audit, bugbounty-target-selection, new-feature-bug-hunt]
---

# DeFi bounty pre-dive and pattern hit-list

> **Spoke of `evm-bounty-source-audit`, go/no-go stage only.** Run it before the audit to settle economics and pick a hit list, then continue in `evm-bounty-source-audit`. Do not hunt, harness or report from this file.

## When to Use

Load this before opening a DeFi/EVM or Solana token target's code: when
shortlisting a new bounty, when an existing verdict register has no entry for
the protocol, or when starting a fresh audit pass and needing an attack-order
shortlist. Do not use it to re-open a target already parked with evidence in
`bounty-target-verdicts` unless new code shipped.

Two decisions in one place: **is this target worth a session**, and **which
class to attack first once it is**. Consult `bounty-target-verdicts` first to
avoid a protocol already parked with evidence. Then apply this skill before
`evm-bounty-source-audit` (acquisition -> static -> fuzz campaign).

Concepts adapted from the `web3-audit` skill in `elementalsouls/Claude-BugHunter`
(skill text CC BY 4.0); rewritten and trimmed for this workspace.

## 1. Pre-dive economics: kill before you read

A session spent on a low-payout, heavily audited protocol is a lost session,
even if you find a real bug. Compute these numbers first.

**Hard kills**

- `max_realistic_payout = min(0.10 * TVL, program_cap)`. If under $10K, skip
  unless the target is a stepping stone for a named client.
- Read the payout table, not the `allowedSeverities` array. A program can list medium and low as allowed and still publish no payout for them, while High is capped far below the headline. Count only classes with a published amount, and record the cap; a USD 1M pot that pays only Critical is not a USD 1M target.
- Treat the repo package version and the on-chain implementation ID as independent. A repo snapshot can say 1.4.1 while its code reports ID 1.7.0, and the live implementation can report 1.5.0; semver order does not identify live. Read `ID()`, `version()`, or `FLAVOUR()` on every in-scope implementation and audit the verified source that matches those bytes, not the repo snapshot that looks newest.
- TVL below $500K with no high floor: the severity matrix pegs payout to a
  percentage of TVL, so even a valid Critical pays little.
- Two or more top-tier audits (Halborn, Trail of Bits, Cyfrin, OpenZeppelin)
  on a small, simple protocol: the cheap bugs are gone.
- Fewer than 500 LOC and a single A -> B -> C flow: attack surface too small.
- Pays only points / airdrop units with no published conversion: not a payout.
  Do not treat it as equivalent to a cash bounty.
- Finding requires the team or admin to act maliciously: most programs list
  centralization risk as out of scope or downgrade it. Check the brief.
- Validate every scope address before deep work: exactly 42 characters and
  `eth_getCode` non-empty on the named chain. A 39-hex-digit address is a typo,
  not a target. Correct it from the explorer and get written confirmation from
  the program before building a fork PoC. Why: a paid asset can be unreachable
  when the scope table itself is malformed, and a PoC against a corrected-only
  address invites a scope dispute.

**Soft kill**: current version audited by a top firm AND codebase over 500K
LOC. Expect tens of hours for maybe one finding; proceed only with a floor
over $50K and protocol-specific expertise.

**Scorecard (go at 6 or more of 10)**

| Signal | Points |
|---|---|
| TVL over $10M | +2 |
| Critical bounty at or above $50K | +2 |
| No top-tier audit of the current version | +2 |
| Deployed under 30 days ago (check code age, not listing age) | +1 |
| Protocol already hunted before | +1 |
| Source available with NatSpec comments | +1 |
| Upgradeable proxies (new surface, but check admin path) | +1 |

- On Solana, derive scope from the frontend before reading code: fetch the dApp
  page, extract its JS bundles, pull every 43-44 char base58 string that decodes
  to 32 bytes, and classify with `getMultipleAccounts`. Then check each
  executable program for source availability, bounty status, and loader upgrade
  authority. A paused bounty, a closed-source program, or an audit whose
  findings are excluded as duplicates is a hard kill regardless of TVL, and a
  bundled program the app actually calls can differ from the one the docs name
  (a rebrand or relaunch usually ships a new program ID). Read DefiLlama's
  `parentProtocol`: a child slug with no TVL series means the headline number
  is the family aggregate, not the program you are auditing.
- Turn the headline cap into a real number before ranking. Pull DefiLlama
  `currentChainTvls` for chain-level TVL, then measure funds actually held by
  the in-scope contracts: take the collateral token addresses from the repo's
  deploy config JSONs and batch `eth_call` with selector `0x70a08231`
  (`balanceOf(address)`) for each token against every in-scope contract on that
  chain. Price the balances with
  `https://coins.llama.fi/prices/current/<llama-chain>:<address>`. Sum per
  contract and per chain; that is the `funds directly affected` base for a
  percentage reward formula. A program floor still pays when the percentage
  comes out below it, so report both the computed percentage and the floor.
  Why: repeating the advertised maximum overstates a target whose TVL and
  per-contract holdings are an order of magnitude smaller.
- Count only the reachable leg for a percentage-of-funds cap. Balances in an
  adjacent contract the vulnerable path cannot move (a treasury whose only exit
  is a management function, a vault the buggy contract has no authority over)
  are not funds at risk even when they sit one call away. Compute the percentage
  on what the vulnerable path can actually extract, then compare it with the
  floor. WHY: a 200k cap beside a multi-million treasury reads like a full
  payout and is really a few-hundred-k ingress, so the ceiling is tens of
  thousands.

Read an existing audit's **scope-exclusion** section first. What the auditor
explicitly did not cover (oracles, governance, off-chain, frontend, admin) is
the highest-yield place to look.

- Build a **DO-NOT-REPORT list** from every finding in every completed audit,
  regardless of status: `Acknowledged`, `Risk Accepted`, `Code Partially
  Corrected` and `Fixed` all bar the mechanism, because the general
  "previously documented in completed audits" clause is wider than the page's
  known-issues list. Include every impact the program policy excludes.
  Acknowledged residuals (timing, MEV, frozen-account edges) stay non-eligible
  even when reproducible. Dedup is by root cause, so a new trigger or a new
  victim on the same branch is still the same finding. Re-reporting one burns
  the only submission that counts as first. For repo-hosted targets, run `git show <sha> --stat` and read the test diff, not only the scoped `-- src/...` diff, then grep the test tree for characterization tests that pin the behaviour as intended. A commit that removes a guard or override often updates its tests to assert the new behaviour; a test that asserts it is a design ruling, not an unfixed bug.
- Dedupe audit PDFs by extracted text and scope section, not by filename:
  versioned reports often repeat the same findings with a new date and final
  commit. Treat them as one report with several reviewed commits.
- Verify the deployed source against the LAST audited commit before calling a
  surface new. `git rev-parse <commit>:src/X.sol` versus
  `git rev-parse HEAD:src/X.sol` proves blob identity without a text diff. If
  the blobs match and every post-audit commit touched only tests, scripts or
  config, the shipped code is exactly the audited code and a code-level hunt
  is a dead end.
- For a live asset whose repo is unclear, see
  `references/live-bytecode-provenance.md`: resolve the proxy implementation,
  query Sourcify, identify the actual codebase, verify tags and license, and
  check every scope version label on-chain.
- Do not conclude 'no positions ever existed' from sparse block sampling.
  Sampling every N blocks misses short-lived debt. Use an archive-capable
  `eth_call` endpoint and binary-search a monotonically increasing counter
  (`fixedPosUuid()`, loan id, or the first nonzero `totalBorrowShares`) to
  bracket the first and last live position, then fork at those blocks. Record
  the RPC and block numbers. An endpoint that serves historical `eth_call`
  and  `eth_getCode` can still reject `eth_getLogs` (publicnode 403, BlastAPI
  429), so state probing is the fallback. Before asking the operator for a
  paid RPC key, test keyless archive-log endpoints: `https://56.rpc.thirdweb.com`
  serves historical `eth_getLogs` on BSC with a hard 1000-block window per
  request (error -32005 above that). Chunk accordingly and filter by topic0
  computed with `cast keccak "Event(type,...)"`. Get the parameter count
  from the actual ABI: a wrong uint count yields a plausible-looking topic0
  and zero logs, which reads as 'no activity'. Validate a new topic0 against
  one known historical log before trusting an empty result. A false negative
  here turns a payable repay/liquidation path into an incorrect park verdict.
- When a deployed implementation is unverified on Sourcify, compare selector
  maps and function-body spans before claiming a source-level bug. Live code
  can lack a modifier that repo source has (version drift, not a defect in
  HEAD). A permissionless guard drift still needs attacker-causable value
  loss and a novelty check against prior audits before it is submittable.
- Unverified proxy implementations are usually attributable without an explorer.
  Compile each candidate repo contract with the pinned toolchain, mask CBOR
  metadata, immutable slots and library links, then compare runtime code. A
  20-implementation set resolved 19/20 byte-identically this way; the holdout
  was ABI-identical but 43 bytes off and could not be pinned. Fall back to
  EVMole selector Jaccard only after that. Record which immutables remain
  unattested instead of leaving the proxy set as dark matter.
- A vault with totalSupply 0 is a fee sink, not a share-price surface. Before
  modeling donation capture, check totalSupply, whether the teller/accountant
  actually point at that vault, and whether enter/exit are granted to any role.
  A transfer donation to a zero-supply vault has no LP to dilute. But a
  zero-supply vault that still holds pending rewards or 1 wei dust is not a
  dead surface: the next depositor captures the residual, and OpenZeppelin's
  virtual offset changes the share count (10 assets into 0 supply with 1 wei of
  assets can mint 5 shares). Check `rewardData`/pending and the dust, not only
  `totalSupply`.
- An audit of a deployer or assembler that explicitly excludes the underlying
  stack is not evidence that the stack is clean. The exclusion sentence names
  the real unaudited contracts.
- Diff the cloned repo against the audit's file list and its final reviewed
  commit. Files in the repo but absent from that list, and commits after that
  hash, are the first places to look for genuinely new surface. Confirm a
  deployment record before treating an unaudited file as live.
- Establish a build/test baseline before calling anything a bug: compile with
  the pinned toolchain, then trace each failing fuzz test to its revert site.
  A failure caused by harness setup (oracle or mock never wired) is harness
  debt, not a contract finding. Say so explicitly and move on. For a Foundry
  repo that dies on duplicate `deployCode` definitions, work in a scratch copy:
  delete nested `lib/*/lib/forge-std` dirs and write an explicit `remappings.txt`
  listing every top-level lib prefix, because auto-detected remappings after
  the deletion can still omit the main dependency prefix.

## 2. The one rule

Read **every sibling function** of the one you are reviewing. If `vote()` has
a modifier, check `poke()`, `reset()`, `harvest()`. A missing modifier on a
sibling is a recurring Critical pattern. Same for a fast path: if one branch
returns early, check which state updates it skipped.

Verify a missing modifier against the test tree: grep for a happy-path call
with no `vm.prank` on the unguarded function and compare it with the sibling's
authorization test. Why: a passing unprivileged happy-path test is repository
evidence that the check is absent, and it removes the "refactor, not bug"
rebuttal.

**An off-chain-only view that overstates health is not a payable finding by
itself.** Trace the server-authorised call to its on-chain state change and
attempt the unbacked borrow or withdrawal on a fork before investing. If the
state-changing path still reaches the real guard (for example a card-collection
entrypoint forwarding the account as borrower into `checkBorrow` ->
`InsufficientAccountLiquidity`), the observable impact stops at a failed user
transaction, which most programs exclude as griefing. Why: a view no
state-changing path trusts cannot move value, and an audit's out-of-scope
observation built on that view will be rejected as known. Also check the view's
control cases: if it passes for an account with no position at all, it is a
it is a weak authorisation signal rather than a collateral bug.

**Role concentration is not a finding by itself.** Before writing it up, measure
what the concentrated address actually controls: share supply, liabilities, and
whether the attacker pays the value they hope to recover. A fee paid into a
vault is a donation, and a vault with zero share supply or an admin-set
exchange rate cannot be diluted into a profit. Demand an unprivileged actor, a
positive net balance change, and a novelty check against the known-issue list.

## 3. Ten-class hit-list

A chain appearing in an Immunefi address list does not mean the core protocol is deployed there. Enumerate the actual asset descriptions per chain: a sidechain may list only `USDp`, `TokenP`, bridge, flashloan, and access-manager modules with no protocol diamond. Live core getters such as collateral lists, fee curves, oracle hyperparameters, caps, and surplus buffer cannot be read through an authorized target in that case. The absence of a repo config file is a scope-composition fact, not a recoverable local gap. For bridge tokens, read the in-scope `BridgeableTokenP` or `lz-USDp` getters directly: principal, fee rate, daily and global limits, isolate mode, balances, and recipient. A live zero fee rate on many chains is a published DoS precondition, not a loss-of-funds candidate.

Work down this list in order; the first four historically produce the most
Critical findings. Full variants and grep probes in
`references/pattern-catalog.md`.

1. **Accounting state desync** (rank 1): two variables meant to stay in sync;
   one path updates A but not B; a later read of both invents value.
2. **Access control**: missing modifier on a sibling, existence check where
   ownership was meant, `if` instead of `require`, uninitialized proxy.
3. **Incomplete code path**: a fast path or early return skips a refund,
   leaves a partial fill stuck, or bypasses a check the sibling enforces.
4. **Off-by-one / boundary**: check every `<` vs `<=`, `>` vs `>=`, rounding
   direction, and zero/empty/max cases.
5. **Oracle / price**: missing staleness check, no Pyth confidence interval,
   TWAP too short for the pool depth, single source, stale failover path.
6. **ERC-4626 vault**: near-empty vault share-price manipulation, share
   transfer that moves shares but not the linked stake/lock record.
6b. **Fee and HWM accounting**: global high-water mark charged on current
   `totalSupply` after new deposits, skim timing, fee-on-transfer/rebate drift.
   See `references/pattern-catalog.md`.
7. **Reentrancy**: cross-function and read-only reentrancy through view
   functions called mid-state-change, plus ERC-777/hook callbacks.
8. **Flash loan**: the primitive is unchanged (borrow, distort price, drain,
   repay); look for composability assumptions that break under imbalance.
9. **Signature replay**: missing nonce, missing chain id, cross-delegation
   reuse.
10. **Proxy / upgrade**: storage collision, uninitialized implementation,
    `delegatecall` to user-controlled address.

## 4. Newer vectors to add to the pass

- **EIP-1153 transient storage**: `tload`/`tstore` values cached within a
  transaction can desync from persistent storage after an external call.
- **EIP-7702 / Pectra**: an EOA that delegated once can be re-delegated; audit
  signature reuse across delegations.
- **ERC-4337**: paymaster sponsorship without a strict sender allowlist drains
  on first call; bundler griefing.
- **LST/LRT depeg**: code that assumes a 1:1 peg while the oracle or market
  reflects a depeg breaks liquidation math.
- **Bridge legs**: proof replay across rollups, sequencer forced-inclusion
  edges. Simulate both endpoints, never one side.

## 5. Reporting discipline that affects payout

- A PoC must be a single command that proves impact, with an explicit assert
  on the drained balance, minted amount, or corrupted state. Multi-step manual
  setup invites a downgrade.
- Use the program's own severity matrix verbatim. Do not invent severities;
  most matrices gate on economic loss as a fraction of TVL.
- Before submitting, run `finding-validation-gate`-style gates: exploitable now,
  listed impact, in-scope asset, no privileged assumption, not already known,
  impact beyond "technically possible".

## Related skills

`bounty-target-verdicts` (already parked targets), `evm-bounty-source-audit`
(acquisition, trust-boundary audit, invariant campaigns),
`new-feature-bug-hunt` (code-age verification), `bugbounty-target-selection`
(rep and KYC gates), `solana-vulnerability-scanner` for the Solana leg.
