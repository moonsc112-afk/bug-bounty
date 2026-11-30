---
name: fluid-liquidity-audit
description: Use when auditing Fluid/Instadapp live code or new scope.
version: 1.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [bug-bounty, defi, fluid, liquidity, provenance]
    related_skills: [evm-bounty-source-audit, defi-bounty-predive, bounty-target-verdicts]
---

# Fluid Liquidity audit

## When to use

- Fluid / Instadapp Immunefi program, especially Liquidity, Lending, Vault T4, Fluid Lite, or the Sui Move packages.
- Any DeFi target where live `eth_getCode` matches a deployment artifact but repo HEAD may be newer or older.

## 0. Scope delta before calling Fluid exhausted

A target-level negative is not a scope-level negative. Re-read the program scope for assets added after the last pass. Fluid has three separate surfaces: EVM Lending/Liquidity/Vault T4, the Sui Move packages, and Fluid Lite. The EVM tracks can be verified-negative while the Sui packages and Fluid Lite still have zero coverage; check the P0 sheet, the verdict register, and the artifact tree before parking the whole target. Sui packages are Move/deployed-package work, not Foundry. Fluid Lite is EVM but its scope table has truncated addresses; see the pitfall below and get written confirmation before a PoC.

## 0.1 Sui package pass

- Scope: 7 packages, 100 modules, all version 1. IDs: library `0xdb1caa...1969`, liquidity `0x03dbce...daa3`, lending `0xc63078...b842`, lending-rewards `0x826989...2ba2`, oracle `0x2caaa3...5bcc`, vaults `0x937156...6743`, timelock `0xd72edf...b02a`.
- Resolve packages with Sui mainnet GraphQL `object(address)` and `asMovePackage { modules { ... } }`; `transaction(digest) { effects { timestamp effectsJson } }` gives the publish time and UpgradeCap owner.
- The source repo named in the audit PDF is private (GitHub 404). Work from the deployed disassembly and audit PDFs.
- Upgrade authority: six protocol caps are owned by one `Secp256K1` key `0xab17...ad1b`; the timelock cap is owned by a `MultisigSignature` address `0xe702...a4cc`. This is a critical centralization risk, but a privileged-address attack and therefore not payable.
- User calls: `vaults::user::{init_position,operate,liquidate,update_exchange_prices}`, `lending::user::{deposit,mint,withdraw,redeem,update_rate}`, `liquidity::user::operate` (needs `UserCap`). Admin/timelock functions are public but carry `Auth`/`TimelockCap` guards.
- Audits: OtterSec and Certora cover liquidity, vaults, lending/rewards, oracle, timelock, and formal verification. No critical/high open in the reports. The version 1 packages were published after the audited fixes. Check UpgradeCap owner and signer scheme before treating the upgrade path as governed; use `sui-deployed-package-audit` for the GraphQL procedure.
- Pass result: no unprivileged loss or freeze path. Artifacts `E:/audit/fluid-sui/P1-PACKAGES.md` through `P4-HUNT.md`, `manifest.sha256` 9/9.

## 1. Prove what is actually live

1. Resolve the proxy and its modules. Fluid Liquidity proxy is an InfiniteProxy: call `getSigsImplementation(bytes4)` for each selector.
2. Compare `eth_getCode(implementation)` with `deployments/mainnet/<Name>.json` `deployedBytecode`.
3. A diff confined to immutable address constants is not a logic diff. `eth_getCode` returns a hex string: byte length is `(len - 2) / 2`.
4. Do not conclude that repo HEAD equals live because the artifact matches. The artifact may embed an older source. Pull verified source from Etherscan or Blockscout, normalize CRLF, and diff against HEAD.
5. Check ABI selectors that exist only in HEAD. Example: mainnet AdminModule has `pauseUser(address,address[],address[])` but no `pauseUserSupply`; the HEAD selector is `0xfb161750`, and it is already live on Arbitrum, Base, Polygon, and Plasma. If mainnet lacks it, mainnet is a pending upgrade, not live.
6. Audit live source, not HEAD, for payable findings. HEAD-only findings are upgrade-contingent and out of scope until deployed.

## 2. Build an audit coverage matrix

- Extract every audit PDF with `pdftotext -layout`.
- Grep feature and file names: protocol names, `withdrawLimit`, `operateOnBehalfOf`, `authGate`, `PaybackOnBehalf`, Vault types, DEX names.
- A feature with zero mentions across all audits is post-audit surface. Prioritize it, but still prove reachability.
- Read the audit fix commits and findings list. A root cause already reported is not payable even if the code path differs.

## 3. Prove reachability on-chain before a PoC

- Parse `deployments/deployments.md` for every protocol/token pair that uses the Liquidity proxy.
- Call `LiquidityResolver.getUserSupply(protocol, token)`. The packed value bit 0 is `modeWithInterest`: 0 means interest-free, 1 means interest-bearing.
- Batch JSON-RPC calls in groups of 50. Use stable public RPCs per chain.
- For Fluid, the precision branch `supplyInterestFree > supplyWithInterest` is only reachable if an unprivileged actor can create an interest-free position. If the scan finds zero interest-free positions, close the lead as negative reachability.
- A math-only PoC is not payable. Do not submit without an end-to-end path that moves real funds.

## 4. PoC gates

1. Math harness first: minimal Foundry project with copied `liquidityCalcs.sol`, `liquiditySlotsLink.sol`, `bigMathMinified.sol`, `errorTypes.sol`, and forge-std. Compare live formula against the corrected formula with exact integers.
2. Then an end-to-end fork test only if reachability exists: real deployed addresses, pinned block, `vm.warp`, pre/post balances, attacker profit and victim loss.
3. Re-run the test and keep the log. A passing math test with no withdrawal path is not a finding.

## Pitfalls

- Hex length confusion: 39,236 hex chars is 19,617 bytes, not 39,236 bytes.
- Artifact bytecode often zeroes immutable addresses; do not call that a logic mismatch.
- Live modules can be older than HEAD in several ways: solmate vs solady, single pause bit vs pause mode, `reentrancy` vs `checkStatus`, ratio scaling and rounding.
- Scope tables can contain malformed addresses. Fluid Lite scope has 39-hex-digit addresses; corrected addresses are `0x273DA948ACa9261043fbdb2a857BC255ECC29012` and `0xA0D3707c569ff8C87FA923d3823eC5D81c98Be78`. Get written confirmation before submitting on corrected addresses.
- Set an upgrade monitor before spending more time on HEAD-only code.

## Fluid constants

See `references/fluid-constants.md` for addresses, selectors, public RPCs, and evidence paths.
Run `scripts/scan_liquidity_positions.py` to repeat the interest-free reachability scan.
