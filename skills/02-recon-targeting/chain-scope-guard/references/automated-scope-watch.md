# Automated scope watch and local additions

Use when a program's scope includes factory-created children (`count()` and `vaults(i)`, `isVault`) and the operator authorizes a watch that appends new children to the local program file.

## Procedure

1. Read the count and every child getter each tick. Store a state file and append one JSONL row per check.
2. Compare with the prior state. Alert only when the count grows or a child is missing from the In Scope rules.
3. Before appending, back up the program file. Parse existing rule lines only from the In Scope section:
   `in_section = text.split("## In Scope", 1)[1].split("## Out of Scope", 1)[0]`, then match `^- evm:<chain>:(0x[0-9a-fA-F]{40})\s*$`.
   Do not collect addresses from the whole file. The same address can appear in Special Rules prose or in Out of Scope, and a whole-file regex makes a missing In Scope rule look present.
4. Insert new rules immediately before `## Out of Scope`, one canonical `evm:<chain>:<address>` line each. Record an OPERATOR-AUTHORIZED LOCAL ADDITION line in Special Rules with the authorization, source getter, and review date.
5. Validate after the write: run `chain_scope_guard.py --audit` and `--explain` on every added address. On parse error, conflict, or `authorized: false`, restore the backup and log the rollback. Never leave a partially written program file.
6. If the guard runs from Python or a cron script on Windows, call `chain_scope_guard.py` directly with `sys.executable` and native `C:/...` paths. `bash scope.sh` launched from Python can resolve a WindowsApps `python3` alias and fail before the guard runs.
7. Write a separate audit summary file every tick with `parse_errors`, `conflicts_found`, `in_scope_total`, and `out_scope_total`. Alert with a fingerprint so the same broken state is reported once, and print a recovery line when it returns to zero.

## Pitfalls

- A count increase is not authorization. Append only when the operator authorized that child class; otherwise record the child as a candidate and keep it denied.
- `--audit` only reports a conflict once both rules exist. A child missing from In Scope but named in Special Rules prose is not a conflict, so run `--explain` on every added address after the write.
- Do not append an address merely because it appears in Special Rules. Only a rule line authorizes.
