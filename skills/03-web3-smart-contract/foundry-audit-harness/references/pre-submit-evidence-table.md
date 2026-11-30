# Pre-submission evidence table

Use this when the engagement reaches a handoff point and the operator asks for a final evidence table before any submission. The table is a coverage and provenance ledger, not a sales pitch.

## Structure

1. **Gate table first.** Rows for the scope status of every contract the work touched, program terms that decide payout, current finding count, and any sensitive value that must stay out of the artifact. A contract absent from the scope manifest goes in the gate as a hard stop, not in the findings.
2. **Evidence table second.** Columns: `No | Area | Claim | Bukti nyata | Batas klaim`. One row per verified claim. The evidence cell names the command output, byte count, tx hash prefix, log count, gas, or artifact path that produced the claim. The boundary cell states exactly what the claim does not cover.
3. **Honesty section third.** State plainly whether bytecode exactness covers only runtime and creation bytes, whether any live loss of funds exists, whether any PoC touched real funds, and whether anything was submitted. A null result stays a null result.
4. **Source links last.** Relative links to the underlying reports and the portfolio index. Never an absolute workstation path in a portfolio copy.

## Rules

- Every row must be backed by an executed command or a read artifact. A planned check is not evidence and stays out of the table.
- Label unfinished enumeration or unresolved pagination as `UNVERIFIED` in the boundary cell, even when the observed set looks stable.
- Keep the bytecode caveat explicit: runtime and creation prefix after masking compiler immutables and CBOR metadata, not storage, intent, or economic safety. Name whether the compared source is live verified source or repo HEAD, and record HEAD-only drift separately.
- For a harness row, quote the final full-suite count and a few representative gas numbers. If tests were pruned, say so in the boundary cell so an earlier higher count in the transcript is not mistaken for the current suite.
- Do not put private keys, seeds, bearer tokens, or payout addresses in the artifact. Redact with `[REDACTED]`.
- If the suite count changes later, update the table, the source report, the portfolio copy, README, CV, and PDF in the same pass, then recheck page count, overflow, em-dash, CJK, and broken links before replying.
- Write the table in Indonesian with no em-dash. Use a comma or a colon instead.
- The table does not authorize a submission. It is evidence for the operator to decide, and scope confirmation stays an operator step.
