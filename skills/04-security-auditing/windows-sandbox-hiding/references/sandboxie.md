# Sandboxie reference

## Discovery commands

```powershell
Get-CimInstance Win32_SystemDriver -Filter "Name='SbieDrv'" | Select-Object Name,State,PathName
(Get-Item 'E:\game\Sandboxie-Plus\SbieDll.dll').VersionInfo.ProductVersion
reg query "HKLM\SYSTEM\CurrentControlSet\Services\SbieDrv" /v ImagePath
```

`C:\Windows\Sandboxie.ini` is UTF-16 LE. `[GlobalSettings] DefaultBox=<name>` picks the default box. Each `[BoxName]` section is a sandbox.

## Detection signals and what hides them

| Signal | Detection method | Countermeasure |
|---|---|---|
| `SbieDll.dll` in PEB loader lists | walk `InLoadOrder`, `InMemoryOrder`, `InInitOrder`, `HashLinks` | injected hiding plugin that unlinks from PEB lists |
| `SbieDll.dll` handle | `GetModuleHandleW("SbieDll.dll")` | same plugin hooks the lookup |
| mapped image path | `NtQueryVirtualMemory(MemoryMappedFilenameInformation)` over `MEM_IMAGE` regions | same plugin filters mapped-path queries |
| `Sandboxie_SingleInstanceMutex_Control`, `SBIE_BOXED_ServiceInitComplete_Mutex1` | `CreateMutexW` then check `ERROR_ALREADY_EXISTS` | plugin hooks mutant create/open |
| `SbieSvc.exe`, `SandboxieRpcSs.exe`, `SandMan.exe` | `CreateToolhelp32Snapshot` or `NtQuerySystemInformation` | `HideSbieProcesses=y` |
| host processes | process enumeration | `HideNonSystemProcesses=y`, `HideHostProcess=<name>` |
| `C:\Sandbox`, `Sandboxie.ini` | filesystem checks | not hideable from user mode |
| `SbieDrv` service and registry `ImagePath` | service/registry queries | not hideable from user mode |
| MAC, disk serial, SMBIOS, MachineGuid | device and registry queries | `HideNetworkAdapterMAC`, `HideDiskSerialNumber`, `HideFirmwareInfo`, `RandomRegUID` |

## Config edits without admin

`SbieIni.exe` talks to the SbieSvc service, which writes the INI, so no elevated shell is needed. Verbs are `query`, `set`, `append`, `insert`, `delete`. Verify with `query` after every edit.

```bat
SbieIni.exe query <Box> <Setting>
SbieIni.exe set <Box> HideSbieProcesses y
SbieIni.exe set <Box> HideNonSystemProcesses y
SbieIni.exe set <Box> HideOtherBoxes y
SbieIni.exe append <Box> InjectDll64 <path>\sbiehide.x64.dll
SbieIni.exe append <Box> InjectDll <path>\sbiehide.x86.dll
```

Revert by setting each injected/hide key to `""` with `set`, or restore the backed-up INI when admin is available.

## Running a probe inside a box

```bat
Start.exe /box:<Box> /silent <python.exe> <probe.py> --all --out C:\Users\<user>\Desktop\sbie_check.txt
```

`Start.exe` is a Win32 app, so the parent shell does not capture child stdout. Have the probe write a file. That file appears at `C:\Sandbox\<user>\<Box>\user\current\Desktop\sbie_check.txt` even when `RecoverFolder=%Desktop%` is configured. Use `/silent`, `/wait`, `/hide_window` only when needed and verify the intended outcome instead of trusting the launcher exit code.

## Plugin notes

Use the release assets from `0bbedCode/SbieHideEx`, or a current equivalent. The plugin hides itself only when its own filename contains the string `sbiehide`, so rename copies accordingly. The TLS-time Ex path is x64 only. Kernel-level detection cannot be defeated by a user-mode plugin. Check hashes and Authenticode status before enabling injection, and record the result in the report.

## Residual kernel artifacts and realistic options

After a successful user-mode hide, three signals normally remain: `C:\Sandbox`, `C:\Windows\Sandboxie.ini`, and the `SbieDrv` service `ImagePath` under `HKLM\SYSTEM\CurrentControlSet\Services\SbieDrv`. All three are host-global, not process-local.

- Relocating `FileRootPath` and moving the INI out of `C:\Windows` removes those two paths from a naive path check, but needs admin, breaks existing box contents, and any target that enumerates volumes or queries the service still sees Sandboxie. Treat it as cosmetic, not real hiding.
- Kernel-level hiding would need a signed driver: `CmRegisterCallback` to filter the service key, a minifilter for the sandbox root, and filtering of service-enumeration APIs. This requires an EV signing certificate or test-signing with DSE off, risks PatchGuard, and conflicts with `SbieDrv`. Do not claim this is achievable from user mode.
- Practical choice: if the target performs kernel or service checks, run it on a clean machine or VM without Sandboxie installed, or run it natively. If it only uses common user-mode checks, the plugin-based after-state already passes.

Record which of the three residual signals matter for the specific target before doing any host-wide change.
