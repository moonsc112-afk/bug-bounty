# MSI custom-action triage

Use after `7z` extraction of a Windows MSI when the question is whether an elevated custom action can be hijacked, or when an installer is too opaque to read from strings alone.

## 1. Extract and inventory

```bash
7z l setup.msi > listing.txt
7z x setup.msi -o<dir> -y
```

MSI is a compound document. `7z x` expands the embedded CAB payload directly, so there is no inner `.cab` file left to extract. Do not retry the missing CAB path; move to the MSI tables.

## 2. Dump the tables

`WindowsInstaller.Installer` COM is read-only and does not run the installer.

```powershell
$msi = 'E:\path\setup.msi'
$installer = New-Object -ComObject WindowsInstaller.Installer
$db = $installer.GetType().InvokeMember('OpenDatabase','InvokeMethod',$null,$installer,@($msi,0))

function Dump-Table($db, $table, $out) {
  try {
    $view = $db.GetType().InvokeMember('OpenView','InvokeMethod',$null,$db,@("SELECT * FROM $table"))
    $view.GetType().InvokeMember('Execute','InvokeMethod',$null,$view,$null)
    $lines = New-Object System.Collections.Generic.List[string]
    while ($true) {
      $rec = $view.GetType().InvokeMember('Fetch','InvokeMethod',$null,$view,$null)
      if ($null -eq $rec) { break }
      $count = $rec.GetType().InvokeMember('FieldCount','GetProperty',$null,$rec,$null)
      $vals = @()
      for ($i = 1; $i -le $count; $i++) {
        try {
          $vals += [string]$rec.GetType().InvokeMember('StringData','GetProperty',$null,$rec,@($i))
        } catch {
          $vals += '<binary>'
        }
      }
      $lines.Add(($vals -join "`t"))
    }
    $lines | Set-Content -Path $out -Encoding UTF8
    Write-Host "OK $table $($lines.Count)"
  } catch {
    Write-Host "ERR $table $($_.Exception.Message)"
  }
}

Dump-Table $db 'Property'             'property.tsv'
Dump-Table $db 'CustomAction'         'customaction.tsv'
Dump-Table $db 'InstallExecuteSequence' 'installseq.tsv'
Dump-Table $db 'File'                 'file.tsv'
Dump-Table $db 'Component'            'component.tsv'
Dump-Table $db 'Directory'            'directory.tsv'
Dump-Table $db 'Registry'             'registry.tsv'
Dump-Table $db 'Shortcut'             'shortcut.tsv'
Dump-Table $db 'ServiceInstall'       'serviceinstall.tsv'
Dump-Table $db 'ServiceControl'       'servicecontrol.tsv'
```

Pitfalls:

- Use unquoted table names. `SELECT * FROM 'File'` reaches `OpenView` as a quoted identifier and returns a generic `OpenView,Sql` COM error; `SELECT * FROM File` works.
- Wrap each table in `try/catch`. One malformed or binary table can throw a COM exception and abort a script that dumps ten tables; continue with the remaining tables.
- `StringData` fails on binary columns. Catch and write `<binary>`; read the binary stream separately only if the bytes are the thing under test.
- `File` rows use `Component_` as the foreign key. Join through `Component` and `Directory` to resolve the real install path.

## 3. Read the important columns

| Table | Columns that matter |
|---|---|
| `Property` | `Property`, `Value` (ProductName, ProductVersion, Manufacturer, ALLUSERS, custom properties) |
| `CustomAction` | `Action`, `Type`, `Source`, `Target` |
| `InstallExecuteSequence` | `Action`, `Condition`, `Sequence` |
| `File` | `File`, `Component_`, `FileName`, `FileSize`, `Version`, `Attributes`, `Sequence` |
| `Directory` | `Directory`, `Directory_Parent`, `DefaultDir` |
| `Registry` | `Root`, `Key`, `Name`, `Value`, `Component_` |

Custom-action type quick map:

| Type | Meaning | Triage |
|---|---|---|
| `51` | Immediate property set | Read the value; it usually becomes `CustomActionData` for the deferred action |
| `3073` | DLL from `Binary`, deferred, no impersonate | Elevated install-service context; read the command line |
| `3137` | Managed or binary CA that runs a chained executable | Elevated; check the executable path and extraction directory |
| `7206` | VBScript or JScript, typically deferred | Elevated; inspect `Target` for file-system or shell use |

## 4. Patterns worth chasing

### Unqualified executable in an elevated deferred action

```text
QtExecPermissionCmdLineSet   51    "icacls.exe" "[INSTALLDIR]Launcher" /remove ...
QtExecSetPermissionCmdLineRun 3073  WixCA  CAQuietExec64
```

`CAQuietExec64` runs the command line through `CreateProcess`. If the command is not fully qualified and the current directory is user-writable, a planted `icacls.exe` can run elevated. The static table is the lead; the marker is the proof.

Verified negative: a WiX `CAQuietExec64` action calling `"icacls.exe"` resolved the real System32 `icacls.exe` while a marker `icacls.exe` sat in the MSI working directory. The elevated `msiexec` application directory wins over the current directory, so this class of unqualified `icacls.exe`/`ie4uinit.exe` action is not automatically hijackable. Close the lead when no marker appears.

### Executable written to a user-writable directory, then launched elevated

Look for `Set...Location` actions that set `[TempFolder]<name>.exe`, followed by a deferred CA that runs it. A chained MSI extracted to a predictable temp path is a TOCTOU candidate. Check whether the extracted MSI is hash or signature verified before execution.

### Elevated ACL grant plus helper copy plus uninstall execution

A stronger chain appears when an elevated `icacls` action grants `BUILTIN\Users` Full Control on a vendor ProgramData directory, then a signed helper is copied into that directory and later executed during uninstall. Trace all four steps:

- The ACL grant, for example `QtExecPermissionAppDataCmdLineRun` with `/grant "BUILTIN\Users":(OI)(CI)F` on `C:\ProgramData\<vendor>`.
- The copy into that directory, for example `MoveChainerToProgramData` with `DestFolder=[CommonAppDataFolder]<vendor>\...` at sequence 4001/4002.
- The uninstall move to a user-writable temp path, for example `MoveChainerToTemp` with `SourceFolder=[CommonAppDataFolder]<vendor>\...` and `DestFolder=[TempFolder]` at sequence 3494/3495.
- The elevated execution, for example `UninstallAllApps` type 3137 targeting `TriggerLauncherUninstall` at sequence 3499, with `INSTALL_CHAINER_LOCATION=[TempFolder]<name>.exe`.

A standard user can replace the helper between install and uninstall. When an administrator uninstalls, the replaced helper runs at High Mandatory Level. Confirm with the marker and `whoami /groups`; the marker will show `High Mandatory Level` and a successful write to `C:\Windows\System32`. Treat a 1603 uninstall exit as non-fatal to the proof: the helper executes before the rollback path, so correlate the marker timestamp with the log.

### Script CA with file-system or shell access

`7206` VBScript/JScript actions can use `Scripting.FileSystemObject` or `WScript.Shell`. Read the `Target`, identify the path or command it controls, and ask whether any part is user-controlled.

### Protocol handler

Registry entries under `Software\Classes\<scheme>\shell\open\command` should quote the executable path. An unquoted `[INSTALLDIR]app.exe` is the old command-injection pattern; a quoted `"[INSTALLDIR]app.exe" %1` is the fixed pattern, but still check the app's argument parsing.

## 5. Marker validation

Build a marker-only executable. It must not perform privileged actions; it only records context.

```csharp
using System;
using System.Diagnostics;
using System.IO;

class Program {
  static void Main(string[] args) {
    string exe = "unknown";
    try { exe = Process.GetCurrentProcess().MainModule.FileName; } catch {}
    string msg =
      "marker=installer-ca" + Environment.NewLine +
      "user=" + Environment.UserName + Environment.NewLine +
      "domain=" + Environment.UserDomainName + Environment.NewLine +
      "processPath=" + exe + Environment.NewLine +
      "commandLine=" + Environment.CommandLine + Environment.NewLine +
      "cwd=" + Environment.CurrentDirectory + Environment.NewLine +
      "when=" + DateTime.UtcNow.ToString("o") + Environment.NewLine;
    TryWrite(@"C:\Windows\Temp\installer-ca-marker.txt", msg);
    TryWrite(@"C:\Users\Public\installer-ca-marker.txt", msg);
    TryWrite(Path.Combine(Path.GetTempPath(), "installer-ca-marker.txt"), msg);
  }
  static void TryWrite(string path, string msg) {
    try { File.WriteAllText(path, msg); } catch {}
  }
}
```

Compile with the in-box .NET Framework compiler:

```powershell
& 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /target:exe /out:'E:\path\icacls.exe' 'E:\path\marker.cs'
```

`user=` alone does not distinguish an elevated same-user token from a standard user. Add `WindowsIdentity.GetCurrent().Name`, `IsSystem`, and a `whoami.exe /groups` capture to the marker; a `High Mandatory Level` line plus a successful `C:\Windows\System32\<marker>.txt` write proves elevation. A marker that writes only to `C:\Users\Public` proves execution, not privilege.

Run only in a disposable Windows VM:

```powershell
$msi = 'C:\Users\testuser\Downloads\poc\setup.msi'
$log = 'C:\Users\testuser\Downloads\poc\install.log'
Start-Process msiexec.exe `
  -ArgumentList "/i `"$msi`" /qn /norestart /l*v `"$log`"" `
  -WorkingDirectory (Split-Path $msi) -Verb RunAs -Wait
```

Place the marker binary in the MSI folder and in any other writable directory the custom action might search. After the run:

- A marker with `user=SYSTEM` or an elevated account, `processPath` pointing at the planted binary, and a `commandLine` matching the MSI action confirms the hijack in that context.
- No marker means the search order found the real System32 binary. Close the lead; do not report the static table as a finding.
- The GitHub Actions `windows-latest` runner is an administrator. It can prove the custom action executed the planted binary, but it does not prove the standard-user UAC path. Confirm that in a VM.

MSI logs are UTF-16LE (start with `\xff\xfe`). Plain `grep`/`strings` sees NUL bytes and reports zero matches; parse with `open(log, encoding='utf-16le')` or PowerShell `Select-String`. Search for `CustomActionSchedule`, `CAQuietExec64`, `INSTALL_CHAINER_LOCATION`, and the marker timestamp.

## 6. PowerShell from git-bash

Native Windows programs do not understand MSYS paths. Pass `E:\path\file.ps1` or `E:/path/file.ps1`, never `/tmp/file.ps1` or a bare relative path, to `powershell.exe`, `csc.exe`, `msiexec.exe` and `git`.

- `powershell.exe -File /tmp/parse.ps1` fails with "The argument '/tmp/parse.ps1' does not exist". Write the script under the audit tree and pass its Windows path.
- A `csc.exe` invocation with `l1_poc/source.cs` can resolve the source one directory up and fail with `CS1504`. Pass the absolute Windows path.
- In a double-quoted PowerShell string, `"$p: ..."` is a parser error because `$p:` looks like a drive-qualified variable. Use `"${p}: ..."`.
- A validation script that calls `Read-Host` cannot be answered from a non-interactive background process. Add a `-Force` switch for the run, and keep the interactive confirmation for manual runs.
- `Get-AuthenticodeSignature` should be run from a single-quoted bash string so bash does not expand `$s`.

## 7. Honesty gate

A custom-action table proves what the installer is configured to do. It does not prove that a user-controlled directory reaches the search order, that the process runs elevated, or that the current directory is writable in the real install flow. Those are dynamic facts.

Do not submit a static-only LPE. Either produce the marker and the log, or record the lead as untested and keep it out of the report.
