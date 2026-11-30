# Case study: Go staking indexer (Fractal Bitcoin, Nov 2026)

Target: `fractal-bitcoin/stake-indexer`, Go, commit `f7f7c30`. Bounty pays the
project token (FB, -99.4% from ATH), max critical ~USD 22.6k. Verdict: no
finding, verified negative with five regression tests.

Why the target was marginal: it is a Bitcoin-derived chain, so the payable
surface is a C++ node plus Go services, not contracts. The node's indexer-block
consensus path turned out to be signature-gated by a single cold key, so no
unprivileged third party can trigger it. The Go reward service was the only
tractable surface.

## What the tests proved

| Test | Package | Result |
|---|---|---|
| `TestUndoOrderDecidesPhantomUtxo` | entry/rollback | Descending undo leaves only the pre-existing output. Ascending control resurrects an output created+spent inside the window, proving the order is load-bearing. |
| `TestLegacyClaimBackfillNormalisesTxIDCase` + 3 more | component/init | YAML backfill lower-cases txid, validates 32-byte hex, rejects case-only duplicates; DB uses `ON CONFLICT (txid) DO NOTHING` then exact-compares and aborts. |
| `TestStakeAddressFormsAreCanonicalAndDistinct` | parser/protocol | For type codes 1-8 the stake address is always P2TR `bc1p`, distinct from the user address; binding check accepts the user address and rejects the protocol stake address. |
| `TestUpsertStakeAllocatedRewardBatchIsIdempotentByUniqueKey` | component/pg | Statement stays `ON CONFLICT (height, indexer_id, stake_address) DO UPDATE`, 15 params, no DELETE. |
| `TestAllocationWriterRequiresRollbackBeforeReplay` | component/pg | Writer never clears a height, so replaying without rollback leaves orphans and over-distributes. |
| `TestBuildStakeClaimedRewardDropsAdditionalRecipients` | exec/manager | 3 outputs of 100/200/300 record 1 row of 100; 500 unrecorded. |

## What the on-chain check added

- The claim payer is the same address that receives the 6.25 FB indexer-block
  coinbase, found by reading the coinbase of an indexer block (block version
  `0x20260100`, chain id `0x2026`).
- Over 301 blocks: 582 FIP-101 transactions (565 submit_proof, 11 stake,
  6 claim_reward). Every claim had exactly one payee, so the batching hypothesis
  is not observed as deployed.
- The residual risk is ordering dependence: the recorded claim is the first
  spendable output, which was the payee in 6/6 cases. A payout service that
  sorts outputs (BIP69) or prepends a change output would misattribute claims.

## Reusable pitfalls hit here

- Directory `internal/component/pg` is `package pgdb`.
- `sql.OpenDB` rejected the driver until `Connect` + `Driver` were added.
- The redis fake needed `Set/Del` on the pipeline plus full-key comparison;
  double-prefixing `GetUtxoKey` produced a false failure.
- Protocol tag was `FIP-101:<op>` in plain text, not an ordinals envelope and not
  lowercase `fip101`; the first scan returned zero hits because of that.
- `mempool.fractalbitcoin.io` is a working mempool.space-compatible API for this
  chain, but `block-height/{h}` returns a bare string and the address endpoints
  return a five-item window with zeroed stats, so block walking is the reliable
  route.
