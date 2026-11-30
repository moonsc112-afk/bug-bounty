---
name: go-reward-indexer-audit
description: "Use when auditing Go reward/staking indexers: harness."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [bug-bounty, go, indexer, staking, reward-accounting, harness]
    related_skills: [finding-validation-gate, bounty-target-verdicts, bugbounty-target-selection, consensus-divergence-audit]
---

# Auditing Go reward / staking indexers

A staking indexer is not a contract. It is a Go service that watches a chain,
recomputes balances, allocates a block reward across stakers, and lets them
claim. The payable bugs are accounting bugs: double allocation, lost allocation,
phantom balance that inflates stake weight, and claim records that under-count
what was paid. None of that is visible from reading structs; it needs a harness
that drives the real functions.

This skill is the harness pattern plus the invariant checklist. It applies to any
Go service in the shape "block scanner -> Postgres state -> Redis cache ->
reward split -> claim".

## When to Use

Load when the target is a Go indexer, staking service, reward distributor, or
proof publisher, especially when the program pays only for loss of funds and the
repo has no runnable harness for its reward path. Also load when a verdict note
says "no finding yet" on such a service and the next step is to make the
negative reproducible instead of asserting it.

Do NOT load for Solidity/Rust on-chain reward contracts (use the chain-specific
audit skills) or for a pure REST wrapper with no accounting.

## Build the baseline before reading code

```bash
go version || echo NO_GO
cd <repo> && go build ./... && go test ./... 2>&1 | tail -20
```

On this host Go usually lives only in WSL (`/usr/local/go/bin/go`, v1.25.x) and
the repo is reached through `/mnt/c/...`. Call the absolute binary; a login
shell may not have it on PATH. Record the commit and the package list that
passes: a later negative is only evidence if the baseline is green.

If the repo ships tests that already cover a path, extend the repo's own
doubles. Do not write a mock that reimplements the code under review.

## The two doubles you need

Both follow the same rule: swap the package-level client, defer the restore.

### 1. SQL through a fake driver, not an ORM mock

The service typically holds `var StakeDB *sql.DB`. Replace it with
`sql.OpenDB(fixture)` where `fixture` implements `driver.Connector`.

Required surface:

- `Open(string) (driver.Conn, error)` and `Connect(context.Context) (driver.Conn, error)`
  and `Driver() driver.Driver`. `sql.OpenDB` requires `Connector`; a bare
  `Open`-only driver fails with "missing method Connect".
- On the conn: `Prepare`, `Close`, `Begin` (may return an error if unused),
  `QueryContext`, and `BeginTx` returning a `driver.Tx` that also implements
  `ExecContext`.
- `QueryRowContext` on `*sql.DB` routes through `QueryContext`, so one method
  serves both call styles.
- Rows: implement `Columns`, `Close`, `Next` with `io.EOF` at the end. Return
  values whose types match the scan targets (`int64` for `uint32`/`uint64`
  scans through `database/sql` is safest).

Dispatch on a substring of the query (`strings.Contains(q, "indexer_undo_new")`)
and return only the columns that query selects, in order. Keep a `queries`
slice so a test can assert which statements were issued and in what order.

### 2. Redis by embedding the interface

```go
type fakeRedis struct {
    redis.UniversalClient        // nil embedded: unimplemented methods panic, which is what you want
    hashes map[string]map[string]string
    utxos  map[string][]byte
}
func (c *fakeRedis) Pipeline() redis.Pipeliner { return &fakePipe{client: c} }
```

The pipeline queues closures and applies them in `Exec`, so ordering and
"response lost after write" failure modes are testable. Override only the
methods the path calls (`Get`, `SetNX`, `Del`, `HGet`, `HSet`, `HDel`, `IncrBy`,
`Set`, `ZIncrBy`, `ZRemRangeByScore`). Embedding the interface means an
unhandled call panics loudly instead of silently returning zero values.

`t.Cleanup(func(){ pgdb.StakeDB, rdb.RdbUtxoClient = oldDB, oldUtxo })` after
every swap. Tests mutate package globals and will otherwise poison each other.

Working skeleton: `scripts/harness_skeleton.go`.

## The invariant checklist

Write one test per row. Each must be able to fail.

| # | Invariant | How it breaks |
|---|---|---|
| 1 | Rollback replays undo heights in DESCENDING order | Ascending order resurrects an output created and spent inside the rolled-back window (phantom UTXO -> inflated balance -> inflated stake weight) |
| 2 | Undo-spent excludes outputs created in the same or a later block | Restoring a same-block spent output creates a spendable ghost |
| 3 | The undo reader re-checks that spent and new sets do not overlap | Writer-side filtering only is a single point of failure; a manual row or refactor reintroduces the ghost |
| 4 | Reward rows are written with `ON CONFLICT (unique_key) DO UPDATE`, never plain INSERT or DO NOTHING | Plain INSERT aborts a replay; DO NOTHING silently keeps a stale amount |
| 5 | The allocation writer does not DELETE; only the rollback path deletes by height | A delete in the writer destroys another process's rows |
| 6 | Replaying a height with a changed stake set leaves orphans | Proves the replay must be preceded by rollback; document it as a requirement |
| 7 | Claim rows are keyed by txid and duplicate detection normalises case | Two rows for one payout double-count the claimed amount |
| 8 | Startup backfill is idempotent and fails closed on a conflicting row | Silent overwrite hides a corrupted history; abort is correct |
| 9 | Claim recognition records EVERY recipient of a batch payout | `first spendable output` records one row per tx: batching under-counts and re-opens the claim |
| 10 | Address normalisation is identical across binding, balance scan and claim allowlist | bech32 lower-case + `EqualFold` vs base58 case-sensitive: a mismatch misattributes or drops a payout |
| 11 | Claim recipient is identified by the request or stored binding, not by the first spendable output | A payout that sorts outputs (BIP69) or prepends change credits the wrong address and leaves the real claim open |

### Negative controls are mandatory

A test that passes proves nothing unless flipping the input makes it fail. For
every ordering or set invariant, run the wrong order and assert the WRONG result
explicitly (for example: ascending undo leaves the phantom outpoint present).
The inverted control is the evidence that the invariant is load-bearing.

### Quantify, do not assert

Turn each code-level gap into a number in the test: "3 outputs of 100/200/300
recorded as 1 row of 100 leaves 500 unrecorded". A reviewer and the bounty
triage both act on the number, not on the adjective.

## Read the on-chain side before calling it exploitable

An indexer bug is only payable if the deployed service actually does the thing
the code allows. Check the chain:

- Find the payout/settlement address from the service's own parameters or from
  the coinbase of the block type it serves, then read its transactions.
- Count distinct recipients per transaction; count how many transactions of the
  relevant operation exist in a window.
- Protocol tags are usually plain text in an OP_RETURN (`FIP-101:claim_reward`),
  not an ordinals envelope; decode the push payload hex before matching. Validate
  a zero-hit scan against one known-positive transaction before concluding
  absence: a wrong tag pattern reads as "no activity" on a busy chain.
- A mempool.space-compatible API is the cheapest full-tx source when the
  explorer hides vin/vout. `block-height/{h}` returns a bare string, not JSON.
  Address endpoints there can return a tiny window with zeroed stats, so walk
  blocks when the window must be complete.
- `scripts/scan_protocol_payouts.py` walks that API, tallies tag-prefixed
  operations and flags multi-recipient payouts. Use `--tally` for the operation
  mix and `--sender` for a known payout address.
- Record the recipient's output position, not only the count. When the recorder
takes the first spendable output, a payout that sorts outputs (BIP69) or puts
change first credits the wrong address while the real claim stays open. Six of
six recipient-first is evidence of the current ordering, and it names the
precondition a later service change would break.
- Report the sample size. "Six claims, all single-recipient" resolves the
  batching hypothesis for that window; it does not prove the service never batches.

## Pitfalls

- **Go package name is not the directory name.** `internal/component/pg` is
  `package pgdb`. A test file in that directory with `package pg` fails the whole
  module with "found packages pg and pgdb".
- **`sql.OpenDB` needs `driver.Connector`**, not a `driver.Driver`.
- **Outpoints and hashes are stored hex-encoded.** The reader hex-decodes, so the
  fake must hex-encode the key on the way out.
- **`uint256.begin()` returns internal little-endian bytes**, not the displayed
  hex order. Never assert on a cursor or hash by eye; decode in the test.
- **A passing package suite can still hide global-state leakage.** If one test
  forgot `t.Cleanup`, later tests read the previous fake.
- **`go test ./...` needs the modules downloaded.** First run on a fresh clone
  takes minutes on /mnt/c; do not read the delay as a hang.
- **Do not report a code-allowed bug as a finding** until the service is shown to
  do it, or the program accepts a code-only demonstration. Label it a candidate
  with the exact validation step.
- **Windows line endings.** `git add -N` + `git diff` on a CRLF working tree emits
  warnings and can strip context; keep the patch as the durable artifact and
  state the exact `go test` command instead of relying on the patch alone.

## Before claiming a payable impact

Load `finding-validation-gate` and run its economic checks before calling any indexer finding payable. Four that decide this work:

- **Attacker profit.** Follow the value to its final receiver. A bug that makes the protocol pay a third party (a sequencer, relayer, or fee sink) with no attacker gain is griefing, and programs pay loss of funds, not griefing.
- **External premise.** When the payload or proof field is consumed by a service you do not control, read that service's documented error table and query its live quote or policy for the exact account and destination before calling the value attacker-chosen. A counterparty that rejects `field != quote` makes a caller-chosen value unreachable, however clean the fork PoC.
- **Refill and re-arm.** A restored counter must be clamped by both the outstanding amount and the originally budgeted amount. If it is, the reset returns the counter to its prior value and is not a free budget.
- **Production sample.** A 46-of-46 population is evidence; one crafted request is not. Query the live service and the chain for how the field is actually used before writing an impact paragraph.

Record the resulting verdict in `bounty-target-verdicts` with the exact rule that kills the lane and the condition that would reopen it.

## Deliverable

1. One test file per invariant group, in the package that owns the code.
2. A single patch file plus the clone path, both under the audit root
   (`E:/audit/<target>/` on this host), because the scratch clone is pruned.
3. A durable markdown note: baseline commit, green packages, each invariant with
   its result and negative control, the quantified gap, the on-chain sample, and
   an explicit "no finding yet" verdict when that is the truth.
4. Close with the rerun command. A negative without a rerunnable artifact is a
   claim, not evidence.

## Case study

The worked example, including the exact five tests and what each proved on a
real staking indexer, is in `references/case-fractal-stake-indexer.md`.
