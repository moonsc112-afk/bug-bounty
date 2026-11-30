# APK Report Template

Use one file per finding. Replace every `[...]`. Delete sections that do not apply.

---

# [Bug class] in [component] allows [actor] to [impact]

## Metadata

| Field | Value |
|---|---|
| Program | [program] |
| Asset | [package] |
| App version | [versionName, versionCode] |
| APK SHA-256 | [hash] |
| Signature SHA-256 | [cert hash] |
| Device / OS | [model, Android version, build] |
| Root / Frida | [No, per policy] |
| Test accounts | [Account A, Account B, marker] |
| Date | [YYYY-MM-DD] |
| Researcher | [name / handle] |

## Severity

- Program severity: [Low / Medium / High / Critical]
- CVSS 3.1: [score] `[vector]`
- Justification: [why this severity, not another]

## Summary

[Two to four sentences. What the component is, what the attacker can do, and the concrete impact. No "might" or "could" without proof.]

## Affected component

- Manifest entry: `[file:line]`
- Class: `[fully.qualified.ClassName]`
- Exported: [true / false]
- Permission: [none / permission name]
- Intent filter: [action, scheme, host, path]
- Entry point: [exported activity / receiver / provider / deep link]

## Root cause

[Code location and technical reason. Example: the exported activity accepts `ACTION_SEND` text from any app and forwards `EXTRA_TEXT` to the resolver without validating the scheme.]

```text
[code or smali excerpt, max 30 lines]
```

## Preconditions

- [ ] App installed on a non-root device.
- [ ] Attacker has a normal Android app with no special permission.
- [ ] Victim is logged in or opens a specific feature.
- [ ] No physical access required.
- [ ] No root, Frida, or Play Integrity bypass required.

## Steps to reproduce

1. Install APK [version] on [device].
2. Log in as account A and complete onboarding.
3. From the attacker app, send:

```bash
adb shell am start -a android.intent.action.SEND \
  -t text/plain \
  --es android.intent.extra.TEXT "[payload]" \
  -n [package]/[component]
```

4. Observe [screen / log / file / API call].
5. Repeat from account B to prove the account boundary.

## Evidence

- Screenshots: `[file].png`
- Log: `[file].log`
- PoC APK: `[file].apk`
- Video: `[file].mp4`
- Request/response: `[file].txt`

All evidence is redacted. No cookies, tokens, card numbers, national IDs, or real PII.

## Impact

- Data affected: [data class, example fields]
- User count: [estimate or "any user who opens the exported component"]
- Attacker capability: [read / modify / delete / impersonate / bypass payment]
- Limits: [victim interaction? specific app? network?]

## Fix recommendation

- [ ] Add `android:permission` or set `android:exported="false"`.
- [ ] Validate scheme and host before forwarding a URI.
- [ ] Use `getCallingPackage()` plus a signature check for internal components.
- [ ] Narrow `grantUriPermissions` and FileProvider paths.
- [ ] Enforce the check server-side, not only in the client.

## Alternative explanations considered

- [Alternative 1]: [why rejected, with file:line]
- [Alternative 2]: [why rejected, with file:line]

## Submission checklist

- [ ] Scope re-checked on the program page today.
- [ ] App version is the current in-scope build.
- [ ] Duplicate checked in disclosed reports and hacktivity.
- [ ] PoC rerun from a fresh install.
- [ ] Evidence redacted.
- [ ] Report in English.
- [ ] No em-dashes.
- [ ] KYC and payout method ready.

---

# Refutation Report

Use this when every lead is refuted. It is a valid deliverable, not a failure.

## Target

[Program, asset, version, hash]

## Surfaces reviewed

| Surface | Manifest | Verdict | Evidence |
|---|---|---|---|
| [component] | [file:line] | REFUTED | [file:line] |
| [component] | [file:line] | UNRESOLVED | [reason] |

## Why refuted

- [Component A]: [exported but `openFile` always throws, file:line]
- [Component B]: [starts an explicit in-app component, not an attacker intent]
- [Receiver C]: [only logs analytics, no state change]

## Remaining unresolved

- [Component D]: [needs a logged-in account and a server response]
- [Component E]: [needs the current app version, older build only]

## Next steps

1. [Obtain the current build.]
2. [Run the dynamic test with two accounts.]
3. [Test the server endpoint found in the client.]

---

# Evidence Rules

- File name: `YYYYMMDD-<target>-<surface>-<step>.<ext>`.
- Screenshots must show the app, version, and step, not only text.
- Never include cookies, Authorization headers, tokens, or real PII.
- For tokens, show the first four and last four characters only.
- Keep originals in `E:/audit/<target>/evidence/` and redacted copies in `evidence-redacted/`.
- Hash every evidence file with SHA-256 and record it in the report.
- Delete test-user data after the report is complete.
