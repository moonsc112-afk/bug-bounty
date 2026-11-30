# Live-instance enumeration and struct decoding

Use before calling a shared-implementation finding latent or live, and before
claiming an approval/team/accounting impact from a public getter.

## 1. Enumerate the deployed population

Factories are usually not enumerable on-chain. Read their deployment events from
Blockscout v2, which supports pagination without an API key:

```bash
curl -sL "https://eth.blockscout.com/api/v2/addresses/<FACTORY>/logs" \
  -o page0.json
```

Each response has `items[]` and `next_page_params`; append
`?<urlencoded next_page_params>` for the next page. Decode the event's
`decoded.parameters` (for a Yearn-style vault factory, `NewVault(address,address)`)
to get every clone address. Record the block number with each clone.

Do not stop at the newest vault and do not use one vault's queue as the
population. A shared implementation can be used by strategies in older vaults,
and a strategy can be deployed outside any Yearn vault.

## 2. Read every instance and every strategy

For each vault, read `get_default_queue()`; for each strategy, read
`apiVersion()`, `totalSupply()`, `totalAssets()`, `lastTotalAssets()`. A strategy
using the implementation you are auditing can be identified by `apiVersion`
even when the vault is an older version.

PublicNode accepts JSON-RPC batches and is useful when a public endpoint blocks
`eth_getLogs` or batches:

```python
payload = [{"jsonrpc":"2.0","id":i,"method":"eth_call",
            "params":[{"to":addr,"data":data},"latest"]}
           for i,(addr,data) in enumerate(calls)]
# POST to https://ethereum-rpc.publicnode.com
```

Useful selectors:

| Call | Selector |
|---|---|
| `get_default_queue()` | `0xa9bbf1cc` |
| `apiVersion()` | `0x25829410` |
| `totalSupply()` | `0x18160ddd` |
| `totalAssets()` | `0x01e1d114` |
| `strategyTotalAssets()` | `0x9cdb1593` |
| `lastTotalAssets()` | `0x568efc07` |

Dynamic `address[]`/`string` returns start with an offset word, then a length
word. Decode both; do not assume a fixed-width return.

Record a table of instance, version, supply, assets, and the vulnerable state
flag. That table is the artifact for a "live" or "latent" verdict.

## 3. Decode public struct getters with the verified source

A Vyper `public(HashMap[uint256, Approval])` getter returns every field in the
struct, in declaration order. If the first field is `bytes32` (ipfs, id, hash),
an ABI that omits it shifts every later field by one slot: the decoded "team"
is the low 20 bytes of the hash, the decoded "period" is the real team, the
decoded "token" is the real period, and so on. That can manufacture an approval
for a real-looking address and a real-looking amount.

Take the full tuple from the verified source, for example:

```text
approvals(uint256)(bytes32,address,uint256,address,uint256,uint256,uint256)
```

Then cross-check the decoded entity against an independent registry:
`is_team(team)`, the team's revenue for the period, and the period's current
value. If the entity is not registered or the period has no revenue, the
accounting mutation is not a team/bonus impact.

## 4. Separate live balance from harness balance

When a PoC calls `deal` to give the attacker or a payout pool the asset it later
receives, the payout proves the harness is solvent, not that the live system can
pay. Read the live token balance of the pool, the live allowance, and the live
claim capacity before calling the impact realized. If the live balance is zero,
the finding is latent; keep the harness payout out of the impact sentence.
