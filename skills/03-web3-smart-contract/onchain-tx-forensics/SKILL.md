---
name: onchain-tx-forensics
description: "Use when a tx reverts: replay, read trace, map to bug."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [EVM, Foundry, Solana, Revert, Trace, BugBounty]
    related_skills: [vyper-solidity-bounty-hunt, foundry-audit-harness, solana-bounty-onchain-poc]
---

# Onchain transaction forensics

Turn one reverted transaction into a verified root cause, and when the failure is a protocol defect, into a finding hypothesis. Applies to EVM (`cast`, JSON-RPC) and Solana (RPC).

## When to use

- A confirmed transaction reverted and the cause is not obvious from the receipt.
- A bounty lead lives on a failure path: assumed revert, swallowed error, griefing, deadline race.
- You need to test a variant of a real call without sending a transaction.
Not for source-only review, and not for building an invariant harness (that is `foundry-audit-harness`).

## 1. Receipt first

`cast receipt <tx> --rpc-url $RPC` prints status, gasUsed, logs, and `revertReason` when the node stores it. Decode that payload with `cast decode-error <data>`: an `Error(string)` plus text is the cheapest root cause available.

- `logs []` on a failed tx is the on-chain truth. Every `emit` shown in a trace was rolled back, so never claim an approval or transfer from trace output alone.
- Keep `gasUsed`. It is the fidelity check for every replay below.

## 2. Find failed txs without an explorer

`eth_getBlockReceipts` returns every receipt in a block. One call per block:

```bash
cast rpc eth_getBlockReceipts $(cast to-hex <block>) --rpc-url $RPC > rc.json
```

`cast rpc` prints the bare array, not `{"result": ...}`. Filter `status == "0x0"`; expect a few failures per thousand txs. Take a recent block so the state stays replayable on a non-archive node. WHY: no explorer endpoint lists failed transactions reliably, and a block outside the node's retention cannot be replayed.

## 3. Choose the replay tier

| need | command | behavior |
|---|---|---|
| exact tx, fast | `cast run <tx> --quick` | state from the previous block, seconds, gas should equal the receipt |
| exact prestate | `cast run <tx>` | replays every earlier tx in the block, minutes at a high tx index |
| test variants | `cast call <to> <calldata> --from <from> --block <n-1> --trace` | seconds, no tx sent, arguments can be mutated |
| node-side tree | `cast run <tx> --debug-trace-transaction` | needs the node's `debug` namespace |
| opcode level | `cast run <tx> --trace-printer` | SLOAD/SSTORE and gas per frame |

Start with `--quick` and confirm the printed `Gas used` equals the receipt `gasUsed`. Quote a `--quick` result as previous-block state, not as the exact prestate, whenever the outcome depends on same-block activity.

When a `--quick` replay SUCCEEDS where the receipt failed, suspect a predecessor with the same calldata: compare its printed gas to the identical tx earlier in the block, and treat cast's mismatch warning as the signal to switch methods. `https://eth.drpc.org` served archive state 97 days back and `debug_traceTransaction` for the same range in this session, so `cast run <tx> --debug-trace-transaction` there returns the exact on-chain tree without replaying the block.

## 4. Read the call tree

- Indentation is depth. `[N]` is the frame's gas limit, not gas spent. `[staticcall]` and `[delegatecall]` are marked after the arguments.
- `--trace-printer`'s `gas:` column is the transaction's remaining gas at that opcode, not the frame's own budget. Answer the gas question with both numbers: the frame's `[N]` limit from the tree and the tx-level remainder at the REVERT opcode. A 39,938-limit frame reverting while 360,307 tx gas remained is a deliberate check, not exhaustion.
- The innermost `<- [Revert] reason` is the origin; every parent repeats it as it propagates. Read the bottom, not the top.
- `grep -n "\[Revert\]"` on the captured output beats scrolling a tree whose argument dumps run for kilobytes.
- `emit` lines inside a frame that later reverts never reached the chain.

## 5. Explain before blaming

Compare every time-shaped argument in the calldata with the block clock: `cast block <n> --field timestamp`. An expired deadline, a future nonce or a stale signature is caller error, and most production reverts end here.

Only after that, test preconditions (allowance, balance, authorization) with `cast call` at block n-1. WHY: a revert reads like a contract defect until the timestamp comparison falsifies it.

## 6. Storage and bytecode

```bash
cast storage <addr> <slot> --block <n> --rpc-url $RPC
cast index <key_type> <key> <slot>     # mapping slot, three arguments
cast code <addr> --rpc-url $RPC
cast codesize <addr> --rpc-url $RPC
```

Discover a slot by matching `cast storage` output against a known getter value, then record it. A mapping slot cannot be guessed; `cast index` derives it from the key, its type and the mapping's slot. WHY: a hand-picked slot reads an unrelated field and turns the check into a false negative.

## 7. Trace to finding hypothesis

| pattern | trace signature | why it pays |
|---|---|---|
| silent failure | CALL frame reverts, parent continues and succeeds | low-level return value ignored or caught, state assumed updated |
| revert DoS | one frame in an identical loop reverts, the whole batch fails | a single hostile recipient blocks every payout |
| assumed revert | same call at the same block with a mutated argument succeeds | the guard that should reject is missing |
| deadline off-by | a time argument sits near the block timestamp and the caller controls it | griefing by holding the tx past the bound |
| gas griefing | inner frame exhausts gas under the 63/64 rule | returndata bomb or unbounded loop paid by the victim |
| delegation context | DELEGATECALL frame writes the caller's storage | access control must be read in the caller's context, not the library's |

The mutation test is what converts forensics into audit work: replay at n-1, change one argument, compare status and reason.

Read enum order from verified source, not from memory. Blockscout v2 `/api/v2/smart-contracts/<impl>` returns `additional_sources` containing files such as `contracts/library/ValidatorStatus.sol`. State-machine enums are not declared in the intuitive order, and deciding which statuses are terminal drives every increment and decrement accounting claim. WHY: an assumed enum order turns a consistent cache into an invented underflow finding.

Price a gas-griefing hypothesis with `cast estimate <addr> 'viewFn(...)' args --rpc-url $RPC` on the affected account and on a cached or control account. Record both numbers and the per-item scaling, then check the program's exact unbounded-gas wording before calling it payable when the loop is bounded by a configured cap. WHY: the measurement establishes the cost, while the cap decides whether the severity tier applies.

Before accepting an underflow or DoS hypothesis on a cache introduced by an upgrade, enumerate every account and compare the cached value against a recomputed loop value. `getValidatorsByOperator(address,1,pageSize)` returns a dynamic array of dynamic structs; decode the element offsets and read the first word of each element as the status. A 285-operator, 3,383-validator check took 1,140 read-only calls at six threads with backoff and closed the underflow claim with zero mismatches. WHY: a cache that is mostly uninitialized cannot underflow, and guessing that from a single sample misses the actual deployment state.

## 8. Pass gate

Done only when all five are answered without an explorer:
1. Which frame reverted first, and which selector it called.
2. Whether the cause was input, state or time, with the number that proves it.
3. Gas left in the reverting frame, and whether it ran out.
4. Which logs appear in the trace but not in the receipt.
5. Whether any `success=false` frame failed to fail its parent.

## 9. Pitfalls

- `cast run --quick` exits 0 on a reverted transaction. The signals are stderr `Error: Transaction failed.` and the tree. Never branch on exit code in a script.
- Public full nodes are not archives. Replaying a block outside retention fails with an archive-state error; use an archive endpoint and record it with the block number.
- Most public endpoints do not expose `debug_`; `--debug-trace-transaction` fails there with `method not found`. Keep it as an option for endpoints that do expose it.
- JSON-RPC batches larger than two requests fail on common public endpoints: 50 requests returned HTTP 400 and 10 returned `{id:0, error:-32601 method is not available}` on drpc. Use single `eth_call` requests through a six-worker thread pool with exponential backoff instead. A 1,140-call sweep finished in about 30 seconds this way.
- Foundry 1.9 `cast tx --json` wraps the object as `{success, data, errors, schema_version}`, with the transaction fields under `data`. When a JSON parse raises a missing key, print the top-level keys before assuming the field name. `cast receipt --json` stays flat.
- `cast call --trace` writes the failure line to stderr and the tree to stdout. Capture both or the tree looks empty.
- A full replay of a tx at a high index can run for minutes. Background it instead of blocking a session.
- Free public endpoints can stop serving a prestate minutes after the first successful replay: the same `--quick` run that worked at 04:00 returned `403 Archive requests require a personal token` at 04:03. Save the call tree and the opcode trace to files on the first success, and use an archive endpoint before citing a replay in a report.

## 10. Solana

Same order of work: find the failing signature, read `meta.err`, then the log tail. The scan, the transaction-version requirement, the per-program error rule and the compute-unit reading are in `references/solana-failed-tx.md`.

## 11. Deliverable

Write the analysis or the drill to `reports/` under a topic name, in casual Indonesian with no em-dashes. Record provenance: tool version, endpoint, block or slot range, and which numbers were measured versus read from docs. Put the pass-gate answers in the artifact so a later session can re-verify without redoing the fetch.

## References

- `references/solana-failed-tx.md` - signature scan, `maxSupportedTransactionVersion`, error-code mapping, log and compute-unit reading for a failed Solana transaction.
