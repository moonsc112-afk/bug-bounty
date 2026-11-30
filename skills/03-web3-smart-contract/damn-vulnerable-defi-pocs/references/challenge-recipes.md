# DVDF v4 challenge recipes

All rows were reproduced in `E:/audit/damn-vulnerable-defi` and passed `_isSolved()`. Gas is the `test_<challenge>()` gas from `forge test -vv`.

| # | Challenge | Bug class | Core PoC | Verified result |
|---|-----------|-----------|----------|-----------------|
| 1 | Unstoppable | ERC4626 accounting | Donate 1 DVT to vault; `totalAssets != convertToShares(totalSupply)` | 129827 gas |
| 2 | Truster | Arbitrary external call in flash loan | `flashLoan` 0, approve attacker, `transferFrom` pool | 108483 gas |
| 3 | Side Entrance | Flash loan balance check | Deposit during callback, then withdraw | 347978 gas |
| 4 | Naive Receiver | Trusted forwarder appends `from` | 10 loans, then multicall withdraw | 834051 gas |
| 5 | The Rewarder | Duplicate claim, bitmap set once | 867 duplicate claims in one tx | 40314507 gas |
| 6 | Puppet | Uniswap v1 spot price | Dump 1000 DVT, borrow 100k | 259105 gas |
| 7 | Puppet V2 | Uniswap v2 spot price | Swap 10k DVT, borrow 1M | 479337 gas |
| 8 | Puppet V3 | 10 minute TWAP in thin pool | Dump 110 DVT, skip 114s, borrow 1M; fork block 15450164 | 992618 gas |
| 9 | Selfie | Flash loan governance | 1.5M DVT, delegate, queue, skip 2 days | 378157 gas |
| 10 | Climber | Execute before validation | Grant role, delay 0, self-schedule, UUPS upgrade | 1460970 gas |
| 11 | Compromised | Leaked reporter keys | 2 of 3 median, buy 1 wei, sell 999 ETH + 1 | 952629 gas |
| 12 | ABI Smuggling | Fixed selector offset | Offset 0x80, allowed selector at 100, `sweepFunds` at 164 | 92820 gas |
| 13 | Backdoor | `Safe.setup` `to`/`data` delegatecall | Malicious setup approves attacker, 4 wallets | 1892412 gas |
| 14 | Wallet Mining | Proxy slot 0 collision | Re-init, nonce 13, Safe deploy, user signature | 572295 gas |
| 15 | Withdrawal | Operator skips Merkle proof | Fake 900k rescue, finalize event leaves, crafted 10 DVT leaf, `l2Handler` | 850889 gas; bridge 999,990 DVT |
| 16 | Free Rider | Marketplace pays the buyer | Flash 15 WETH, buy 6 NFTs, 45 ETH bounty | 1732028 gas |
| 17 | Shards | Rounding payment and refund | Fill 133 = 0, fill 9,999,999,867, cancel | 430411 gas |
| 18 | Curvy Puppet | Curve read-only reentrancy | Aave 80k WETH + 220k stETH, liquidate 3; fork block 20190356 | 2690496 gas |

## Fork notes
- `PuppetV3` and `CurvyPuppet` need archive state. Set `MAINNET_FORKING_URL=https://mainnet.gateway.tenderly.co` for both.
- `CurvyPuppet` pulls wstETH from Aave v3 at `0x87870Bca3F3fD6335C3F4ce8392D69350B4fA4E2`; repay the same asset after liquidating in the `remove_liquidity` ETH callback.
- The attacker-constructor pattern is required for challenges that assert player nonce 1 (Backdoor, Wallet Mining, Shards).
- Withdrawal: the four event messages point at a mock target in the local test, so finalizing them is a no-op. Use a crafted 10 DVT leaf against the real `l1TokenBridge` (or burn 10 DVT) to make the bridge balance strictly below its initial value.

## Report anchors
- Bug class map: `C:/Users/TUF-GAMING/AppData/Local/hermes/reports/evm-loss-of-funds-bugclass-map.md` has A1 through A18.
- Invariant checklist: `C:/Users/TUF-GAMING/AppData/Local/hermes/reports/evm-invariant-checklist.md` has 16 patterns.
