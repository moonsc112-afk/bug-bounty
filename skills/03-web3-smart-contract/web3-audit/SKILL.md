---
name: web3-audit
description: Smart contract security audit — 10 DeFi bug classes (accounting desync, access control, incomplete path, off-by-one, oracle, ERC4626, reentrancy, flash loan, signature replay, proxy), pre-dive kill signals (TVL < $500K etc), Foundry PoC template, grep patterns for each class, and real Immunefi paid examples. Use for any Solidity/Rust contract audit or when deciding whether a DeFi target is worth hunting.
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

## 1. ACCOUNTING STATE DESYNCHRONIZATION
> #1 Critical bug class — 28% of all Criticals on Immunefi.

### What It Is
Two state variables supposed to stay in sync. One code path updates A but forgets B. Later code reads both and makes decisions based on stale B.

```
Real Value = A - B
If A updated but B isn't → Real Value appears larger → phantom value
```

### Root Cause Patterns

**Variant 1: Phantom Yield** (Yeet protocol — 35 duplicate reports)
```solidity
function startUnstake(uint256 amount) external {
    totalSupply -= amount;  // decremented BEFORE transfer
    // aToken.balanceOf(this) still reflects old value
    // yieldAmount = aToken.balanceOf - totalSupply = phantom yield
}
```

**Variant 2: Fast Path Skips State Update** (Alchemix V3)
```solidity
function claimRedemption(uint256 tokenId) external {
    if (transmuter.balance >= amount) {
        transmuter.transfer(user, amount);
        _burn(tokenId);
        return;  // EARLY RETURN — cumulativeEarmarked, _redemptionWeight, totalDebt never updated
    }
    // Slow path: updates all state vars correctly
    alchemist.redeem(...);
}
```

**Variant 3: Update Happens in Wrong Order** (Alchemix)
```solidity
function deposit(uint256 amount) external {
    _shares = (amount * totalShares) / totalAssets;  // calculated BEFORE deposit
    totalAssets += amount;   // assets added AFTER shares calculated → wrong rate
}
```

**Variant 4: Cash moved to a reserve outside the health perimeter**
```solidity
function lockBond(...) {
    hub.cashTransfer(owner, reserve, amount);  // reserve is a separate cross account
}
function health(user) {
    for (market in user.enteredMarkets) { ... }  // reserve has no entered market
}
function liquidate(vio) {
    require(0 <= healthRatio);  // negative equity reverts, bad debt remains
}
```
The reserve is invisible to the margin check and unreachable by liquidation, so a bonded account can default while the bond stays claimable. Check every off-account bond, escrow or insurance fund is included in the same health and liquidation loop, and check whether release pays an arbitrary `receiver` rather than the owner. Grep for `cashTransfer`, `enteredMarkets`, `healthRatio`, `reserve`, `escrow` and `bond`.

### Grep Patterns
```bash
# Find all accounting variables
grep -rn "totalSupply\|totalShares\|totalAssets\|totalDebt\|cumulativeReward\|rewardPerShare" contracts/

# Find all early returns in claim/redeem functions
grep -rn "\breturn\b" contracts/ -B3 | grep -B3 "if\b"

# For each early return: which state updates in normal path are skipped?
```

---

## 2. ACCESS CONTROL
> #2 Critical — 19% of Criticals. $953M lost in 2024 alone.

### Variant 1: Missing Modifier on Sibling Function
```solidity
function vote(uint256 tokenId) external onlyNewEpoch(tokenId) {  // guarded
function reset(uint256 tokenId) external onlyNewEpoch(tokenId) { // guarded
function poke(uint256 tokenId) external {                         // NO GUARD → infinite FLUX inflation
}
```

### Variant 2: Wrong Check (Existence vs Ownership)
```solidity
function split(uint256 tokenId, uint256 amount) external {
    _requireOwned(tokenId);  // checks if token EXISTS, not if caller OWNS it
    _burn(tokenId);
    _mint(msg.sender, amount);  // attacker steals tokens they don't own
}
```

### Variant 3: Silent Modifier (if vs require)
```solidity
// VULNERABLE — non-admin silently gets through:
modifier onlyAdmin() {
    if (msg.sender == admin) {
        _;  // body only executes for admin, but non-admin doesn't revert
    }
}
// CORRECT: require(msg.sender == admin, "Not admin"); _;
```

### Variant 4: Uninitialized Proxy
```solidity
function initialize(address _owner) public {  // MISSING: initializer modifier
    owner = _owner;  // anyone can call → become owner
}
// Fix: constructor() { _disableInitializers(); }
```

### Grep Patterns
```bash
# Find sibling function families — do ALL have the same modifier set?
grep -rn "function vote\|function poke\|function reset\|function update\|function claim\|function harvest" contracts/ -A2

# Ownership check: existence vs ownership?
grep -rn "_requireOwned\|ownerOf\|_isApprovedOrOwner\|_checkAuthorized" contracts/ -B5

# Silent modifiers
grep -rn "modifier\b" contracts/ -A8 | grep -B3 "if (" | grep -v "require\|revert"

# Uninitialized initializer
grep -rn "function initialize\b" contracts/ -A3
grep -rn "_disableInitializers()" contracts/
```

### Real Paid Examples

| Protocol | Payout | Bug |
|---|---|---|
| Wormhole | $10M | Uninitialized UUPS proxy → anyone calls initialize() |
| ZeroLend | n/a | split() uses existence check, not ownership check |
| Alchemix | n/a | poke() missing onlyNewEpoch → infinite FLUX inflation |
| Parity | $150M frozen | No access control on initWallet() in library |

---

## 3. INCOMPLETE CODE PATH
> #3 Critical — 17% of Criticals.

### The Function Family Comparison Test
```
1. List all state changes in function A (deposit/place/create)
2. List all state changes in function B (withdraw/update/cancel)
3. For each state change in A: does B have the corresponding reverse?
4. For each token transfer in A: does B have the corresponding refund?
If A does X but B doesn't do the reverse of X → BUG.
```

### Variant 1: Update Function Missing Refund (ThunderNFT)
```solidity
function place_order(OrderInput calldata order) external {
    token.safeTransferFrom(msg.sender, address(this), order.price);  // takes tokens
    orders[orderId] = order;
}
function update_order(OrderInput calldata updatedOrder) external {
    // BUG: NO REFUND for sell orders when price decreases → tokens permanently stuck
    orders[orderId] = updatedOrder;
}
```

### Variant 2: Partial Fill Token Stuck (Plume)
```solidity
function swapForETH(uint256 amountIn) external {
    token.safeTransferFrom(msg.sender, address(this), amountIn);
    uint256 filled = dex.swap(amountIn);  // partial fill possible
    _refundExcessEth(amountIn - filled);  // BUG: refunds ETH only, not ERC20
}
```

### Variant 3: mint() Bypasses Check That deposit() Has (MetaPool)
```solidity
function deposit(uint256 assets, address receiver) public override {
    shares = _deposit(assets, receiver);  // includes receipt validation
}
function mint(uint256 shares, address receiver) public override {
    assets = convertToAssets(shares);
    _mint(receiver, shares);  // MISSING: _deposit() validation → mints without receiving assets
}
```

### Grep Patterns
```bash
grep -rn "function place_\|function create_\|function add_\|function open_" contracts/ -A5
grep -rn "function update_\|function modify_\|function cancel_" contracts/ -A5
grep -rn "safeApprove\b" contracts/    # safeApprove without zero-reset before
grep -rn "delete\b" contracts/ -B5 -A5  # delete before operation completes
grep -rn "function deposit\|function mint\|function withdraw\|function redeem" contracts/ -A10
```

---

## 4. OFF-BY-ONE & BOUNDARY CONDITIONS
> #4 High — 22% of Highs. Single character change. Massive impact.

### Root Cause
```solidity
// VeChain Stargate — post-exit reward drain:
function _claimableDelegationPeriods(address delegator) internal view returns (uint256) {
    if (endPeriod > nextClaimablePeriod) {  // BUG: should be >=
        return 0;  // exited users get nothing
    }
    return nextClaimablePeriod - lastClaimedPeriod;  // rewards for period AFTER exit
}
```

### Mental Test for Every Comparison
> For every `if (A > B)`: "What happens when A == B?" Is that correct?

### 6 Boundary Locations to Check
1. Period/Epoch boundaries: `>` vs `>=` at period end
2. Time-based locks: does `block.timestamp == deadline` lock or unlock?
3. Loop break conditions: `break` with `>` vs `>=`
4. Array index boundaries: `i <= array.length` (should be `i < array.length`)
5. Amount/balance boundaries: `>= amount` allows exact full withdrawal?
6. Rounding/precision: can any input produce 0 output that should be non-zero?

### Grep Patterns
```bash
# Boundaries in comparisons
grep -rn "Period\|Epoch\|Round\|Deadline\|period\|epoch\|deadline" contracts/ -A3 | grep "[<>][^=]"

# Loop breaks
grep -rn "\bbreak\b" contracts/ -B10

# Off-by-one in array access
grep -rn "\.length\s*-\s*1\|i\s*<=\s*.*\.length\b" contracts/
```

---

## 5. ORACLE / PRICE MANIPULATION
> 12% of all reports. Largest individual payouts. $117M Mango, $70M Curve.

### Bug A: Missing Staleness Check (most common)
```solidity
// VULNERABLE:
(, int256 price,,,) = priceFeed.latestRoundData();
return uint256(price);  // If Chainlink node goes down, stale price returned indefinitely

// CORRECT:
(, int256 price,, uint256 updatedAt,) = priceFeed.latestRoundData();
require(block.timestamp - updatedAt <= MAX_PRICE_AGE, "Stale price");
require(price > 0, "Invalid price");
```

**Check where the check lives before calling it missing.** A feed with no `updatedAt` guard is only a finding if no controller enforces staleness on the path that consumes the price. Read the lending controller (`borrowAllowed`, `isPriceStale`, `stalenessThreshold`): a per-market threshold on borrow protects new debt while withdraw, liquidate and forced-replenishment paths read the same price unchecked. Report the unprotected entry points and quote the thresholds, not "the oracle has no staleness check". Why: an oracle-only reading manufactures a finding the program already mitigated and hides the narrower one it did not.

### Bug B: Missing Confidence Interval (Pyth)
```solidity
// VULNERABLE:
PythStructs.Price memory p = pyth.getPriceUnsafe(priceFeed);
return p.price;  // ignores p.conf (confidence interval)

// CORRECT:
require(p.conf * 10 <= uint64(p.price), "Price too uncertain");
// conf > 10% of price = untrustworthy
```

### Bug C: TWAP Too Short (flash loan manipulatable)
```solidity
// VULNERABLE: 60-second TWAP
uint32[] memory secondsAgos = new uint32[](2);
secondsAgos[0] = 60; secondsAgos[1] = 0;
// Flash loan can shift price for entire 60s window

// CORRECT: 1800s minimum TWAP (30 min)
```

### Bug D: Single-Source Oracle
```solidity
// VULNERABLE: only Uniswap spot price
uint price = getUniswapSpotPrice(token);  // flash loan manipulatable

// CORRECT: Chainlink primary, Uniswap TWAP as fallback, require close agreement
```

### Bug E: Compromised Reporter Keys

A median of N reporters is only as strong as the number of keys an attacker can control. With three reporters, two keys are enough to move the median in both directions: when both controlled prices are below the fixed one, the median is the higher of the two; when both are above, it is the lower. Check that key material is not in public artifacts, and test the exact number of compromised keys needed rather than trusting the word "median".

When the leak is a hex dump, decode hex -> ASCII base64 -> 32-byte key, derive the address with `vm.addr`, and assert it matches the reporter set before using `vm.prank`. Two keys move a three-reporter median in both directions.

### Grep Patterns
```bash
# Missing staleness check
grep -rn "latestRoundData" contracts/ -A5 | grep -v "updatedAt\|timestamp"
# Reporter key or price posting path
grep -rn "postPrice\|getMedianPrice\|TRUSTED_SOURCE\|reporters" contracts/

# Pyth price usage — confidence interval checked?
grep -rn "getPriceUnsafe\|getPrice\b" contracts/ -A8 | grep -v "conf\|confidence"

# TWAP windows — short TWAP flag
grep -rn "secondsAgo\|TWAP\|cardinality" contracts/ -A5
```

---

## 6. ERC4626 VAULT ATTACKS

### Exchange Rate Manipulation (near-empty vault)
```solidity
// VULNERABLE — first depositor attack:
// 1. Attacker deposits 1 wei → gets 1 share
// 2. Attacker donates large amount directly (transfer, not deposit)
// 3. Exchange rate: 1 share = (1 + donation) assets
// 4. Victim deposits → rounds down to 0 shares → free donation to attacker

// MITIGATION: virtual shares/assets. OZ 5.x always adds +1 to both
// totalSupply and totalAssets in the conversion; _decimalsOffset() adds more.
function _decimalsOffset() internal view virtual override returns (uint8) {
    return 9;  // extra virtual shares/assets; the built-in +1 already caps inflation profit
}
```

**Test both orderings before calling it a payable finding.** The dangerous sequence is donation first, victim second: attacker transfers `D` directly to the vault, victim deposits `A` and receives zero shares, then attacker deposits `D + A + 1` for one share and exits at the maximum duration. With OZ 5.x, `convertToAssets(1)` is `(totalAssets + 1) / (totalSupply + 1)`, so the attacker receives roughly half the vault, not all of it, and ends up losing more than the donation. Run both the share-first and victim-first variants and assert the attacker's net PnL. Zero victim shares alone is griefing; it is not a High or a paid loss-of-funds case unless the attacker actually recovers more than it spent.

### ERC4626 Transfer (moves shares but not stake/lock records)
```solidity
// VULNERABLE: shares transferred, but lock records stay with original owner
// → shares stuck, can't redeem → permanent freeze (Belong pattern)
function transfer(address to, uint256 amount) external override {
    _transfer(msg.sender, to, amount);  // moves shares
    // MISSING: transfer lock record from msg.sender to `to`
}
```

### Grep Patterns
```bash
grep -rn "function transfer\|function transferFrom" contracts/ -A15
grep -rn "function deposit\|function mint\|function withdraw\|function redeem" contracts/ -A10
```

### Dead-share / supply-floor over-correction

Protocols that defend against first-depositor inflation by minting sub-threshold profit to a dead address must round the dead-share mint **down**, not up. `mulDivUp` for 1 wei of profit mints a full share at the current PPS, diluting existing holders by as much as the reciprocal of the effective supply: at supply 1, the dead share takes 50%. Check the spec's claim that no shares are carved from depositors against the actual mint, and check the audit that introduced the floor: a regression in the remediation is still prior art for dedup. Grep for `DEAD_ADDRESS`, `MINIMUM_SUPPLY`, `mulDivUp`, and `dead shares`.

### Implementation versus clone

For immutable-proxy frameworks such as Yearn TokenizedStrategy, the in-scope asset may be the shared implementation, not a live strategy. Query `apiVersion()`, `FACTORY()`, and `asset()`; a logic contract often returns `asset() == address(1)` and has no `management()` or `name()`. The PoC should deploy a strategy that delegatecalls to the real implementation, and the report should name the affected clones as instances while selecting the implementation in the submission form.

Yearn VaultV3 is the mirror case. The listed `Vault V3.1.0` address can be the factory's `vault_original()` implementation: `asset()` returns the implementation itself and `totalAssets`/`totalSupply` are zero, while `paused()` and `shutdown()` revert because the getters are `isPaused()` and `isShutdown()`. Confirm with `factory.vault_original()`, then enumerate live clones from the factory's `NewVault` logs; do not read the implementation's zero balances as a dead protocol. A new vault version does not imply new strategy code: read each queued strategy's `apiVersion()` and `FACTORY()` before attributing a finding to the new implementation, because a 3.1.0 vault can still hold 3.0.2 or 3.0.4 strategies.

---

## 7. REENTRANCY
> 2016–present. CEI pattern prevents it. Still found in DeFi.

### Variants
- **Single-function**: attacker re-enters same function before state updated
- **Cross-function**: re-enters a sibling function with stale state
- **Cross-contract**: re-enters via a callback to another protocol
- **Read-only**: re-enters a view function that returns stale data used by attacker

### Root Cause Pattern
```solidity
// VULNERABLE (effects after interaction):
function withdraw(uint256 amount) external {
    require(balances[msg.sender] >= amount);
    (bool success,) = msg.sender.call{value: amount}("");  // INTERACTION first
    require(success);
    balances[msg.sender] -= amount;  // EFFECT after → reentrancy window
}

// CORRECT (CEI — Checks, Effects, Interactions):
function withdraw(uint256 amount) external {
    require(balances[msg.sender] >= amount);  // CHECK
    balances[msg.sender] -= amount;            // EFFECT
    (bool success,) = msg.sender.call{value: amount}("");  // INTERACTION last
    require(success);
}
```

### Grep Patterns
```bash
# External calls before state updates
grep -rn "\.call{value\|safeTransfer\|transfer(" contracts/ -B10 | grep -v "require\|revert"

# Missing nonReentrant modifier on critical functions
grep -rn "function withdraw\|function redeem\|function claim" contracts/ -A2 | grep -v "nonReentrant"

# Storage slot for reentrancy guard
grep -rn "nonReentrant\|ReentrancyGuard\|_notEntered" contracts/
```

---

## 8. FLASH LOAN ATTACKS

### Oracle Manipulation via Flash Loan
```solidity
// Attack flow:
// 1. Borrow $100M from Aave flash loan
// 2. Dump token in Uniswap pool → crash spot price
// 3. Protocol reads Uniswap spot → undercollateralized loans accepted
// 4. Borrow max against cheap collateral
// 5. Repay flash loan, keep profits
```

### Price Oracle Sanity Checks (what to look for)
```bash
grep -rn "getReserves\|getAmountsOut\|slot0\b" contracts/ -A5
# spot price from reserves = manipulatable with flash loan
# slot0 = Uniswap V3 spot price = manipulatable
```

---

## 9. SIGNATURE REPLAY

### Missing Nonce
```solidity
// VULNERABLE:
function permit(address owner, address spender, uint256 value,
                uint256 deadline, uint8 v, bytes32 r, bytes32 s) external {
    bytes32 hash = keccak256(abi.encodePacked(owner, spender, value, deadline));
    // MISSING: nonce not included → same signature usable multiple times
    require(ecrecover(hash, v, r, s) == owner);
}
```

### Missing Chain ID
```solidity
// VULNERABLE: signature valid on mainnet AND testnet AND all forks
bytes32 hash = keccak256(abi.encodePacked(params));
// MISSING: block.chainid not in hash → works on any chain
```

### Grep Patterns
```bash
grep -rn "ecrecover\|ECDSA\.recover" contracts/ -B20
# Check: does the signed hash include nonce + chainId + contract address?

grep -rn "nonce\|_nonces\|nonces\[" contracts/
```

---

## 10. PROXY / UPGRADE ISSUES

### Storage Collision

For upgrade targets, also run the handoff sweep: any storage slot or account
field that a legacy path still writes but the new implementation no longer reads
is a lead (unbounded growth, accounting drift). Recipe and grep patterns:
`references/state-handoff-and-asymmetric-checks.md`.

```solidity
// Implementation and proxy share storage layout
// Proxy slot 0: _owner
// Implementation slot 0: _initialized
// → writing to _initialized overwrites _owner
```

### Uninitialized Implementation
```solidity
// If implementation can be initialized directly → anyone becomes owner of implementation
// Attack: call initialize() on implementation contract → call upgradeTo() → replace logic
```

**UUPS upgrade PoC:** the attacker implementation must implement `proxiableUUID()` returning the ERC1967 implementation slot. Inherit `UUPSUpgradeable` and override `_authorizeUpgrade` with an empty body; otherwise `upgradeToAndCall` reverts `ERC1967InvalidImplementation`. The call still has to come from the proxy owner, so route it through the timelock or admin path you control.

### delegatecall to User-Controlled Address
```solidity
function execute(address target, bytes calldata data) external onlyOwner {
    target.delegatecall(data);  // target is validated, but what if owner is compromised?
}
```

### Initializer delegatecall and setup modules

A factory or registry that checks only `initializer[:4] == Safe.setup.selector` still lets the caller choose `setup`'s `to` and `data`. `Safe.setup` delegatecalls `to` with `data` in the new wallet's context, so a malicious module can call `token.approve(attacker, max)` before the registry's post-setup owner and fallback checks run. The registry then funds the wallet and the attacker pulls the balance with `transferFrom`.

PoC shape: deploy the malicious module BEFORE the attacker contract. A contract under construction has no code, and `ModuleManager.setupModules` requires `isContract(to)`, so `to = address(this)` inside the constructor reverts `GS002`. Create one wallet per beneficiary with `to=module` and `data=approveTokens(token, attacker)`, then pull each payout. When the success check asserts `vm.getNonce(player) == 1`, run the whole loop from the attacker constructor so the single `new` is the only player transaction.

Grep: `initializer`, `setup`, `delegatecall`, `approve`, `isContract`, `fallback_handler`.

### Grep Patterns
```bash
# UUPS initialization protection
grep -rn "function initialize\b\|_disableInitializers\|initializer" contracts/

# Delegate call
grep -rn "delegatecall\b" contracts/ -B3 -A5

# Storage layout — proxy uses EIP-1967 slots?
grep -rn "0x360894\|EIP1967\|_IMPLEMENTATION_SLOT" contracts/
```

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
