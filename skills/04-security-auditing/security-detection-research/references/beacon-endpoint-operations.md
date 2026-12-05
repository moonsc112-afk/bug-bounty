# Beacon endpoint operations

Operational companion to `agent-telemetry-beacon.md`. Use when installing, moving,
scheduling, or removing the Beacon endpoint agent on this machine, not when auditing
its rule corpus.

## Local-only install

1. Verify the release archive before running it: download `checksums.txt` from the same
tag and compare `sha256sum`. Do not install from a mirror.
2. Dry-run with an isolated home first, so the real profile is untouched:

   ```bash
   HOME=<scratch>/home USERPROFILE=<scratch>/home \
   LOCALAPPDATA=<scratch>/home/AppData/Local BEACON_TELEMETRY=0 \
   beacon.exe endpoint install --harness hermes --service none \
     --no-backfill --no-session-sync --no-browser \
     --email <real-address> --log-path <target>/runtime.jsonl --dry-run
   ```

3. Drop `--dry-run` to install. `--email` must be a real address; placeholder domains
   are rejected. The install writes `~/.beacon/endpoint/{config.json,otelcol.yaml,
   install-manifest.json}`, deploys `beacon-hooks.exe` under `~/.beacon/endpoint/hooks/`,
   and edits the selected harness config.
4. Add `--service none` for a supervised collector when the shell is not elevated. A
   supervised collector does not restart on crash and does not survive logout, so pair
   it with a logon task (below). A Windows service needs the MSI and admin.

Keep `BEACON_TELEMETRY=0` in every wrapper and task. The CLI otherwise sends usage
telemetry by default, and the banner only appears interactively.

## Runtime log path

- Default: `~/.beacon/endpoint/logs/runtime.jsonl`. Rotation is built in at 10 MiB for
  the live file plus five archives. `endpoint install` has no `--rotate-bytes`, so a
  larger cap is not configurable there; only per-sync sweeps accept `--rotate-bytes`.
- The path is embedded in every hook command and in the opencode plugin. Moving it is
  not a config edit:

  1. Copy the live log to the new directory before switching, so history is preserved.
  2. Re-run `endpoint install` (or `endpoint repair`) with the new `--log-path` and an
     explicit `--harness`, which rewrites every hook command.
  3. Re-record hook consent, because the command string changed (see next section).
  4. Update the logon repair script to repeat `--log-path`; without it the next boot
     repairs the endpoint back to the default path.
  5. Verify routing: record the new log size, fire `hermes hooks test
     on_session_start`, and confirm the new file grows while the old path stays idle.
  6. Archive or delete the old log only after that check.

`endpoint uninstall` later needs the same `--log-path`, or the moved log is left
behind.

## Hermes shell-hook consent

Hermes stores consent in `%LOCALAPPDATA%/hermes/shell-hooks-allowlist.json` (or
`~/.hermes/` on POSIX) as `{"approvals": [{"event", "command", "approved_at",
"script_mtime_at_approval"}]}`. Matching is exact on `(event, command)`, and
`command` is the full string from `config.yaml`, arguments included.

- `HERMES_ACCEPT_HOOKS=1` bypasses the prompt for that process only; it does not write
  the allowlist. `hermes hooks test <event>` with a piped `y` also does not record
  consent. For unattended hooks, either run once interactively or write the exact
  pairs with the schema above, preserving other entries.
- The 9 Beacon events on Hermes are `on_session_start`, `on_session_end`,
  `on_session_finalize`, `pre_llm_call`, `pre_tool_call`, `post_tool_call`,
  `pre_approval_request`, `post_approval_response`, `subagent_stop`.
- After a Beacon reinstall, `hermes hooks doctor` reports "script modified since
  approval" because the hook binary mtime changed even when the command did not. Refresh
  `script_mtime_at_approval` from the current file mtime to clear the warning; consent
  itself is pair membership, not the mtime.
- Inspect with `hermes hooks list` (shows allowlisted state and matcher), test with
  `hermes hooks test <event>`, remove with `hermes hooks revoke "<command>"`.

## Unattended execution on Windows

A non-admin shell usually cannot create a logon task through `schtasks` (Access
is denied). Use the ScheduledTasks PowerShell cmdlets, which register a current-user
task without elevation:

```powershell
$action = New-ScheduledTaskAction -Execute 'wscript.exe' `
  -Argument '"E:\tools\beacon\start-beacon.vbs"'
$trigger = New-JobTrigger -AtLogOn -User $env:USERNAME
Register-ScheduledTask -TaskName 'BeaconEndpointCollector' -Action $action `
  -Trigger $trigger -Description 'Start Beacon collector at logon' -Force
```

Wrap the command in a `.vbs` so no console window flashes:

```vbscript
Set sh = CreateObject("WScript.Shell")
sh.Run """E:\tools\beacon\start-beacon.cmd""", 0, False
```

- `New-JobTrigger -Daily -At '09:00'` does not accept `-User`; the AtLogOn variant does.
  Registering without `-User` runs the task as the current interactive user.
- Verify with `Get-ScheduledTaskInfo`: `LastTaskResult` 0 means the script exited 0.
  `Start-ScheduledTask` exercises it immediately without waiting for the schedule.
- For a silent scan job, run `pythonw.exe <script.py>` rather than `python.exe` so no
  console appears. Keep the interpreter path explicit; a Python upgrade moves it and
  the task then fails with a non-zero result.

## Daily scan job

A local scan costs roughly one to two seconds of CPU and a transient 100 to 300 MB of
RAM, dominated by rule loading, so a daily run is cheap. Keep the output outside the
skill tree:

- `latest.json` (raw scan), `summary-YYYY-MM-DD.md`, `seen.json` (fingerprints),
  `history.log` (one line per run).
- Fingerprint a finding as `rule_id|session_id|first_event_id` and mark it `BARU` only
  when absent from `seen.json`. Seed the baseline on the first run, then new markers
  mean new activity.
- Filter to `high` and `critical` for the summary; the full JSON still holds the rest.
- Parse the scan JSON with Python, not PowerShell. `ConvertFrom-Json` on a top-level
  array can hand back one object, which makes every `.Count` equal 1 and collapses the
  table into a single row.

## Harness scope and cleanup

`endpoint repair --harness auto` writes hooks into every runtime it detects. That is
the default, and it is how stale hooks end up in Antigravity, Claude Code, opencode,
Kiro, Devin CLI, Devin Desktop, and Windsurf. Symptoms: a host UI reports a disabled
PreToolUse hook (`jsonhook__...` ids in Antigravity), or a runtime silently stops
emitting.

- Always pass `--harness hermes` (or a comma list) on install, repair, and the logon
  script.
- Audit per harness with `endpoint hooks status --harness <id>`; ids seen here include
  `claude`, `antigravity_cli`, `opencode`, `kiro`, `devin-cli`, `devin-desktop`.
- Remove with `endpoint hooks uninstall --harness <id>,<id>` and confirm
  `installed=false`.
- Uninstall may leave a file it created, such as `.claude/settings.json` carrying only
  Beacon OTEL env or an empty `hooks.json`. If the file's birth time matches the install
  and it contains nothing else, delete it; verify sibling files survived.

## Uninstall

Run `endpoint uninstall --dry-run` first. It stops the collector, **restores the
harness config from Beacon's own pre-install backup**, and removes the endpoint config
and runtime log. Consequences:

- Config changes made after install are reverted, not just the Beacon hooks. Back up
  `config.yaml` before uninstalling if anything else changed.
- Add `--keep-logs` to retain evidence, `--keep-config` to retain hooks, and
  `--log-path` when the log was moved.
- Uninstall does not remove: the scheduled tasks, the binaries directory, the PATH
  wrapper, allowlist entries, or the rules store under `~/.beacon/endpoint/rules`.
  Remove those explicitly and verify with `endpoint hooks status` and a config grep for
  `beacon-hooks.exe`.

## Verification checklist

1. `endpoint status`: collector running, expected log path, `Beacon Cloud: not
   connected` when local-only, enforcement and session sync off.
2. `endpoint hooks status --harness hermes`: `installed=true`; every other harness
   `installed=false` unless deliberately enabled.
3. `hermes hooks list`: expected count allowlisted, zero "not allowlisted".
4. Fire `hermes hooks test <event>` and confirm the configured log grows.
5. `endpoint doctor`: zero failures; remaining warnings are only harnesses you chose
   not to install.
