---
name: installer-static-triage
description: "Use before running installers: hash, sign, MSI, NSIS, PKG."
version: 1.2.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Security, ReverseEngineering, BugBounty]
---

# Installer static triage

## When to Use

Use when a target ships a desktop installer and you need evidence before executing it, or when a bug-bounty target has no public source repo but a downloadable binary exists.

## Verify before running

- Download to a large drive, not C:. Recompute SHA256 and compare with the vendor header or published checksum.
- On Windows, verify Authenticode with the single-quoted command in **Authenticode on Windows** below, so bash does not expand `$s`.
- Treat a valid signature as proof of signer identity, not permission to trust the code.
- If you run the extracted runtime for a controlled primitive test, record it as a separate dynamic test. Do not describe it as installer execution, and restore the original payload afterward.

## Extract without executing

- Identify the format with `file installer.exe`. Nullsoft Installer and Squirrel.Windows are common.
- Use full `7z`, not `7zr`. `7zr` only handles `.7z` and reports `Errors: 1` on NSIS and PE resource archives. If 7-Zip is missing: `winget install --id 7zip.7zip -e --accept-source-agreements --accept-package-agreements --disable-interactivity`.
- Inventory with `7z l installer.exe > listing.txt`.
- NSIS: `7z x installer.exe -o<dir> -y`, then extract only the files you need.
- Electron NSIS: the outer extract often yields only `$PLUGINSDIR/app-64.7z` and `$R0/Uninstall ....exe`. List and extract that inner archive, then locate `resources/app.asar`. The outer `7z l` can show a single `[0]` stream even when the inner archive holds hundreds of files; do not conclude the installer is empty or unextractable.
- Squirrel.Windows: `7z l` can show only the PE header because the payload sits in a resource. `7z x` extracts `.rsrc\DATA\<n>` to `*.nupkg`, `Update.exe`, `RELEASES`, and an icon. Then `7z l app.nupkg` lists `lib/net45/resources/app.asar`; extract it with `7z e app.nupkg "lib/net45/resources/app.asar" -o<dir> -y`, and unpack with `npx --yes @electron/asar extract app.asar app`.
- macOS `.pkg`: follow `references/macos-pkg-extraction.md`. A `.pkg` is a XAR archive, the `Payload` can be a nested XAR or a gzip cpio, and the leaf usually contains `Applications/<name>.app/Contents/Resources/app.asar`.
- Bundled JS is often minified but keeps string constants. Grep for gate names, env vars, policy keys, and consent fields.

## MSI installers

MSI is a compound document, not a PE. `7z x setup.msi -o<dir>` expands the embedded CAB contents directly, so there is no inner `.cab` left to extract; do not spend a step looking for it. Read metadata from the MSI tables with `WindowsInstaller.Installer` COM instead of strings, because strings miss conditions, sequence and privileges. Full table dump, type semantics and marker-payload recipe: `references/msi-custom-action-triage.md`.

Prioritize custom actions that run elevated:

- Type 3073: DLL from `Binary`, deferred, no impersonate. This is the install-service context; read its command line and condition.
- Type 51: immediate property set; the value usually becomes the deferred action's `CustomActionData`.
- Type 7206: VBScript or JScript, often elevated.
- Type 3137: managed or binary custom action that runs a chained executable.

A command that is not fully qualified (`icacls.exe`, `rundll32.exe`, `cmd.exe`, `powershell.exe`) inside an elevated deferred action is a search-order LPE candidate, not a finding. Prove it with a marker executable that records `user`, `processPath`, `commandLine` and `cwd`; a static table cannot tell you whether `CreateProcess` resolves the real System32 binary first. Same rule for an executable written to `[TempFolder]` and then launched elevated: chained-MSI TOCTOU is a hypothesis until a marker runs. Verified for WiX `CAQuietExec64`: an unqualified `icacls.exe` resolved to the real System32 `icacls.exe` even with a marker in the MSI working directory, because the elevated `msiexec` application directory wins over the current directory. Close that lead when the marker is absent. A non-zero `msiexec` exit code does not invalidate a marker: the custom action can execute before rollback, so correlate the marker timestamp with the log.

Run the marker only in a disposable Windows VM or a cloud `windows-latest` runner. A Linux sandbox cannot execute the MSI. If no marker appears, the search order found the real binary: close the lead instead of reporting it.

In the `Registry` table, check protocol handlers under `...\shell\open\command`. A quoted `"[INSTALLDIR]app.exe" %1` is the fixed pattern; an unquoted executable path is the old command-injection class.

## Authenticode on Windows

Use a single-quoted PowerShell command so bash does not expand `$s` to an empty string:

```bash
powershell.exe -NoProfile -Command '$s = Get-AuthenticodeSignature -FilePath "E:\path\setup.exe"; $s.Status; $s.SignerCertificate | Select-Object Subject,Issuer,NotBefore,NotAfter,Thumbprint | Format-List'
```

A valid signature proves signer identity, not that the code is safe.

## Electron update channel

Read `resources/app-update.yml` before trusting an Electron app's update path. When `publisherName` is absent, `electron-updater` skips Authenticode verification of downloaded updates (`NsisUpdater.js` only calls the verifier if the field exists), so trust collapses to HTTPS plus the SHA-512 in `latest.yml` from the same origin. An unsigned app with a generic or GitHub feed has no pinned publisher identity even when the installer hash matches the vendor manifest. Check both: hash match proves transit integrity, not signer authenticity.

## Keep claims honest

- A documentation sentence is a hypothesis until the bundle or a live test confirms it.
- If code disproves the hypothesis, retract in the same pass: mark every draft, payload, and runbook that carried it as RETRACTED, and append the disproving observation to the findings file.
- Before reporting an installer ACL or chained-helper LPE, search the vendor's CVE/advisory history and the program's duplicate policy. A current build that still applies the same ACL may be a regression, but programs often treat reports addressed by the same mitigation as duplicates; state the relationship explicitly and let the triager decide.
- Do not leave stale draft text that could be submitted by accident.

## Record

- Keep the exact command, hash, signer subject, cert dates, and file paths in a verification file.
- State explicitly that the installer was not run. If you ran the extracted runtime for a controlled test, record that separately and restore the payload.
