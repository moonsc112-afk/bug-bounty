---
name: windows-sandbox-hiding
description: Use when hiding/detecting Windows sandboxes. Verify probes.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [windows, sandbox, sandboxie, anti-analysis, verification]
    related_skills: [installer-static-triage, evidence-hygiene]
---

# Windows Sandbox Detection and Hiding

Class rule: a process is "standalone" on Windows when it has no package identity and no AppContainer token. Sandbox hiding removes user-mode artifacts only. It never removes kernel or service artifacts.

## When to Use

Use when a Windows app must be detected as standalone instead of sandboxed, when checking whether a sandbox is still visible to an application, or when verifying sandbox-hiding changes with a reproducible probe. Covers packaged/AppContainer identity, Windows Sandbox VM indicators, and Sandboxie user-mode artifacts.

## Procedure

1. Classify the sandbox before changing anything.
   - Packaged/AppContainer: `GetCurrentPackageFullName` returns 15700 (`APPMODEL_ERROR_NO_PACKAGE`) and `TokenIsAppContainer` is FALSE for standalone. The token is fixed at process creation, so there is no in-process API to remove identity.
   - Windows Sandbox (WSB): a disposable Hyper-V VM. Indicators: `WDAGUtilityAccount`, `\\.\GLOBALROOT\device\vmsmb`, `CExecSvc.exe`, DNS suffix `mshome.net`, HKLM RunOnce wmic query, mountmgr timestamp. To appear standalone, run on the host. Spoofing VM artifacts is anti-analysis and brittle.
   - Sandboxie: user-mode DLL injection plus a driver. The token is already normal Win32, so identity checks already say standalone. Hiding means removing SbieDll.dll and worker-process artifacts.

2. Read the local installation before editing config.
   - Driver image path: `Get-CimInstance Win32_SystemDriver -Filter "Name='SbieDrv'" | Select-Object PathName`.
   - Config: `C:\Windows\Sandboxie.ini` is UTF-16 and its sections are box names.
   - Version: `(Get-Item <installdir>\SbieDll.dll).VersionInfo.ProductVersion`.

3. Baseline first. Run the same probe from the host and from inside the target box. Never report a hiding result without a baseline.
   - Host: `python scripts/sbie_detect.py --all`
   - In box: `Start.exe /box:<Box> /silent <python.exe> <probe.py> --all --out C:\Users\<user>\Desktop\sbie_check.txt`
   - Read output from `C:\Sandbox\<user>\<Box>\user\current\Desktop\sbie_check.txt`.

4. Install and configure hiding, scoped to one box.
   - Verify every downloaded DLL with SHA256 and `Get-AuthenticodeSignature`. Record both, and say explicitly when a binary is unsigned.
   - Copy plugin DLLs to a persistent path. Keep `sbiehide` in the filename so the plugin hides itself.
   - Use `SbieIni.exe` verbs `set` and `append`, then verify with `query`.
   - Typical keys: `HideSbieProcesses`, `HideNonSystemProcesses`, `HideOtherBoxes`, `InjectDll64`, `InjectDll`.
   - Back up the INI and write exact revert commands.

5. Re-run the probe inside the same box and compare counts. Report a before/after table with concrete numbers and the list of remaining signals.

6. State the limit: `SbieDrv` service, its registry `ImagePath`, `C:\Sandbox`, and `Sandboxie.ini` stay visible to user mode. Do not claim kernel-level anti-cheat evasion.

## Always-on rules

- Report before/after counts, not just a verdict. Concrete verification numbers are the expected deliverable.
- Classify each check as process-local or host-global. The hiding verdict uses only process-local signals.
- Scope config changes to one box unless asked otherwise, and give the command to apply them to other boxes.
- Provide revert commands and a backup path with every config change.
- Fetch GitHub release bytes with `curl -fL --http1.1` using the `browser_download_url` from `gh api` metadata.

## Pitfalls

- Use `SbieIni.exe query/set/append`, not `get`. The supported verbs are query, set, append, insert, delete, and `get` returns nothing.
- Build an `OBJECT_ATTRIBUTES` for `NtOpenDirectoryObject`. Passing a bare `UNICODE_STRING` makes every object-manager check fail silently.
- Advance `DIRECTORY_BASIC_INFORMATION` by 32 bytes on x64. Each entry holds two `UNICODE_STRING`s, so a 16-byte stride reads only half the names.
- Expect sandboxed writes to land in the box's virtual Desktop. `Start.exe` launches in the service session, so a real-Desktop path does not appear on the host.
- Prefer a Python ctypes probe over a C++ build unless a compiler is confirmed. `NtQueryInformationProcess` plus `ReadProcessMemory` can walk PEB `InLoadOrder`, `InMemoryOrder`, `InInitOrder`, and `HashLinks`, and `NtQueryVirtualMemory` can enumerate `MEM_IMAGE` mapped paths.
- Do not expect kernel artifacts to disappear from user mode. Filtering the `SbieDrv` service and its registry `ImagePath` requires a driver.
- `GetModuleHandleW` with `restype=HMODULE` returns `None` when the DLL is absent, not integer 0. Format it defensively.
- `GetCurrentPackageFullName` can fail to load straight from `appmodel.dll`; resolve the export from `kernel32.dll` first and fall back to the full appmodel path.
- `Start.exe /quiet` is not a supported modifier. Use `/silent`; `/wait` and `/hide_window` exist but do not guarantee stdout or status propagation.
- PowerShell provider paths need `HKLM:\` and `HKCU:\` for `Test-Path`; bare `HKLM\...` returns False even when `reg query` succeeds.

Support: `scripts/sbie_detect.py` (working ctypes probe), `references/sandboxie.md` (Sandboxie commands and config depth).