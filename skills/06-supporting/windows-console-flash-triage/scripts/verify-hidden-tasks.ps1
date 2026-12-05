<#
Re-runnable check for scheduled tasks moved onto the hidden VBS launcher.

  powershell -NoProfile -ExecutionPolicy Bypass -File verify-hidden-tasks.ps1 `
      -Tasks 'HermesGeminiBridgeWatch','BFL Studio MCP Keepalive'

Exit 0 = every check passed. Parameter defaults match the layout used by the
windows-console-flash-triage skill (hidden_run.vbs under %LOCALAPPDATA%\hermes\bin).
#>
param(
    [string]$Vbs = "$env:LOCALAPPDATA\hermes\bin\hidden_run.vbs",
    [string[]]$Tasks = @(),
    [int]$SettleSeconds = 5
)

$fail = 0
function Check($name, $ok) {
    if ($ok) { Write-Output ("PASS  " + $name) }
    else { Write-Output ("FAIL  " + $name); $script:fail++ }
}

# Get-Process throws for a missing process name; never let that abort the harness.
function VisibleWindows {
    @(Get-Process WindowsTerminal, conhost -ErrorAction SilentlyContinue |
      Where-Object { $_.MainWindowHandle -ne 0 } | ForEach-Object { $_.Id })
}

Check 'hidden launcher exists' (Test-Path $Vbs)

# 1) exit code survives the launcher, and no console window opens
$probe = Join-Path $env:TEMP ('hidden-probe-' + [guid]::NewGuid().ToString('N') + '.cmd')
Set-Content -Path $probe -Value "@echo off`r`nexit /b 3" -Encoding ascii
$before = VisibleWindows
$rc = (Start-Process wscript.exe -ArgumentList ('//B "{0}" "{1}"' -f $Vbs, $probe) -Wait -PassThru).ExitCode
$after = VisibleWindows
Remove-Item $probe -Force -ErrorAction SilentlyContinue
Check ("launcher preserves child exit code (got {0})" -f $rc) ($rc -eq 3)
Check 'launcher opens no visible window' ((@($after | Where-Object { $before -notcontains $_ })).Count -eq 0)

# 2) static wiring + one live tick per task
foreach ($name in $Tasks) {
    $task = Get-ScheduledTask -TaskName $name -ErrorAction SilentlyContinue
    if (-not $task) { Check ("{0}: task exists" -f $name) $false; continue }

    $action = $task.Actions[0]
    Check ("{0}: runs via wscript.exe" -f $name) ($action.Execute -eq 'wscript.exe')
    Check ("{0}: routes through hidden_run.vbs" -f $name) ($action.Arguments -match 'hidden_run\.vbs')
    Check ("{0}: still an interactive user task" -f $name) ($task.Principal.LogonType -eq 'Interactive')
    Check ("{0}: trigger interval present" -f $name) ([bool]$task.Triggers[0].Repetition.Interval)

    if ($task.State -eq 'Disabled') {
        Write-Output ("SKIP  {0}: task disabled, live tick skipped" -f $name)
        continue
    }

    $before = VisibleWindows
    schtasks /run /tn $name | Out-Null
    Start-Sleep -Seconds $SettleSeconds
    $new = @((VisibleWindows) | Where-Object { $before -notcontains $_ })
    Check ("{0}: live tick opens no window" -f $name) ($new.Count -eq 0)
}

Write-Output ("RESULT fail=" + $fail)
exit $fail
