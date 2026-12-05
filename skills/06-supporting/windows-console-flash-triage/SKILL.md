---
name: windows-console-flash-triage
description: Use when cmd/console windows keep popping up on Windows.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [windows, scheduled-tasks, console, diagnostics]
    related_skills: [windows-package-upgrades]
---

# Windows console-window flash triage

## When to Use

Use when a `cmd`/Windows Terminal window keeps appearing on Windows (every few minutes, at logon, or
at odd intervals), or when a scheduled task/startup script visibly flashes a console.

A window that appears (and often vanishes) on a timer is almost always a
**scheduled task or startup script running a console-subsystem program** under an interactive
principal. Find the repeat cadence, match it to a task trigger, then hide the task's window without
changing what it does.

## 1. Enumerate console-capable scheduled tasks

PowerShell (write the script to a file and run `powershell -NoProfile -ExecutionPolicy Bypass -File`;
do not fight bash quoting inline):

```powershell
Get-ScheduledTask | ForEach-Object { $t=$_
  foreach ($a in $t.Actions) {
    if ($a.Execute -match '(?i)cmd\.exe|powershell|pwsh|wscript|cscript|bash|node\.exe|python|conhost' -or $a.Arguments -match '\.(cmd|bat|ps1)"') {
      $i = $t | Get-ScheduledTaskInfo
      [pscustomobject]@{ Task=$t.TaskPath+$t.TaskName; State=$t.State; Exec=$a.Execute; Args=$a.Arguments
        LastRun=$i.LastRunTime; RC=$i.LastTaskResult; Next=$i.NextRunTime }
    }
  }
} | Sort-Object LastRun -Descending | Format-List
```

Get each candidate's repetition with `($t.Triggers | % { $_.Repetition.Interval })` (e.g. `PT5M`, `PT30M`)
and compare with how often the user sees the window. `Hidden=False` in task settings is irrelevant:
the Task Scheduler "Hidden" checkbox only hides the task from UI lists, never the console.

Also check `HKCU/HKLM ...\CurrentVersion\Run`, both Startup folders, and permanent WMI consumers
(`root\subscription` `__EventConsumer` / `__FilterToConsumerBinding`).

## 2. Live probe

Poll `Get-CimInstance Win32_Process` every 250 ms for 60-100 s, logging Name, ProcessId,
ParentProcessId, parent Name and CommandLine for cmd/conhost/OpenConsole/node/python/powershell/wscript.
This catches one-off flashers; the parent chain names the owner (`bash.exe` = Hermes tool call,
`beacon-hooks.exe`, `wslhost.exe`, ...). Expect many `conhost.exe` entries in Windows 11 because every
console-subsystem child gets a conhost, hidden or not; only visible top-level windows matter.

## 3. Confirm the suspect visually

Trigger the task and list visible top-level windows, not processes:

```powershell
schtasks /run /tn "<Task>"; Start-Sleep 2
Get-Process WindowsTerminal,conhost | Where-Object { $_.MainWindowHandle -ne 0 } |
  Select-Object ProcessName,Id,MainWindowTitle
Get-CimInstance Win32_Process -Filter "Name='cmd.exe'" | Select ProcessId,ParentProcessId,CommandLine
```

On Windows 11 the default terminal is Windows Terminal, so a task running `node.exe` / a `.cmd` shows a
WT window whose title is the child path (e.g. `C:\Program Files\nodejs\node.exe`). A batch file launched
with `start "" /B foo.cmd` becomes `cmd.exe /K foo.cmd`, so the window **stays open** while the child runs.

## 4. Fix: hidden launcher (keeps the same command, no window)

`%LOCALAPPDATA%\hermes\bin\hidden_run.vbs`:

```vbs
Option Explicit
Dim sh, cmd, arg, i, n
If WScript.Arguments.Count = 0 Then WScript.Quit 2
n = WScript.Arguments.Count
If n = 1 Then
  cmd = WScript.Arguments(0)
  If LCase(Right(cmd,4)) = ".cmd" Or LCase(Right(cmd,4)) = ".bat" Then
    If InStr(cmd," ") > 0 Then cmd = "cmd /c """ & cmd & """" Else cmd = "cmd /c " & cmd
  End If
Else
  cmd = "": For i = 0 To n-1: cmd = cmd & """" & WScript.Arguments(i) & """ "
  cmd = Trim(cmd)
End If
Set sh = CreateObject("WScript.Shell")
Dim rc: rc = sh.Run(cmd, 0, True)
WScript.Quit rc
```

- `0` = SW_HIDE, `True` = wait, and `WScript.Quit rc` keeps the child's exit code in
  `LastTaskResult`, so `3`/`1` failures stay visible like before.
- Wrap multi-word node/python commands in a tiny `.cmd` next to the launcher and pass only that path;
  nested quotes through Task Scheduler args are fragile.
- Swap the action, preserving triggers/principal/settings:

```powershell
$vbs = "$env:LOCALAPPDATA\hermes\bin\hidden_run.vbs"
$act = New-ScheduledTaskAction -Execute 'wscript.exe' -Argument ('//B "{0}" "{1}"' -f $vbs, '<target.cmd>')
Set-ScheduledTask -TaskName '<Task>' -Action $act
```

- Back up first: `schtasks /query /tn "<Task>" /xml > backup.xml`. If another agent or tool created the task and may still need it, disable instead of deleting: `schtasks /change /tn "<Task>" /disable` (`/enable` restores it). The hidden action stays in place for when it runs again.

For logon windows, put a `.vbs` in the Startup folder that runs the hidden launcher, and move the old
`.cmd` out; Explorer executes `.cmd` startup entries in a visible console.

## Pitfalls

- Window polling must tolerate absence: `Get-Process WindowsTerminal` raises `Cannot find a process with the name ...` when no such process exists, and under `$ErrorActionPreference = 'Stop'` that aborts a harness halfway. Always `Get-Process WindowsTerminal, conhost -ErrorAction SilentlyContinue`.
- Bash/MSYS rewrites inner `"` in arguments passed to `wscript.exe` from a `terminal` tool call (they
  arrive as `\`), so test the launcher with quote-free args; real Task Scheduler args are unaffected.
- Hermes cron script jobs already spawn with `CREATE_NO_WINDOW` (`hermes_cli._subprocess_compat.windows_hide_flags`),
  so repeating Hermes cron jobs do **not** flash; look at external tasks first.
- Do not add `DETACHED_PROCESS`: it kills the no-window bit and every console child allocates a visible console.
- After a task's command has a real failure (non-zero rc), fix the root cause too; hiding the window
  hides the failure, so tail its log.

## Verify

Assert, do not eyeball: a small PowerShell harness with a `$fail` counter and `exit $fail`.
- Launcher round-trip: a probe `.cmd` ending `exit /b 3` must come back as exit code 3 (proves `WScript.Quit rc`), with zero new visible windows.
- Each fixed task: `Execute -eq 'wscript.exe'`, arguments contain `hidden_run.vbs`, principal still `Interactive`, trigger interval unchanged.
- Logon entry: the `.vbs` is present and the old `.cmd` is gone.
- Live tick: run the task, wait about 5 s, assert no new `MainWindowHandle -ne 0` window and that the work's log mtime advanced. A hidden launcher that also hides the work is a regression.

Re-runnable harness: `scripts/verify-hidden-tasks.ps1 -Tasks 'TaskA','TaskB'` (exit 0 = all pass).

`hermes verify` answers `no-recipe` when run outside a project root (the scratch cache dir counts as one), so behavioral assertions are the verification for this class of work, not a build/test suite.
