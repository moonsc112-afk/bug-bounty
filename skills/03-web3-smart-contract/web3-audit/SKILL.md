---
name: web3-audit
description: "Use when auditing DeFi contracts."
version: 1.1.0
sources: public_research, community
---

# WEB3 SMART CONTRACT AUDIT

> **Spoke of `evm-bounty-source-audit`.** Load that file for procedure, tooling, PATH rules and delivery. This file is the cold-start list of DeFi bug classes and grep patterns, and its TVL kill signals are advisory: `bounty-target-verdicts` and the live program page supersede them.

10 core bug classes plus 10 supplemental classes. Pre-dive kill signals. Foundry PoC template. Real paid examples.

For a testable invariant, grep and false-positive note per class, see `references/invariant-checklist.md`.

## When to Use

Load when starting a cold review of a Solidity or Rust DeFi contract, when choosing which bug class to test first, or when you need the grep patterns, the invariant checklist and a Foundry PoC template. This is the checklist spoke; load `evm-bounty-source-audit` for the engagement procedure, scope gate and delivery.

---

## PRE-DIVE KILL SIGNALS (check BEFORE any code review)

> ZKsync lesson: $322M TVL + OZ audit + 750K LOC + 5 sessions = 0 findings. Large well-audited bridges are extremely hard.

1. **TVL < $500K** → max payout capped too low for effort
2. **2+ top-tier audits** (Halborn, ToB, Cyfrin, OpenZeppelin) on simple protocol → bugs already found
3. **Protocol < 500 lines, single A→B→C flow** → minimal attack surface
4. **Formula**: `max_realistic_payout = min(10% × TVL, program_cap)` — if < $10K, skip

**Soft kill:** OZ/ToB/Cyfrin audit on current version + codebase > 500K LOC → expect 40+ hours for maybe 1 finding. Only proceed if bounty floor > $50K AND you have protocol-specific expertise.

**Target scoring (go if >= 6/10):**
- TVL > $10M: +2
- Immunefi program with Critical >= $50K: +2
- No top-tier audit on current version: +2
- < 30 days since deploy: +1
- Protocol you've hunted before: +1
- Source code + natspec comments: +1
- Upgradeable proxies: +1

---

## THE ONE RULE

> "Read ALL sibling functions. If `vote()` has a modifier, check `poke()`, `reset()`, `harvest()`. The missing modifier on the sibling IS the bug."

This single rule explains 19% of all Critical findings.

One level deeper: the sibling can carry the same modifier and still enforce less,
because it does not receive the **parameter** needed to enforce the invariant. Two
verifiers for the same proof, one with a length argument and one without, accept
different inputs. See
`references/state-handoff-and-asymmetric-checks.md` for that class and for
dead-writer state across upgrades.

---

## PRECISION GATE BEFORE A FINDING

Run this gate on every candidate before it becomes a finding. It removes review
noise; it does not replace the bug classes below.

- Read the `pragma` before any arithmetic claim. Solidity 0.8 and later reverts
  on overflow and underflow by default, so an overflow finding outside an
  `unchecked` block is a false positive.
- Do not re-report what `solc`, Slither or solhint already flag unless the change
  creates concrete correctness impact. Tool output is a baseline, not a finding.
- Do not report typos in comments, NatSpec or revert strings unless the string is
  matched elsewhere in the code. WHY: this noise buries the findings that pay.
- `.sol` is also a Gerber PCB extension. If the file is not Solidity source,
  report nothing.
- Check the test before trusting a green suite: a fuzz `vm.assume` that excludes
  the property's domain, an assertion that only checks "did not revert", a fork
  test with no pinned block, and a mock that always succeeds each prove nothing.
- For inline assembly, check that a `memory-safe` annotation satisfies the memory
  rules, that offsets and lengths derived from calldata are bounds-checked, and
  that hand-computed storage slots do not overlap a compiler-assigned slot.
- For Vyper, read `# pragma version` before any syntax claim: 0.3.x writes
  `@nonreentrant("key")` and calls externals directly, while 0.4.x requires the
  `extcall` and `staticcall` keywords. A compiler pinned in the 0.2.15 to 0.3.0
  range has a miscompiled reentrancy lock, so the pin itself is a finding.

---

## 11. SUPPLEMENTAL CLASSES (EIP-712, CREATE2, TOKEN EDGES, GOVERNANCE, BRIDGE)

> Added from the AgntX-Hunter/BP5 smart-contract and DeFi playbooks, rewritten as a paraphrased checklist. Run these after the 10 core classes. The original playbooks have no clear redistribution licence, so do not copy their prose into reports; use the checks and grep patterns below.

### 11.1 EIP-712 Implementation Errors

| Error | Consequence |
|---|---|
| `DOMAIN_SEPARATOR` omits `chainId` or `verifyingContract` | Cross-chain or cross-contract signature replay |
| Separator cached at deploy, never recomputed after a chainId change | Breaks after a hard fork or replay across forks |
| Struct hash omits `nonce` or `deadline` | Signature replay or never-expiring permit |
| `ecrecover` returns `address(0)` on invalid signature and the check is `== address(0)` | Invalid signature accepted |
| No check on `s` malleability (`s <= 0x7fff...`) | Signature malleability, second valid signature |

```bash
grep -rn "DOMAIN_SEPARATOR\|domainSeparator\|_domainSeparatorV4\|EIP712" contracts/ -A6
grep -rn "ecrecover\|ECDSA\.recover" contracts/ -B10 -A5
grep -rn "block.chainid\|chainId" contracts/ -B5 -A5
```

Check that the signed struct includes `nonce`, `deadline`, `chainId`, and the verifying contract, and that the recovered address is nonzero.

### 11.2 CREATE2 and Deterministic Addresses

`CREATE2` address = `keccak256(0xff ++ deployer ++ salt ++ keccak256(initCode))`.

| Attack | Method |
|---|---|
| Pre-fund | Predict the address, send ETH/tokens before deployment, then deploy code that can spend them |
| Pre-approve | Predict the address, get token approvals, then deploy a malicious contract at that address |
| Metamorphic | `CREATE2` -> `selfdestruct` -> `CREATE2` with the same salt and different init code (pre-EIP-6780 chains) |
| Address collision | Two different init codes or deployers produce the same address via a factory bug |

```bash
grep -rn "CREATE2\|create2\|salt" contracts/ -B5 -A10
grep -rn "selfdestruct\|SELFDESTRUCT" contracts/
```

Check factories, deterministic deployers, counterfactual wallets, and any contract that holds funds or approvals before deployment.

### 11.3 Forced ETH and selfdestruct

`selfdestruct(recipient)` force-sends ETH and cannot be rejected by `receive()` or `fallback()`. Any invariant that uses `address(this).balance` as an accounting source is suspect.

Post-EIP-6780 (Dencun): `selfdestruct` only sends ETH; code and storage are deleted only if called in the same transaction as creation.

```bash
grep -rn "selfdestruct\|address(this).balance\|SELFDESTRUCT" contracts/
```

Check `require(address(this).balance == expected)`, reward accounting, and any logic that assumes ETH can only arrive through a payable function.

### 11.4 Token Standard Edge Cases

| Token behavior | Bug | Fix |
|---|---|---|
| Fee-on-transfer | Protocol credits `amount`, receives less | Measure `balanceOf` before and after, credit the delta |
| Rebasing | Cached balances drift from real balances | Use shares or re-read the balance; never cache a rebasing balance |
| ERC-777 `tokensReceived` hook | Reentrancy before the transfer completes | CEI plus `nonReentrant`, or do not accept ERC-777 |
| ERC-20 approval front-running | Spender uses the old allowance before the new one lands | `approve(0)` first, or `increaseAllowance` / `decreaseAllowance` |
| Non-standard ERC-20 | `transfer`/`transferFrom` return nothing or false | Use `safeTransfer` / `safeTransferFrom` |

```bash
grep -rn "transferFrom\|safeTransferFrom\|balanceOf" contracts/ -B3 -A6
grep -rn "approve\|allowance" contracts/ -B3 -A6
grep -rn "tokensReceived\|ERC777\|_beforeTokenTransfer\|_afterTokenTransfer" contracts/ -B3 -A6
```

This is the highest-yield supplemental class for DeFi lending, vaults, and AMMs. Check every token the protocol accepts, not just the main asset.

### 11.5 Governance Attacks

- **Flash-loan governance:** borrow governance tokens, propose, vote, return. Only works if the protocol reads the current balance instead of a snapshot.
- **Timelock bypass:** timelock set to 0, `emergencyExecute`, guardian or multisig override, proposal cancellation front-run.
- **Execute-before-validation:** an `execute` that performs the calls before checking the operation state lets one batch grant itself the proposer role, set the delay to 0, and self-schedule. Test with an attacker contract whose `scheduleSelf()` rebuilds the same arrays; validation must precede the first external call.
- **Quorum manipulation:** borrow enough tokens to meet quorum, pass a proposal, return the tokens.

```bash
grep -rn "function propose\|function vote\|quorum\|timelock\|emergency" contracts/ -B3 -A10
grep -rn "snapshot\|getPastVotes\|balanceOf" contracts/ -B5 -A5
```

Check whether voting power is snapshotted before the proposal, whether execution is delayed, and who can cancel or override.

### 11.6 Bridge Message Verification

| Vector | Check |
|---|---|
| Replay | Nonce, chain ID, and message hash are in the signed payload and consumed once |
| Fake deposit proof | Proof is verified against a trusted root or a known source block header |
| Validator collusion | N-of-M threshold, key rotation, and whether M is too small |
| Merkle proof | Leaf encoding, tree domain separation, and proof length are correct |
| Upgrade authority | Who can swap the implementation or verifier |

```bash
grep -rn "verify\|merkle\|nonce\|chainId\|validator\|threshold" contracts/ -B5 -A10
```

Only run this class when the target actually has a bridge or cross-chain message path.

### 11.7 Selector Collision and Calldata Offset Smuggling

A 4-byte selector collision between a proxy admin function and an implementation function can make `admin()` execute `transfer()` logic. Enumerate selectors with `cast selectors <bytecode>` or `forge inspect <Contract> methods`.

A second variant reads the selector from a FIXED calldata offset while the `bytes` argument is decoded from a caller-controlled offset. `calldataload(4 + 32 * 3)` assumes the dynamic argument starts at the standard tail position; shifting the ABI offset (for example to `0x80`) lets a decoy selector sit at byte 100 while the decoded `actionData` starts at byte 164 with a privileged selector. The permission check passes on the decoy and `functionCall` executes the real one. Parse `bytes4(actionData)` after decoding or hash the full calldata; never authorize a selector read from a fixed offset. Build the raw calldata with `abi.encodePacked` in the PoC and assert that the decoy and the executed selector differ. Add `calldataload`, `functionCall`, `actionData`, and `getActionId` to the selector sweep below.

```bash
grep -rn "fallback\|delegatecall\|admin\|selector" contracts/ -B5 -A10
```

Check proxy admin functions, `fallback` dispatch, and any custom transparent proxy.

### 11.8 Weak Randomness and Commit-Reveal

| Source | Predictability |
|---|---|
| `block.timestamp` | Validator has a small manipulation window |
| `blockhash(block.number - 1)` | Known at execution time |
| `blockhash(block.number)` | Always zero |
| `block.prevrandao` | Known beacon-chain value |

Commit-reveal needs a timeout and a bond; otherwise the revealer can selectively abort unfavorable outcomes.

```bash
grep -rn "block.timestamp\|blockhash\|prevrandao\|random" contracts/ -B3 -A6
```

### 11.9 MEV, JIT, and Sandwich (DEX/AMM only)

- Sandwich: front-run the victim's swap, then back-run it.
- JIT liquidity: add liquidity before a large swap and remove it after.
- Liquidation MEV: race to liquidate an unhealthy position.
- Protections: `minAmountOut`, deadline, private mempool, commit-reveal.

```bash
grep -rn "swap\|minAmountOut\|deadline\|slippage" contracts/ -B3 -A6
```

Skip this class for protocols that are not DEXs or AMMs.

### 11.10 Precision Loss and Dust

Check rounding direction, division before multiplication, share inflation, first-depositor attacks, and whether a zero-output operation should revert. This overlaps with ERC4626 and off-by-one; use it as a second pass.

```bash
grep -rn "mulDiv\|round\|precision\|decimals\|\.length" contracts/ -B3 -A6
```

### 11.11 Debt-Increasing Side Paths Bounded by the Wrong Threshold

Every path that raises a borrower's debt outside `borrow` (forced replenishment, penalty, shortfall socialization, keeper-triggered top-up) must be bounded by the same credit limit the borrow path enforces. A common defect writes the final guard against the liquidation factor instead of the collateral factor: a position exactly at max LTV is healthy under `cf`, but the added penalty pushes it past `liqFactor`, so a third party can force a liquidation with no price move. Check the guard constant on every debt-increasing branch against `getCreditLimit`, and note the gap in basis points per market. Grep: `forceReplenish`, `replenish`, `penalty`, `liqFactor`, `liquidationFactor`, `collateralFactor`, `getCreditLimit`. Severity note: the loss lands on the borrower, so expect the Design-decision and User-input exclusions; report it as a forced-liquidation griefing path, not a protocol loss.

### Supplemental grep sweep

```bash
# One combined sweep for the supplemental classes
grep -rn "DOMAIN_SEPARATOR\|ecrecover\|create2\|selfdestruct\|address(this).balance\|tokensReceived\|approve(\|quorum\|timelock\|merkle\|prevrandao\|blockhash\|minAmountOut" contracts/
```

### Priority for 2026

1. Token standard edge cases: highest yield in lending, vaults, and AMMs.
2. EIP-712 and signature replay: high yield in permits, meta-transactions, and bridges.
3. Governance and bridge: only when the target has those components.
4. CREATE2 and forced ETH: proxy, factory, and deployment edge cases.
5. MEV: only for DEX/AMM targets.

---

## FOUNDRY POC TEMPLATE

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

import "forge-std/Test.sol";
import "../src/VulnerableContract.sol";

contract ExploitTest is Test {
    VulnerableContract target;
    address attacker = makeAddr("attacker");
    address victim = makeAddr("victim");

    function setUp() public {
        // Fork mainnet at specific block
        vm.createSelectFork("mainnet", BLOCK_NUMBER);

        // Deploy or load target
        target = VulnerableContract(TARGET_ADDRESS);

        // Fund accounts
        deal(address(token), attacker, INITIAL_BALANCE);
        deal(address(token), victim, VICTIM_BALANCE);
    }

    function test_exploit() public {
        console.log("Attacker balance before:", token.balanceOf(attacker));

        vm.startPrank(attacker);

        // Step 1: Setup conditions
        // Step 2: Execute exploit
        // Step 3: Verify impact

        vm.stopPrank();

        console.log("Attacker balance after:", token.balanceOf(attacker));
        assertGt(token.balanceOf(attacker), INITIAL_BALANCE, "Exploit failed");
    }
}
```

### Key Foundry Cheatcodes
```solidity
vm.prank(address)           // next call from address
vm.startPrank(address)      // all calls from address until stopPrank()
vm.deal(address, amount)    // set ETH balance
deal(token, address, amount) // set ERC20 balance
vm.warp(timestamp)          // set block.timestamp
vm.roll(blockNumber)        // set block.number
vm.createSelectFork("mainnet", blockNumber)  // fork mainnet
vm.expectRevert(bytes)      // next call should revert
vm.label(address, "name")   // label for trace output
vm.assume(condition)        // fuzz: discard inputs where false
```

### Running Tests
```bash
# Run specific test
forge test --match-test test_exploit -vvvv

# Run with fork
forge test --match-test test_exploit -vvvv --fork-url $MAINNET_RPC

# Gas report
forge test --gas-report

# Coverage
forge coverage --report summary
```

---


## Reference index

| Topic | File |
|---|---|
| Ten DeFi bug classes | [references/bug-classes.md](references/bug-classes.md) |

## Related Skills & Chains

- **`wallet-sdk-security-audit`** — When the target is the client-side wallet SDK, CLI or agent wallet that builds and signs the transaction rather than the contracts. Workflow primitive: contract bugs stay here; key storage, authorization and userOp signing, local IPC and third-party calldata trust route there.

- **`evm-defi-bounty-audit`** : When a candidate from this pattern list needs proof. That skill owns the three submission gates (attacker-controlled trigger, no admin-malice assumption, concrete loss of funds), the scope guard before every RPC, fork, build and report, fork block pinning, leg-by-leg PnL, two-direction oracle checks, fuzz negative controls and the verified-negative ledger. Use this file to pick the bug class, then load `evm-defi-bounty-audit` before `finding-validation-gate`.

- **`meme-coin-audit`** — When the target is a meme coin / SPL token rather than a DeFi protocol. Workflow primitive: pre-dive kill signals diverge — this skill's "TVL < $500K skip" doesn't apply to meme coins where the rug check (mint authority, freeze authority, LP lock) is the entire audit; route to `meme-coin-audit` instead.
- **`finding-validation-gate`** — When a contract finding is ready to be filed on Immunefi. Workflow primitive: Immunefi has its own report format, but the impact-validated, chain-end-to-end discipline of `finding-validation-gate` still applies; run the 7Q gate against the Foundry PoC before submitting.
- **`report-writing`** — When writing the Immunefi report body. Workflow primitive: `report-writing`'s Immunefi template (with Foundry PoC, root cause code snippet, quantified economic impact) is the body skeleton this skill's findings feed into.
- **`web-api-bounty-hunt`** — When auditing a protocol's off-chain attack surface (frontend, admin API, RPC gateways). Workflow primitive: on-chain audit is this skill's job; any web2 component routes to `web-api-bounty-hunt`. No dedicated OSINT skill is installed on this host.
- **`bounty-hunt-pipeline`** — When deciding whether to dive at all. Workflow primitive: P0 confirms engagement (web3 bug bounty / private audit / smart-contract review); this skill's pre-dive kill signals replace the standard scoring rubric for that engagement type.

---

## Operator Notes (Claude-BugHunter)

> Engagement-derived + 2026-specific additions to the vendored foundation.
> Wisdom from real authorized engagements + Phase 2 verification across
> this repo's 31+ skill-area live tests. The upstream content covers the WHAT;
> this layer covers the WHEN-IT-WORKS-vs-WHEN-IT-DOESN'T.

### Bug classes still paying in 2026

Flash-loan attacks remain top-paid on Immunefi (top 5 in 2024-2026 by bounty). The economic primitive — borrow $50M, manipulate price oracle, drain pool, repay — keeps reappearing because new protocols keep shipping with composability assumptions that don't hold under flash-loaned imbalance.

Reentrancy IS still paying because new protocols keep shipping with ERC-777 / hooks / callbacks. Don't assume the class is dead — the 2023-2025 paid corpus contains 40+ reentrancy bugs against post-Checks-Effects-Interactions codebases (cross-function reentrancy, read-only reentrancy via view functions called during state-mid-flight).

Oracle manipulation: still paid heavily but harder. Most projects use Chainlink price feeds now; the attack target is the SECONDARY oracle most projects also use (TWAP from a low-liquidity Uniswap V2 pair, the protocol's own internal oracle, a stale fallback path). Audit the failover chain, not just the primary feed.

### What's new since the vendored content was written

- **EIP-1153 (transient storage)** — introduced in 2024. New reentrancy classes: transient-storage reads cached across the same transaction can desync from persistent storage. Audit any `tload`/`tstore` usage for read-after-external-call.
- **EIP-7702 (Pectra hard fork 2025)** — added EOA-to-smart-account upgrades. New ATO-like primitives via re-delegation: an EOA signed-once can delegate to a contract that the attacker controls, then signature replay across delegations.
- **Account abstraction (ERC-4337 bundlers)** — paymaster sponsorship abuse and bundler griefing. Paymaster contracts that don't enforce strict sender allowlists drain on first call.
- **ZK-rollup bridge bugs** — proof-replay across rollups, off-chain prover compromise, sequencer censorship leading to forced-inclusion edge cases.
- **LST/LRT depeg dynamics** — liquid-staking and liquid-restaking tokens that assume 1:1 peg under loss conditions; oracle assumes peg, market reflects depeg, liquidation logic breaks.

### Tool stack for 2026

Foundry remains the test framework. `forge test --gas-report --debug` for invariant testing; `forge fuzz` for property-based testing; `forge inspect` for storage-layout audits. Slither + Echidna for static + fuzz. Mythril for symbolic execution on smaller contracts. tenderly.co for forking + simulation (best UX for replicating attacks against mainnet state).

For Solana: anchor framework, sealevel-attacks corpus (curated PoCs by anchor maintainers), soteria-sec / sec3 scanner. For Move (Aptos, Sui): move-prover, aptos-cli `aptos move test`.

For cross-chain: hyperlane and LayerZero each have audit-tooling repos; bridge bugs require simulating both endpoints, not just one.

### Where pre-dive kill signals matter

TVL under $500K isn't worth the audit time unless the bounty floor is high. Audit firm already covered it = low ROI unless you find what they missed — look at the audit-report scope-exclusion section for what they EXPLICITLY didn't audit (oracles, governance, off-chain components, frontend, the admin path).

Multisig signers > 5 + timelock > 48h = low rug-pull risk; if your finding requires team-malicious assumptions, it's low-impact and likely out of scope per Immunefi's "centralization risk" exclusion. Read the program brief — most Immunefi programs explicitly downgrade or reject findings that assume admin malice.

### Reporting discipline

Immunefi requires Foundry PoC. Submission without PoC is auto-rejected. Submission with a PoC that requires manual setup ("first deploy this, then call that") usually gets downgraded — the PoC should be a single `forge test` invocation that proves the impact, with explicit `assertEq` on the drained balance / minted token / corrupted state.

Severity claims must use Immunefi's severity matrix exactly; don't invent severities. The matrix gates on direct economic loss percentage of TVL — a critical against a $500K protocol pays differently than a critical against a $500M one. Read the program's specific severity assignment before claiming Critical.
