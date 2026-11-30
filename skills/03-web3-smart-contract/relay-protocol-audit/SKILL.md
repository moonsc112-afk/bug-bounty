---
name: relay-protocol-audit
description: "Use when auditing Relay Protocol bounties: map, seams."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [bug-bounty, relay, evm, solana, foundry, litesvm]
    related_skills: [bugbounty-target-selection, foundry-audit-harness, bug-bounty-harness-engineering]
---

# Relay Protocol audit map and seams

## When to Use

Load before auditing Relay Protocol (relay.link) for its paid bounty, or before re-opening a
surface already covered here. It records the target map, the audit-coverage gaps, the one
candidate finding and why it was invalidated, and every seam already ruled out with evidence, so
a session is not spent re-deriving dismissals.

## Precedence and reconciliation

A later pass on the same target supersedes an earlier map. When two maps exist, make the newer and wider
one authoritative, demote the older file with a one-line status header that names the lanes it covers, and
point the register at the authoritative one. Two peer maps contradict each other on which lanes are closed.

Before writing "all lanes closed", list the lane directories and the newest artifacts in the workspace.
The lane count grows between sessions (this map went from four lanes to seven plus Aurora), and a map that
stops at the old count understates coverage and invites re-verification of work already done.

## Program mechanics (verified 28 Nov 2026)

- Page: https://docs.relay.link/security/bounties. Submission: Pylon form
  `https://relay.portal.usepylon.com/forms/vulnerability-report`, one finding per report.
- No reputation gate. KYC plus background check before payment, W-8BEN/W-9 after approval.
  Paid in crypto. Self-hosted, no platform escrow.
- Matrix: S4/L3 $100k, S3/L3 $30k, S3/L2 $15k, S2/L3 $10k, S1/L3 $2k. Floor $500, cap $100k,
  round to $500 (ties up). Modifiers multiply: x1.5 unrecoverable, x1.25 hard fix/silent,
  x0.75 expensive/pausable+monitored, x0.5 bounded sub-pool.
- HARD GATE: a path that needs owner, operator, solver, or oracle is ineligible (admin-only max
  S1). DoS without fund loss out of scope. Relay Vaults excluded. S3+ needs a runnable PoC.
- Duplicates: first submission only. Known issues need a dated internal record before your
  report. "Fix already deployed" does not reduce the payout.

## Target map

- Repos: `relayprotocol/relay-settlement` (public mirror, release tags v0.0.x, current v0.0.8
  commit e7843b64, 17 Nov 2026; the real repo is private and published per release) and
  `relayprotocol/relay-periphery` (origin-chain router/proxy, actively changed).
- `relay-settlement/contracts/relay-chain`: Hub-chain Solidity (Hub, Inbox, Executor,
  Allocator, FundingPool, resolvers, payload builders, rate limiters), Foundry 0.8.28.
- `contracts/depository-evm` and `depository-svm`, `gateway-depository-svm`, `router-svm`,
  `xerc20`.
- Relay Chain: id 537713, RPC https://rpc.chain.relay.link, explorer
  https://explorer.chain.relay.link (Blockscout-style `api?module=contract&action=getsourcecode`).
- Prod addresses (v0.0.8 records, verified live): Hub `0xDDD361727C22A01EB137880678A20b0BEaE69318`,
  Allocator `0xa68dcB6ca9A7bC8cAC147688F1Cbfe68524b38C8` (old `0x613D3c588F6B8f89302b463F8F19f7241B2857E2`
  still an OPERATOR_ROLE holder), Executor `0x946773048565893b6b6051a485c52e32e43cc2fe`,
  Inbox `0x30e6cd00d0f6553884b151c1b1b74fd59369ff41`, Lighter builder
  `0x995fF44D9C7263913cB23A0f8c8aa44CA8767eE5`.
- Origin chains: RelayRouter 3.2 `0x0729e2a4716d9f7dd17858d5d504426d228697f7`, ApprovalProxy 3.1
  `0x5567954cd026cebfe486062cb75848e0f1c12e58` (same CREATE2 address on many chains).
- Audit coverage (docs/audits): Spearbit Feb 2025 (EVM depository), Certora Jun 2025 (depository
  incl. Solana), Zellic Nov 2025 (depository EVM/SVM/Sui/TON, Allocator, MultisigSigner, builders
  Bitcoin/EVM/Solana/Sui/Hyperliquid at commit 15ba05b),  Zellic Apr 2026 (oracle TS, private repo). A second Zellic report dated March 2026 covers
  RelayHub, RelayOracle, RelayAllocator, RelayOracleMultisig, and ERC20View. Not covered anywhere:
  RelayExecutor/RelayInbox/FundingPool/PoolDrawResolver/rate limiters, and the newer builders
  (Hedera, TON, XRP, Tron, Lighter, Atlas, Gateway).

## Lighter fee bug: INVALIDATED by live data (do not submit)

The builder never assigns `withdrawFee`, but production Lighter withdrawal payloads carry
`usdcFee = 0` (70 `PayloadBuilt` payloads decoded across four block ranges, all zero), so the
depository pays nothing. Lighter's sequencer rejects a fee that differs from its live quote, so an
attacker cannot force a nonzero fee. Latent only: if Lighter's L2 transfer fee becomes nonzero, the
missing `withdrawFee` return and the absent `amount != 0` check become live. Keep the PoC as a
library note, not a submission. Evidence: `E:/audit/relay/DUPLICATE-CHECK-2026-11-29.md`, package
`submissions/relay-lighter-poc-INVALIDATED.zip`.

## Verified-negative, do not re-audit without new code

- Core encoders (Bitcoin BIP143, TON cell hash, Hedera bodyBytes, XRP signing bytes, Tron EIP-712)
  match reference implementations byte-for-byte; every field is inside the signed digest.
  Differential harness: `E:/audit/relay/lane6/test/PayloadBuilders/Lane6Diff.t.sol`. The Zellic
  "caller-supplied UTXO value" class is blocked by committing input.value and pinning change to
  the allocator script.
- Hub/ERC20View authorization: `Hub.transferFrom` skips allowance only when caller is the
  registered ERC20View; the wrapper's allowance gate and `allowed - amount` underflow hold under
  a 256-run invariant campaign with two mutation controls. No role holder forwards caller input
  into `setOperatorFor`. Harness: `E:/audit/relay/lane5/test/audit/HubAuthHarness.t.sol`.
- `Utils.generateTokenId/generateAddress` use `abi.encodePacked(string, bytes)`, so a collision is
  possible in principle. It is NOT reachable today: the only live prefix pairs are bob/boba
  (delta 1, both EVM 20-byte currency) and robinhood/robinhood-lighter (delta 8 vs currency delta
  4). Recheck only if a new prefix pair with delta matching a currency-length difference ships.
- FundingPool/PoolDrawResolver accounting holds (credit clamped to leg outstanding, cap aggregates
  across attestations, leg replay blocked, pre-existing executor balances cannot satisfy the
  minimum). Surplus-account diversion is role-gated (planHash covers surplusAccount, the account's own
  authorizer signs each DrawAuthorization). The fee-per-address flag is fee evasion only, not fund loss.
  `E:/audit/relay/lane2/FINDINGS.md`.
- SVM gateway/router: the real Circle GatewayMinter binary rejects a mutated amount (6014
  `InvalidAttesterSignature`) and a reused `transfer_spec_hash` (6025 `TransferSpecHashAlreadyUsed`)
  after a valid plain claim. Cross-kind replay is Circle-enforced, not Relay, and both legs need
  allocator signatures, so it is not payable. `E:/audit/relay/lane7/REAL-CIRCLE.md` and
  `REAL-CIRCLE-VERIFIED.md`.
- Aurora deposit side (private `settlement-protocol` repo, but deployed verified source on
  explorer.aurora.dev): BitcoinDepositSweepBuilder `0x3040bcD5f5Bb55135ea883E0Ee397ebE324A57b7`,
  BitcoinDepositAddress `0x5D7109aF116eF9D95f107B25c401bCF3965b4027`. The March 2026 Critical
  (permissionless sweep with unverified UTXO value) is fixed in the deployed code: P2WPKH-only
  scriptPubKey and a BIP143 preimage that commits `input.value`. DepositAddress enforces 30/20 TGas
  floors; the Aurora RelayAllocator gas floor remains in the private repo (Allocator V2). Remaining
  findings are known/informational or griefing. All three verified Aurora RelayAllocator deployments
  still expose a permissionless `withdrawToNear` hardcoding `wrap.testnet`; this matches the known
  3.4 Medium DoS (fix commit 7073768 not visible in those sources, and they look like staging).
  Spenders `0x797e3E92...`, `0x8Fa0cd28...`, `0xD218A01A...` map on-chain to allocators
  `0x910F56Fb...`, `0x7EdA0492...`, `0x45348c21...`; all three have zero native balance and the
  first has 84 txs. Do not re-audit unless a new deployment appears.
- Periphery: the nested-proxy reentrancy primitive is VIG-084 / open PR #81, a dated known issue.
  Router residue for listed tokens and native is swept; unlisted swap output is documented
  integrator responsibility. `E:/audit/relay/lane3/FINDINGS.md`.
- Atlas decimals config is not deployed in prod (`payloadBuilderCounts("atlas") = 0`, no Atlas
  chain in the API). dataHash routed path cannot execute against the deployed 4-field depository.
  relay-forwarder shared PDA is documented intentional behavior. `OPEN-LEADS-RESOLVED.md`.
- Public findings already claimed, do not duplicate: oracle `force:true` attestation, BasicCallResolver
  sweep, RelayExecutor front-run, Solana multi-orderId memo, Lighter EXPIRED/MINT-back double-spend
  (gist `hadramaut`, 19 Nov 2026), ApprovalProxy nested reentrancy (boltbook round 3), SignedPricingOracle
  (`Lumskilat/relay-oracle4-poc`).

## Harness recipes and pitfalls

### EVM on Windows

- The repo stores `contracts/relay-chain/contracts/depository` as a git symlink to
  `../../depository-evm/src`. Git-bash checks it out as a 24-byte text file and `forge build`
  fails. Replace it with a junction: `cmd //c "mklink /J depository ..\\..\\depository-evm\\src"`.
- `npm install` in the workspace fails on `workspace:*`. Fetch the pinned deps directly:
  `npm pack @openzeppelin/contracts@5.3.0 solady@0.1.26`, extract into `node_modules/`, and clone
  `forge-std` v1.10.0 into `dependencies/forge-std-1.10.0` (remappings expect it).
- Build in the lane copy, not the shared source, to avoid `out/` lock conflicts across lanes.

### Solana / LiteSVM

- Toolchain lives only in WSL Ubuntu-24.04: anchor 1.2.2 at `/usr/local/bin/anchor`, solana 4.4.1,
  rustc 1.100. `anchor build` fails at the IDL step on the locked proc-macro2 1.0.94; use
  `cargo build-sbf`, which produces the `.so` before that step.
- Copy the harness to WSL home before compiling. `/mnt/e` took 22 minutes for one build; a home
  copy compiles in seconds after the first run.
- LiteSVM 0.18.2 loads the real `.so` via `svm.add_program_from_file(address, path)`. Load
  `spl_token.so` shipped inside the crate; build a test-only SBF mock for Circle when offline.
- Real Circle fixture: `solana program dump -u mainnet-beta GATEm5SoBJiSw1v2Pz1iPBgUYkXzCUJ27XSXhDfSyzVZ
  minter.so`; `solana account --output json <pda>`. State PDA `E7sUocNi9dYwGuqMnUzPMAvdQ3g31pUbHCLw1M92ztjY`,
  attester at byte 148, custody `CkzX3bv...` (owner = the state PDA, 24M USDC). Patch only the
  attester to the test key. Circle's attestation uses the program id as `destination_contract`
  (the mock used the state account), and the attested recipient is Relay's vault token account.

### Verification snippets

```bash
# live role check
cast call $HUB "hasRole(bytes32,address)(bool)" $(cast keccak "OPERATOR_ROLE") $ADDR --rpc-url https://rpc.chain.relay.link
# registered builder for (chainId, depository)
cast call $ALLOCATOR "payloadBuilders(string,bytes)(address)" lighter 0x000000000000000000000000000b2799 --rpc-url https://rpc.chain.relay.link
# verified source without an API key
curl -s "https://sourcify.dev/server/v2/contract/1/<address>?fields=all"
curl -s "https://explorer.chain.relay.link/api?module=contract&action=getsourcecode&address=<address>"
```

## Lessons

- Do not trust a subagent's summary for on-chain claims. Re-run the harness and read the program
  log for the exact error code before reporting.
- For any fee or payout bug, decode live production payloads first. NatSpec constants such as
  `DEFAULT_MAX_USDC_FEE` are ceilings, not the live fee. The Lighter fee was 0 in every one of 70
  sampled production payloads, which invalidated a finding that looked strong on source alone.
- The program's privileged-role clause kills a large share of intent-protocol findings (oracle,
  solver, operator). Establish the unprivileged path before spending time on a bug.
- The highest-ceiling surface was the unaudited perimeter (new builders, FundingPool, ERC20View,
  gateway/router), not the three-times-audited depository. The March 2026 Zellic report later
  narrowed that perimeter, so check every audit report, not just the ones linked in docs.
- Submission is self-hosted and KYC-gated; the operator handles account steps, the agent prepares
  PoC and draft.
