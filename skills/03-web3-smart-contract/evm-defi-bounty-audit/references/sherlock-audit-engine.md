# Sherlock Audit Engine engagement

Use when an engagement supplies `context/statements.json`, `context/judging-guidelines.md`, `context/severity-set.json`, `context/scope.json`, and a prior report. Load this before any PoC and before endorsing a submitted report.

## statements.json shape

`{version, files:[{path, statements:[{id, lines, quote, dimensions}]}]}`. Each dimension is `true_finding`, `known`, or `scope`, and each has `{level, fails[]}`. Levels are `decisive` or `leans_accepted`.

Counting trap: a report may say "123 decisive statements and 1,580 leans-accepted statements". Those are level ASSIGNMENTS, not statement counts. Count `files[].statements[]` for the total, then count statements with at least one decisive dimension and statements with at least one leans dimension. A file can hold 1,286 statements while assignments total 1,703. Never repeat the report's miscount.

## Dedup before the PoC

- Grep `quote` for every keyword of the behavior, and for any S-id the report cites.
- Quote the exact S-id, dimension, level, and sentence. A report's paraphrase or internal rebuttal is not the statement.
- `known: decisive` is terminal prior art. Read the statement text yourself, especially when the report claims the behavior is "not enumerated": the statement may enumerate the exact case in one sentence.
- `true_finding: decisive` rejects the issue outright. `true_finding: leans_accepted` rejects below the top three tiers, so a Low candidate is still Dismissed.
- `scope: decisive` removes the file or asset from the engagement.
- A `leans_accepted` statement is not a free pass at Low severity.

## Payout math

- Judging 5.1: payout requires at least 2 Accepted issues and an Issues Ratio of 20 percent or more. A batch of borderline-known Lows that all Dismiss leaves the ratio at 0/n.
- Judging 5.8: only Accepted issues of Low or higher are rewarded, so Low is not automatically worthless.
- Judging 5.7: PoC is required for Critical/High and strongly recommended for Medium. A pass count without the artifact is not a PoC.
- Read `severity-set.json`: Critical/High/Medium/Low thresholds are economic and percentage-based. Check whether the claimed impact clears the threshold.

## Auditing a handed-over report

1. Recompute every count: total findings by severity, per-round totals, test counts, statement counts. PDF extraction can scramble a table while the prose stays wrong.
2. Locate every claimed PoC, draft, and log in the delivered bundle. If absent, write UNVERIFIED and do not repeat the pass counts. Re-run at least one PoC from the exact source.
3. Verify the toolchain: `forge --version`, `solc --version`. Compare with the report. A toolchain that is not present cannot reproduce a claim.
4. Re-check severity labels against the severity set and the DoS rule (locked funds over a week, time-sensitive availability, permanent lock).
5. Re-check the recommendation against 5.1. A batch of real Lows can be net-negative for the account when two or more are likely Dismissed.
6. For each cited statement, read the quote in `statements.json`, not the report's paraphrase.
7. Record the report's own admissions (incomplete campaign, pass counts from subagent runs, test-suite bugs) as limitations, not as findings.
8. End with a clear verdict on whether the submission recommendation is sound, not just on whether the report's numbers are accurate.
