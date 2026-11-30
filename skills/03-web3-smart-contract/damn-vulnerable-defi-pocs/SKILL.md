---
name: damn-vulnerable-defi-pocs
description: Use when solving DVDF v4 challenges with Foundry PoCs.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [security, foundry, dvdf, ctf]
    related_skills: [web3-audit, foundry-audit-harness]
---

# Damn Vulnerable DeFi v4 PoCs

## When to Use
- Solving a Damn Vulnerable DeFi v4 challenge.
- Writing or debugging a verified Foundry PoC for a DeFi bug class.
- Updating the bug-class map or invariant checklist after a PoC.

## Setup
- Repo: `E:/audit/damn-vulnerable-defi`. Run `forge` from the repo root in git-bash.
- Fork tests: `export MAINNET_FORKING_URL=https://mainnet.gateway.tenderly.co`. Tenderly is archive-capable. Puppet V3 uses block 15450164; Curvy Puppet uses block 20190356.
- Submodule drift breaks imports. Before building, compare `git submodule status` with `git ls-tree HEAD lib/` and check out the pinned SHAs. A newer `origin/main` can delete paths like `lib/safe-smart-account/contracts/Safe.sol`.
- `forge test --mp` accepts one glob only. Run one command per test file.

## Workflow
1. Read `src/<name>/*.sol` and `test/<name>/*.t.sol`. Start at `_isSolved()` and `checkSolvedByPlayer`.
2. Map the challenge to a bug class. `references/challenge-recipes.md` has the 18 verified recipes.
3. Change only the test file. Keep `setUp` and `_isSolved` untouched; add a minimal attacker contract.
4. If `_isSolved` asserts `vm.getNonce(player) == 1`, put the whole exploit in the attacker constructor. `new` plus `attack()` is two transactions.
5. Run `forge test --mp test/<name>/<Name>.t.sol -vv`; then `-vvvv` and grep for the amounts, recipients, and gas.
6. Re-run the full suite. `git status --short` should list only test files.

## Audit transfer
- Applying the 16-pattern checklist to a real target: write a coverage matrix with one row per pattern and mark it closed, N/A, or hypothesis. Separate latent risks that need an asset or config that does not exist yet from reachable findings, and do not submit a hypothesis without a PoC that shows asset movement.
- When repo HEAD has a newer fix than the deployment, read the deployed commit with `git show <deployed-commit>:path` and audit that version. A HEAD-only fix does not prove the live bytecode is patched.

## Pitfalls
- Inherited function selectors: `SelfAuthorizedVault.execute.selector` does not compile; use `AuthorizedExecutor.execute.selector`.
- `Safe.setup` reverts `GS002` when `to` has no code. A contract under construction has no code; pre-deploy the setup module and pass its address.
- ERC721 `safeMint` and `safeTransferFrom` to a contract need `onERC721Received`; implement it on the attacker.
- Uniswap V2 flash swap only calls `uniswapV2Call` when `data.length > 0`. Repay `amount * 1000 / 997 + 1`.
- `tx.origin` checks need `vm.startPrank(player, player)`, not only `vm.prank`.
- `TransparentProxy.upgrader` lives at slot 0, the same slot as `AuthorizerUpgradeable.needsInit`; a non-zero upgrader re-opens `init`.
- A bridge operator can finalize arbitrary leaves. The event id hashes the caller (L2 handler), while the gateway leaf hashes `l2Sender`; pass `l2Sender = l2Handler` to match the id and satisfy `L1Forwarder`.
- Withdrawal's local event messages point at a mock target, so finalizing the four leaves can be a no-op. Do not claim the 10 DVT event withdrawals transferred; add a crafted 10 DVT leaf against the real bridge (or burn 10 DVT from the rescue) so the bridge ends strictly below its initial balance.
- Marketplace `_buyOne` pays `ownerOf` after transfer, so the buyer receives the price. Cache the seller before the transfer.
- Rounding: `fill` can charge 0 for small `want`; `cancel` can refund with a different rate unit. Two cycles drain the fee balance.
- Curve `get_virtual_price` read-only reentrancy: `remove_liquidity` sends ETH before updating state. `nonReentrant` on the consumer does not help.
- Reproduce numbers from the trace; do not copy writeup amounts.

## Deliverables
- `C:/Users/TUF-GAMING/AppData/Local/hermes/reports/evm-loss-of-funds-bugclass-map.md`: A-sections with root cause, PoC, command, `[PASS]` gas, trace amounts, impact, invariant.
- `C:/Users/TUF-GAMING/AppData/Local/hermes/reports/evm-invariant-checklist.md`: one pattern per bug class with invariant, checks, grep, false positive.
- `C:/Users/TUF-GAMING/AppData/Local/hermes/reports/dvdf-v4-portfolio-2026-11-29.md`: 18/18 index, gas table, cluster map, reproduction and limits.
- When building the portfolio, take gas from the final full-suite run, confirm 18 result rows, and check every quoted test path exists. Write in Indonesian, no em-dash, and check 0 CJK and 0 em-dash before sending.
- Public portfolio: copy the reports into a standalone folder, add a README with summary, 18-row gas table, selected work, skills, reproduce, and an honesty section. Use relative paths and do not publish absolute Windows paths or claim paid findings.
