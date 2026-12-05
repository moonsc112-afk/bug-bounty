# Manifest triage helper

Use this before reading smali. The helper is at `E:/audit/android-apk/apk_manifest_triage.py` on this host; reuse it instead of hand-parsing the binary manifest.

## Command

```bash
python E:/audit/android-apk/apk_manifest_triage.py <apk-or-dir-or-xml> \
  -o <target>/manifest-report.md \
  --json <target>/manifest-report.json
```

- APK input: tries `apkanalyzer manifest print` first, then falls back to `apktool d -f -s`.
- Decoded directory: reads `AndroidManifest.xml` and fills missing version/SDK values from `apktool.yml`.
- XML input: parses the manifest directly.
- `--no-signature` skips `apksigner`.

## What the report contains

- Package, versionName/code, min/target SDK, SHA-256, size, DEX files, ABI list.
- Signature DN and digests when `apksigner` is available.
- Application flags: `debuggable`, `allowBackup`, `usesCleartextTraffic`, `networkSecurityConfig`, `testOnly`, `sharedUserId`, `requestLegacyExternalStorage`.
- Requested permissions and custom permissions with decoded protection levels (`0x12` becomes `signature|privileged`).
- One table per component kind: activity, activity-alias, service, receiver, provider.
- Exported state, whether `android:exported` was explicit, permission, intent filters, deep links, provider authorities/grantUriPermissions/read/write permissions.
- Component summary and risk summary.

## Risk rules

| Severity | Condition |
|---|---|
| HIGH | exported service, receiver, or provider without `android:permission` |
| HIGH | exported provider with `grantUriPermissions=true` |
| HIGH | exported provider without read/write permission |
| HIGH | `android:debuggable=true` |
| MEDIUM | exported activity or activity-alias without permission |
| MEDIUM | exported component with a deep link |
| MEDIUM | `allowBackup=true`, `usesCleartextTraffic=true`, or `sharedUserId` |
| LOW | `android:exported` not explicit, empty `taskAffinity`, singleTask deep link, missing `networkSecurityConfig`, custom permission without signature protection |

A HIGH flag is a surface. It becomes a finding only when the checklist proves sensitive data access or a state change on a non-root device the program accepts.

## Tested inputs

- F-Droid APK: 36 components, 0 HIGH, 9 MEDIUM, 2 LOW. Good baseline for a real app.
- Synthetic manifest with exported service, receiver, provider, debuggable, backup, cleartext, and a deep link: 6 HIGH, 4 MEDIUM, 1 LOW. Confirms the HIGH paths.
- F-Droid decoded with `apktool d -f -s`: 36 components, metadata filled from `apktool.yml`.

## Pitfalls

- Resource references show as `@ref/0x...` because the helper does not resolve resources. That is expected. When the value matters, resolve it with `aapt2 dump resources app.apk > resources.txt`, then `grep -A2 "resource 0x7f..." resources.txt`; deep-link hosts and path patterns are on the line below the ID.
- The JSON `riskSummary` is counts and generic messages only; it does not name the component. To list the component behind each HIGH, iterate `parsed.components[<kind>]` and filter `risks` for `severity == HIGH`, not `riskSummary`.
- A decoded manifest can omit `<uses-sdk>` and version attributes; the `apktool.yml` fallback exists for this.
- Split APKs need the base plus each config split; analyze them separately or merge first.
- The helper does not read code. Use jadx/apktool for the actual sink trace.
- Do not submit a component just because it is exported. Check reachability, permission, and real impact first.
