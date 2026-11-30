# Proving accounting invariants in a stateful service

When the bounty target is a backend service (indexer, reward engine, claim
processor) backed by Postgres and Redis, the payable bugs sit in reward math,
idempotency, rollback and claim recognition. Do not stand up the real
infrastructure. Drive the shipped functions from a test in the same package
with fake drivers, so the code under test is the code that runs in production.

## Harness pattern (SQL + Redis)

- Fake SQL: implement `driver.Connector`. `sql.OpenDB` needs BOTH
  `Connect(context.Context) (driver.Conn, error)` and `Driver() driver.Driver`;
  an `Open(string)` method alone compiles fine but fails the call with
  "does not implement driver.Connector". For writes wrapped in a transaction,
the conn must also implement `BeginTx` returning a `driver.Tx` whose
  `ExecContext` records statements.
- Switch on a table-name substring in `QueryContext`, never the full SQL text:
  the statement gets reformatted by unrelated refactors while the table keeps
  its name.
- Rows need the exact column names and Go types the production scanner expects
  (`int64` heights, `[]byte` payloads, hex-encoded keys that the reader will
  decode). A column-count mismatch fails inside the production code with a
  scan error that looks like a business bug.
- Fake Redis: embed `redis.UniversalClient` in a struct and override only
  `Pipeline()`; apply the queued `Del`/`Set`/`IncrBy` ops in `Exec` so the
  assertion sees final state rather than intent.
- Package-level handles (`pgdb.StakeDB`, `rdb.RdbUtxoClient`) are globals: capture
  the old values, replace, and restore with `t.Cleanup` so a later test in the
  package is not poisoned.

## Pitfall: directory name is not the package name

A test file must declare the directory's own package, which can differ from the
path segment (`internal/component/pg` is `package pgdb`). A wrong declaration
aborts the entire package build with "found packages X and Y", which fails every
test in that package, not only the new file. Read the first line of one non-test
file before writing the test.

## Test patterns that actually move a hunt

1. **Ordering as an invariant.** For rollback or undo code, build two heights:
one output created at H and spent at H+1, one created before H and spent at H+1,
and one created at H still unspent. Apply undo descending, then ascending, from
the same starting state. The ascending control must leave a phantom UTXO; the
production order must not. Why: storage restores rows verbatim, so nothing
below the loop enforces order, and the loop is the only thing preventing a
phantom balance that inflates stake weight and therefore allocations. State
explicitly that the reader trusts stored rows, and offer a reader-side
cross-check as defense in depth rather than calling it a bug.
2. **Idempotency as a contract on the SQL.** Capture statements and assert the
conflict target, `DO UPDATE`, and the bound parameter count. Why: rows can be
idempotent while a side effect is not, and a refactor from `DO UPDATE` to
`DO NOTHING` silently drops corrected amounts while a plain `INSERT` aborts
replay.
3. **Row vs side-effect asymmetry.** Grep for counters incremented next to the
upsert (cached totals, per-owner accumulators). A replay keeps rows idempotent
while double-counting the counter. Check who reads that counter before
assigning severity: a display field is a hardening note, a payout input is a
finding.
4. **Key narrowing.** When the row's primary key is a transaction id, one
transaction can only record one recipient. A multi-output payout therefore
under-records, and total-paid minus recorded equals re-claim headroom.
Quantify the gap in the test, then hand the operator one cheap historical query
(does a payout transaction carry more than one recipient output). Do not call it
a finding while the payer's batching behavior is unknown.
5. **Skip list from fix history.** On a hardened service, commit subjects often
carry an internal QA id per fix. Group the log by that id, then check each fix
for a regression test. A fix with no test, or a class of fix applied to one call
path only, is the remaining ground. Never re-report a fixed class without
showing the fix incomplete.

## Baseline and artifacts

- Baseline: `go build ./...` then `go test ./...` in WSL on Windows, so the POSIX
  environment matches the tests. Report the per-package `ok` lines; "suite is
  green" without them is an unverified claim.
- Scratch clones are pruned. Copy the clone into the target's audit directory and
  emit a patch of the added tests so the work survives the session.
- `git diff` ignores untracked files. Run `git add -N <paths>` first or the patch
  artifact is empty and looks like a clean tree.
- A clean negative is a deliverable: report "no finding yet" with the tests as
  evidence, the one hardening suggestion, and the exact command to re-run. Do not
  dress a design assumption up as a vulnerability to justify the time spent.
