---
name: android-app-security-review
description: "Use when auditing an Android APK for security bugs."
version: 1.4.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [BugBounty, Android, ReverseEngineering, Mobile]
    related_skills: [web-api-bounty-hunt, systematic-debugging, grounded-citations]
---

# Android APK Security Review

Turn an APK plus any accompanying analysis report into confirmed, evidence-backed findings or a clean refutation. Treat the report as a lead list, never as evidence: verify every claim in the shipped bytecode before repeating it.

## When to use

Security review of a native or hybrid Android app: exported components, WebViews and JS bridges, deep links, OAuth redirect handlers, native libraries, protocol parsers. Route chain targets to evm-bounty-source-audit / solana-* and web/API targets to web-api-bounty-hunt.

### Flutter / Dart AOT apps

If the APK contains `lib/<abi>/libapp.so` and `assets/flutter_assets/`, the Dart logic is AOT-compiled and jadx only sees the Android shell. Recover it with Blutter using the exact Dart version and ABI. The build, request-schema recovery, and pitfalls are in `references/flutter-blutter.md`.

## Always-on rules

- Work in E:\audit\<target>\ on this host and keep extracted smali, libraries and notes off C:. Deliver the final report in Indonesian, no em-dashes, with file:line evidence for every claim.
- The durable workspace artifacts live in `E:/audit/android-apk`: `APK-REVIEW-CHECKLIST.md`, `APK-REPORT-TEMPLATE.md`, `PROGRAM-SHORTLIST.md`, `TOOLCHAIN-STATUS.md`, `env.sh`, `apk_manifest_triage.py`, `adb_component_runner.py`, `static_pattern_scanner.py`, and their READMEs. Reuse them before rebuilding a workflow; they encode the current host paths and program gates.
- Open a notes file with the first command and keep three sections: CONFIRMED, REFUTED, UNRESOLVED. Write the evidence line when you decide, not at the end.
- A finding needs a reachable path AND a broken check. `android:exported=true`, a missing permission tag, or an inconsistency inside an analysis report are observations, not findings.
- When every lead is refuted, deliver that result plainly. Continued pressure to keep going until a bug is found does not turn an observation into a finding; a defect inside the supplied report (internal contradictions) is a valid final answer when backed by the refuting file:line evidence.
- Lead every user-facing update with the verdict in one or two lines (CONFIRMED, REFUTED, UNRESOLVED). Do not narrate tool state, retries, or analysis chronology. When nothing is confirmed, say so in the first sentence and name the single remaining path.
- When dynamic proof needs a device and none is attached, write the ADB intent script and a minimal third-party caller app, then state plainly that they were not run. Never present an unexecuted PoC or an invented log as evidence; keep the path UNRESOLVED.
- An exported receiver that reads a `Parcelable` extra is a third-party surface even when the class is app-internal. A caller app can redefine the same FQCN with the same Parcel field order; the target's classloader loads its own class but parses the attacker's field values. `am broadcast --es` only sends String extras and cannot close this path. Build the helper APK and observe the downstream effect.
- `dumpsys activity broadcasts` showing `extras: Bundle[{STRIPPED=1}]` is dumpsys redaction, not proof the receiver dropped the extras. Confirm delivery by the receiver's effect: `START u0` with the attacker URI, an activity launch, or a server request.
- A receiver that starts an activity from its own process can bypass Android's background-activity-start limits when the target holds `SYSTEM_ALERT_WINDOW`; logcat shows `BAL_ALLOW_SAW_PERMISSION`. Read that marker before rating the launch as not reachable.
- Before reporting a forged-Parcelable launch, check the program's impact bar: when only a deep-link screen opens, it is usually Medium/Low or excluded as clickjacking/content spoofing without significant impact; DoS and crashes from malformed intents to exported components are commonly out of scope outright. Escalate only with a sensitive read, a state change, or a WebView load that proves data exposure.
- Before claiming a platform-service permission bypass, check whether the framework base class already enforces it. Fetch the AOSP source instead of relying on memory: `curl -sS 'https://android.googlesource.com/platform/frameworks/base/+/refs/heads/main/core/java/<package>/<Class>.java?format=TEXT' | base64 -d`.
- Follow exception handlers to their return value. A signature check that throws into a catch returning null is not a data leak; a catch that continues and returns data is.
- Use the ripgrep-backed search_files tool with `file_glob: '*.smali'` scoped to the decompile directory. A recursive grep over the entire smali tree of a large app can exceed the foreground timeout. The same applies to recursive `du` over 20k+ decoded files; use the scanner or a narrow path.
- On an APK above roughly 100 MB or 10+ DEX, `apkanalyzer dex packages` can exceed the 600s foreground limit and is not the way to locate a class. Extract `classes*.dex`, grep for the class descriptor, find the defining DEX with `dexdump -f`, then decompile that one class with `jadx --single-class`. Never start a full local decompile of a 20-DEX app just to read one entry point; see `references/static-dynamic-triage.md`.
- Resolve manifest `@ref/0x...` values with `aapt2 dump resources app.apk > resources.txt`, then grep the resource ID with context. Do not guess deep-link hosts or path patterns from resource names; the actual string is one line below the ID.
- `.bat` tools (`sdkmanager`, `avdmanager`, `jadx`) are not command-lookup executable in git-bash even when their directory is on PATH; call them through `cmd /c` or the functions in `E:/audit/android-apk/env.sh`. `.exe` tools (`adb`, `emulator`, `java`) work through PATH.
- `apktool d -s` skips smali decoding. Omit `-s` when the next step is smali scanning or smali evidence.
- `am start -W` returning `Status: ok` only means the intent resolved. Read the `Activity:` line: a deep link can land in Chrome or the permission controller instead of the target app.
- A scanner `HIGH` is a surface, not a finding. Confirm the smali argument value: `setAllowFileAccess(Z)` is flagged for both `0x1` and `0x0`. Check whether the broadcast is a protected system action: `MY_PACKAGE_REPLACED` and `DOWNLOAD_COMPLETE` cannot be sent by a third-party app. Read exported SDK providers before flagging them: `FacebookContentProvider` is often a stub whose `openFile` throws.
- A signer DN of `CN=Android, OU=Android, O=Google Inc.` with RSA 4096 and a valid SourceStamp is Google Play App Signing, not the AOSP testkey. Read the key size and the SourceStamp result before claiming a testkey, because a testkey claim changes the risk of every signature-level permission.
- An exported provider flagged HIGH for a missing `android:permission` can still be protected by custom `readPermission`/`writePermission`; read their `protectionLevel` in the merged manifest. Signature-level permissions restrict the provider to same-signature apps, which is intended vendor-family sharing, not a third-party exposure.
- Manifest entry classes can live in any `smali_classesN` tree, not just `smali/`. Search the whole decoded tree for the manifest class name before concluding the class is missing or obfuscated away.
- A WebView deep-link lead is UNRESOLVED until a controlled page proves both that the URL loaded and that the bridge is exposed. A single non-reproducible fetch, without a server log and bridge probe, is not evidence.
- A deep link can carry a nested URL parameter that the dispatcher never sanitizes. Hook the dispatcher, the sanitisation gate, and `WebView.loadUrl` (for example `jmn`, `DeepLinkActivity.rA`, `WebView.loadUrl`), then log the URI actually passed. Sanitizing the outer `grab://open?...` URI does not prove the nested `url=` value is checked.
- Copy `probe.log` into the evidence folder before clearing it or restarting the server. A fetch seen only in the terminal or browser is not evidence; the saved JSONL is.
- Verify the APK is the current in-scope build before dynamic work: package, `versionName`, and signer SHA-256. A flow that only reproduces on an older build is a lead, not a finding; if the latest build is unavailable, keep it UNRESOLVED.
- Deep-link routing is state-dependent. Test warm after login, cold after `am force-stop`, and fresh after `pm clear` plus login; one state is not enough to confirm or refute.
- Enumerate bridge methods before calling any. The bundled probe reports own and prototype names, arity, and read-only versus write-like candidates; never call a write-like method during recon. A bridge object alone is not impact; show a read-only data access or a state change.
- Pass native paths (E:/..., C:/...) to native Windows programs (java, apktool, javac, git); MSYS /c/... paths are not translated for them. `javac -d /e/...` can exit 0 while writing class files outside the intended directory, so verify the expected output file exists.
- For native `.so` leads, follow `references/native-library-analysis.md`: map report RVAs to decompiler addresses through PT_LOAD headers, and force-create functions auto-analysis missed before quoting decompiled code.
- Delegate independent attack surfaces in parallel, but verify every subagent claim against the actual file before reporting it. A subagent summary is a self-report, not evidence.

## Program gate before dynamic work

- Read the mobile out-of-scope list before installing the APK. Many programs exclude findings that only reproduce on a rooted or modified device, or with Frida. Grab, PayPal, and Google Mobile VRP all reject root-only PoCs; use root for recon and reproduce the final PoC on a non-root device or with a method the program explicitly allows.
- Some mobile programs accept static analysis only for app scopes. If the program says static-only, a dynamic finding is ineligible regardless of impact; do not build a dynamic test plan as the submission path. Use dynamic runs only to understand the app, or move to a program that accepts dynamic evidence.
- Do not assume a Google-wide APK bounty exists: the Google Play Security Reward Program was wound down, so third-party APK bounties are company-specific. First-party Google apps are covered by Google Mobile VRP; Android platform and device work is Android & Devices VRP.
- Program selection and payout comparison: `references/android-bounty-programs.md`. A practical order is Meesho for workflow, Grab for a first real payout, PayPal for a higher average, and Google Mobile VRP as a stretch goal.
- `android:exported=true` or a missing permission is a surface, not a finding. The PoC must show sensitive data access or a state change on a non-root device, unless the program explicitly allows root.
- Confirm a current build is actually obtainable before committing to the target. An APKPure search/app page can return 200 while the download page is 410 and has no `data-dt-apkid`; major fintech apps are frequently absent there. Fall back to a manual APKMirror download or a Play Store pull, and do not start dynamic planning until the APK is on disk. A 4-arch `.apkm` bundle is the reliable source for x86_64 coverage; Cloudflare blocks scripted fetch, so have the operator download it and verify the extracted split MD5 against the page.
- Check the split ABIs before promising an emulator run. A base APK with no `lib/` plus an arm64-only config split cannot install on an x86_64 AVD: `adb install-multiple` fails `INSTALL_FAILED_MISSING_SPLIT`, and installing the base alone also fails because the ABI split is required. List `lib/` in the base and in every split first; an x86_64 split may exist only in an older APKMirror bundle, which limits dynamic proof to that older build.
- When a 4-arch `.apkm` is available, install `base + split_config.x86_64 + the device density split + language`. A 420 dpi AVD needs `xxhdpi`, and omitting the density split fails `INSTALL_FAILED_MISSING_SPLIT` even with the ABI split present. After any `Success`, verify with `adb shell pm path <pkg>`: installing an arm64 split on an x86_64 AVD can also report Success and still launch `MainActivity`, so the app looks alive while every deep-link result is meaningless.
- Treat a "System UI isn't responding" dialog as an invalid run, not evidence. A 100 MB-class Hermes app on a software-rendered AVD can ANR before the JS router handles the intent, so screenshots prove nothing. Re-run on a physical arm64 device or keep the lead UNRESOLVED.

## Procedure

1. **Establish identity** — `sha256sum app.apk`, `unzip -l app.apk | grep -E 'classes.*dex|lib/arm64-v8a'`. Compare counts and hash with the report before trusting its claims. Extract PDF report text to a greppable file with pypdf (`PdfReader(...).pages`, join with page markers).
2. **Decompile** — `java -jar E:/tools/apktool/apktool.jar d -f -o E:/audit/<t>/apktool E:/audit/<t>/app.apk > E:/audit/<t>/apktool.log 2>&1`, run in background and poll the log. Output gives smali*/, decoded AndroidManifest.xml, assets/ and native libs.
3. **Manifest triage** — run `python E:/audit/android-apk/apk_manifest_triage.py <apk-or-dir> -o <target>/manifest-report.md --json <target>/manifest-report.json` for the baseline, then read the report. It uses `apkanalyzer manifest print` first, falls back to apktool, and accepts an APK, an apktool directory, or an XML manifest. Verify each exported activity, service, receiver and provider by hand; a `HIGH` flag is still a surface, not a finding. See `references/manifest-triage.md`.
4. **Verify each lead in smali** — open the named class; trace branch ordering (early returns before validation?), all entry points and callers, and the real enforcement helper rather than its obfuscated name.
5. **Cross-component checks** — WebViewClient navigation hooks, addJavascriptInterface persistence, intent redirection, PendingIntent flags, URI parser differentials, parent-domain handling in blocklists, and OAuth callback result injection (`singleTask` plus the `getCallingPackage` gate; an `ActivityResult` cannot be forged by a third party).
6. **Ground platform behavior** — fetch the AOSP base-class source for any exported framework service before calling it a permission bypass.
6a. **Native libraries** — for ARM64 `.so` leads use `references/native-library-analysis.md`: headless Ghidra with a Java post-script, address mapping first, decompiled code written to a file, and no finding claimed without a caller trace.
7. **Write up** — one root cause per finding, concrete impact, reproduction steps, file:line evidence, and an explicit refutation of the strongest alternative explanation. Record refutations as carefully as findings. Put the final report in a NEW file. `write_file` refuses to overwrite a file that was last read with offset/limit pagination or patched earlier in the session; when that happens, `patch` the exact block instead of re-reading a large PoC source. End a blocked or partial report with a short numbered menu of next steps; the user picks an item and expects it carried to completion.

## Triage automation

Run these in order before manual review; each is triage, not a finding.

1. Manifest baseline: `python E:/audit/android-apk/apk_manifest_triage.py <apk-or-dir> -o <target>/manifest.md --json <target>/manifest.json`.
2. Static patterns: `python E:/audit/android-apk/static_pattern_scanner.py <apk> -o <target>/static.md --json <target>/static.json`. Use `--mode smali` for obfuscated or very large APKs.
3. Dynamic surfaces: `python E:/audit/android-apk/adb_component_runner.py <apk>` for a dry-run, then `--run --only activity --component <name> --max-components 1` after checking the program's root/Frida gate.
4. WebView probe: run the bundled `scripts/webview_bridge_probe.py`, expose it with `cloudflared tunnel --url http://localhost:8000`, and launch the deep link with a unique nonce. The probe page enumerates own and prototype properties, function arity, and read-only/write candidates, and posts the result to `/collect` without calling any bridge method. Pipe `probe.log` through `scripts/summarize_probe_log.py` for a bridge table.

See `references/static-dynamic-triage.md` for commands, the WebView deep-link probe matrix, the third-party Parcelable caller-app recipe, APK acquisition and signature verification, noise control, status interpretation, and Windows invocation pitfalls.

## Tool setup note

If rea `inspect_android_package` reports a missing REA_JADX_MCP_JAR at ~/.local/share/rea/android/, copy the bundled jar from E:\tools\rea-data\android\ into the directory the error names, then retry. Fix setup state; never record a "rea does not work" rule.

### Local Android tooling (verified)

- SDK at `E:/Android/Sdk`: platform-tools 37.0.3, emulator 37.3.10, platform android-35, build-tools 35.0.0, system image android-35 google_apis x86_64. AVD `pixel_api35` at `E:/Android/avd` boots Android 15 headless.
- apktool at `E:/tools/apktool/apktool.jar`; jadx at `E:/tools/jadx`; JDK 17 at `E:/Android/jdk-17.0.20.1+1`; JDK 21 on PATH; REA jadx jar at `E:/tools/rea-data/android/`.
- Frida 17.28.1 client and matching frida-server x86_64; objection 1.12.5; mitmproxy 12.3.1; apkid 3.2.0; apkleaks 2.6.3; frida-dexdump 2.0.1; apk-mitm in the npm global prefix (`npm prefix -g`, here `E:/usr/local`).
- Install SDK and AVDs on E:, not C:. C: is small; E: holds the toolchain.
- `adb root` works on the Google APIs image; `adb remount` fails with "Device must be bootloader unlocked". Do not depend on remount for a system CA. Use `apk-mitm` to patch the APK, Frida to bypass pinning, or a user CA when the app trusts one.
- Frida client and frida-server versions must match. Start the server as root with `adb shell "setsid /data/local/tmp/frida-server >/dev/null 2>&1 &"`, then confirm with `frida-ps -U`.
- Android Studio is optional; the command-line tools plus an AVD are enough for this workflow.
- Exact setup and verification commands: `references/windows-toolchain.md`.

See `references/android-smali-recipes.md` for concrete verification recipes (WebView policy, source-tree and smali JS bridges, exported services, signature checks, blocklists, OAuth callback reachability, approval receivers).
See `references/native-library-analysis.md` for the ARM64 ELF workflow (Ghidra headless, Java post-scripts, RVA mapping, envelope-parser checks).
See `references/manifest-triage.md` for the manifest helper, risk rules, and tested inputs.
See `scripts/webview_bridge_probe.py` for the reusable JS-bridge enumerator used by the WebView deep-link probe.
See `scripts/summarize_probe_log.py` for turning `probe.log` into a bridge table with read-only and write-like candidates.
See `references/static-dynamic-triage.md` for the static scanner, ADB component runner, guided T1-T3 probe order, APK acquisition, and Windows invocation pitfalls.
See `references/android-bounty-programs.md` for the APK program shortlist, payout ranges, and root/Frida/static-only gates.
See `references/rn-hermes-deeplink-map.md` for mapping React Native deep links from a Hermes bytecode bundle: decompile with hermes-dec, grep the exact route literals, and reconstruct the dispatch and allowlist gates.
See `templates/apk-report.md` for the finding and refutation report skeleton with metadata, evidence, and submission checklist.
