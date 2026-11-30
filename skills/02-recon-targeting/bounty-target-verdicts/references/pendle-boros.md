# Pendle Boros target ledger

Cantina bounty `aa966ff2-4740-49da-af4a-40f85e2e82a3`, Arbitrum One, chain id 42161.

## Paid surface

Nine core proxies plus active Market, AMM and FIndexOracle instances. The deployed code is
not repo HEAD: live-only features include `cashInstantWithdraw`, `executeCashSwap`, OTC bond
lock/release, `MarketStatus.ALO`, `allowedSelectors`, `maxEnteredMarkets`, and a stripped
incentive distributor. Treat every repo-vs-live mismatch as part of the scope map.

## Candidate ledger

### OTC bond bad debt

`lockOTCBond` moves owner cash to a shared cross-account reserve outside `enteredMarkets`.
`liquidate` only settles the violator account and its markets, so the reserve is never reached.
At a live fork the position ends with about 70.25 ETH bad debt while the bond is released to a
solvent receiver. The release needs a validator signature, and the PoC substitutes the
validator key. Status: verified on fork, conditional, not submit-ready. Report lives under
`E:/audit/pendle-boros/findings/otc-bond/`.

### Cash swap cooldown bypass

`executeCashSwap` accepts `minAmountReceived = 0` and a no-op router, so `cashInstantWithdraw`
performs the cash debit without the 900 second withdrawal cooldown and `withdrawFromBox` pays
the box to the root. The same position produces the same bad debt. The API exposes a
`prepare/collateral-swap` response with `attestationSignature` and `attestationExpiry`; the live
relayer likely enforces it off-chain. Status: `blocked_relayer_policy`, `submission_ready: false`.
Do not submit as a permissionless High until the relayer policy is confirmed. Report lives under
`E:/audit/pendle-boros/findings/cash-swap/`.

### CLO gate

Live `_isPositionReduceOnly` drops the old `_isUserClosingOnly` book-size and new-order-side
checks. A CLO account can rest orders the old code blocked, but CLO status is privileged, the
orders do not move funds while resting, and fills re-run the margin and CLO checks. No loss of
funds. Negative.

### Incentive distributor

The live implementation has four selectors (`claimed`, `merkleRoot`, `setMerkleRoot`, `claim`)
while the repo source has six. `setMerkleRoot` is gated by `AccessController.canCall`; random
caller reverts `Unauthorized`. `claim` uses `msg.sender` as the user and writes `claimed` before
the token transfer. The live variant has no `verify` or `claimVerified`. No payable finding.

### `allowedSelectors`

The mapping is global per selector and caller, but the setter is admin-only. Random caller and
live relayer return false for liquidate, setMerkleRoot, claim, withdrawTo,
finalizeVaultWithdrawal, and cashInstantWithdraw, and a full grant-event scan found none. No
live grant, no permissionless path. Negative.

## Fork notes

On Arbitrum, `block.number` and `vm.getBlockNumber()` report the L1 block. Pin the fork with the
L2 head from `cast block-number --rpc-url <arb-rpc>` and record both numbers. Public RPC state is
pruned; pin a recent L2 block or use an archive endpoint. Derive order tick and size at runtime
from `descriptor()`, `getMarkRateView()`, `TickMath.getRateAtTick`, and `getOI()`.

## Verdict

No submit-ready Pendle Boros finding. Re-open only on a new deployment, a relayer policy that
accepts arbitrary cash-swap messages, or a new code hash that changes one of the negative
surfaces.
