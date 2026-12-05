# Static and dynamic APK triage scripts

These scripts live in `E:/audit/android-apk` on this host and turn the first pass of an APK review into repeatable commands. They are triage tools, not finding engines: every output still needs manual verification against the checklist.

| Script | Purpose |
|---|---|
| `apk_manifest_triage.py` | Parse APK, apktool directory, or XML manifest; list exported components, permissions, deep links, and application flags. |
| `adb_component_runner.py` | Generate or execute ADB tests for exported activities, services, receivers, and providers. |
| `static_pattern_scanner.py` | Scan decompiled Java/Kotlin or smali for WebView, deep-link, secret, crypto, TLS, and code-loading patterns. |

## APK acquisition and identity

- Prefer the Play Store build extracted on a device, a program-provided APK, or a trusted mirror. APKMirror's file delivery is gated by a JS countdown; a manual browser download is the reliable path there. APKTurbo and APK Mods often only redirect to Google Play.
- APKPure is scriptable even when local `curl` gets 403: fetch the download page with Scrapling `browser_fetch` (`solve_cloudflare`) and read `data-dt-apkid` from the HTML; navigate the session to the same page and click `a.download-start-btn`; the network log shows `d.apkpure.com/b/XAPK/<apkid>` returning a 302 whose `location` is `https://data.winudf.com/XAPK/<base64-package-id>?...&token=...`. That CDN URL downloads locally without Cloudflare. Check it with `curl -L -I` for `content-type: application/octet-stream` and `content-length` before the real download, and verify the signer afterward. A search result or app page returning 200 does not prove availability: the download page can be 410 and omit `data-dt-apkid` (common for major fintech apps). In that case use a manual APKMirror download or a Play Store pull; do not spend time on a target whose build you cannot obtain.
- The reliable no-browser fallback remains Play Store on a device, APK Extractor, then `adb pull /sdcard/ExtractedApks/<file>.apk`.
- Verify identity before analysis: `aapt2 dump badging app.apk | head -6` for package and version, `sha256sum` for the file hash, and `apksigner verify --print-certs app.apk` for the signer. Compare the signer SHA-256 across versions; a mirror with a different certificate is not the target app.
- Verify the current in-scope `versionName` before dynamic work. A flow found on an older build is a lead, not a finding; if the latest build is unavailable, keep it UNRESOLVED.
- A split bundle (`.xapk`, `.apks`, `.apkm`) is a ZIP. `adb install` on the base APK alone fails with `INSTALL_FAILED_MISSING_SPLIT`; use `adb install-multiple -r base.apk config.<abi>.apk config.<density>.apk config.<lang>.apk` with the splits the device needs. The base APK is enough for manifest and static review.
- A hardcoded Google API key is not automatically a finding. Check whether it is package/signature restricted and whether the program excludes hardcoded keys before spending time on it.

## Static scanner

Default is jadx, which gives readable Java/Kotlin and is best for logic review.

```bash
python E:/audit/android-apk/static_pattern_scanner.py app.apk \
  -o E:/audit/<target>/static-scan.md \
  --json E:/audit/<target>/static-scan.json
```

For large or obfuscated APKs, scan smali instead. This is faster and survives R8/ProGuard naming better.

```bash
python E:/audit/android-apk/static_pattern_scanner.py app.apk --mode smali \
  -o E:/audit/<target>/static-smali.md
```

A directory of already-decompiled sources works the same way:

```bash
python E:/audit/android-apk/static_pattern_scanner.py E:/audit/<target>/jadx
python E:/audit/android-apk/static_pattern_scanner.py E:/audit/<target>/apktool
```

The scanner also runs a line-window dataflow heuristic: a variable assigned from `getDataString`, `getData`, `getStringExtra`, or `getQueryParameter` and reaching `loadUrl`, `loadDataWithBaseURL`, `evaluateJavascript`, `Intent.parseUri`, or `Uri.parse` within 80 lines is reported as `flow_*`. It is a lead generator, not proof; verify the variable's source and that the sink is reachable from an exported entry point.

### Noise control

- The scanner skips large libraries by default: androidx, kotlin, kotlinx, JetBrains, Material, Gson, Protobuf, RxJava, Dagger, Logback, BouncyCastle, Apache, Jackson, SLF4J, OkHttp. Use `--include-libs` only when the finding is inside a library.
- Smali crypto patterns use an 800-character context window. `Cipher.getInstance` is reported only when AES/ECB, DES, or RC4 appears nearby; `MessageDigest.getInstance` only when MD5 or SHA-1 appears nearby. Without context, these patterns are almost all false positives.
- Generic `TrustManager` and `HostnameVerifier` references are not findings. OkHttp's `OkHostnameVerifier` is secure, and every custom TLS stack references the interfaces. Require an explicit insecure implementation, such as `verify(...) { return true; }` or an empty `checkServerTrusted`, or inspect the implementation by hand.
- Secrets are redacted to `[REDACTED]` in the snippet. Confirm the key is live before reporting; a hardcoded key with no reachable impact is usually low or non-qualifying.
- The smali WebView file-access pattern flags any `setAllowFileAccess(Z)` call. Read the preceding `const/4` or `const` register value: `0x0` is false and safe. A HIGH with a false argument is a scanner false positive.
- Twenty matches per pattern per file is the default cap. A large app can still produce dozens of review candidates from command execution and deep-link handling.

### Pitfalls

- `apktool d -s` skips smali decoding. If the next step is smali scanning, omit `-s`; the output then contains `smali*/` trees.
- A recursive `grep -R` or `du -sh` over a decoded tree with 20k+ smali files can exceed the foreground timeout. Use the scanner or `search_files` with a narrow path and `file_glob`.
- Regex scans do not prove reachability. A WebView bridge pattern is only interesting when attacker-controlled input reaches it; a crypto pattern is only interesting when the key or IV is predictable.
- Jadx can fail or produce partial output on hardened apps. If no `.java` files appear, fall back to `--mode smali`.
- Manifest entry classes can live in `smali_classes2`, `smali_classes3`, and later trees, not only `smali/`. Search the whole decoded tree for the manifest class name before concluding the class was removed by the packer.
- An exported receiver listening for a protected system broadcast is not a third-party attack surface. `MY_PACKAGE_REPLACED` and `DOWNLOAD_COMPLETE` are examples; confirm the action's protection level before treating the receiver as reachable.
- Exported SDK providers are often stubs. `FacebookContentProvider.openFile` always throws `FileNotFoundException`; read the implementation and `query` before reporting an exported-provider data leak.

## Large hardened APKs (100 MB+, 10+ DEX)

`apkanalyzer dex packages` is not usable here: it timed out at 600s on a 219 MB, 22-DEX app. A whole-APK jadx run is also too heavy. Locate only the class you need, or use the per-DEX whole-source fallback below:

1. Extract the DEX set: `unzip -o -q app.apk 'classes*.dex' -d dex`.
2. Find DEX files that mention the descriptor: `grep -l -a 'Lcom/example/Target;' dex/classes*.dex`. References appear in many DEX files, so this is only a candidate list.
3. Find the defining DEX: loop `dexdump -f "$f" | grep -q "Class descriptor  : 'Lcom/example/Target;'"` over the candidates and stop at the first match. Running `dexdump -f` over all 22 DEX files can itself approach the timeout.
4. Decompile just that class: `jadx --single-class com.example.Target -d out "$dex"`. Jadx still parses the whole DEX, but it writes one file and finishes much faster than a full dump. `--single-class` can be passed only once per invocation; run jadx once per class instead of chaining flags.
5. Follow one class at a time. For an interface, decompile the factory or provider that constructs it, then the concrete implementation. This is how a `DeepLinkSanitisationGate` interface led to its `hin` implementation and mode enum without decoding 22 DEX trees.
6. Resolve manifest `@ref/0x...` values in parallel: `aapt2 dump resources app.apk > resources.txt`, then `grep -A2 "resource 0x7f...." resources.txt`. Deep-link hosts and path patterns are usually one line below the ID.

### Whole-source fallback (per-DEX)

When the task needs the full source, do not run jadx on the APK. It OOMs even at `-Xmx6g` on a 22-DEX, 219 MB app (heap exhaustion around 43%). Decompile each DEX separately with a smaller heap:

```bash
unzip -o -q app.apk 'classes*.dex' -d dex
for f in dex/classes*.dex; do
  name=$(basename "$f" .dex)
  JAVA_OPTS="-Xmx3g" jadx -d "src/$name" --no-res --threads-count 2 "$f"
done
```

This completed 22/22 DEX, about 174k Java files, 1.1 GB, and 368 per-file errors in roughly five minutes on a 4 vCPU / 8 GB sandbox. If local RAM is tight, run the same loop in a cloud sandbox with 30 GB disk: create a 4 vCPU / 8 GB shell, check `df -h /` before upload (a reused sandbox can be 100% full), `sbx --cloud cp` the APK, allow `deb.debian.org` and `github.com` in the sandbox network policy, install `openjdk-21-jre-headless`, and unpack a jadx release under `/opt/jadx`. `sbx --cloud exec` passes argv directly, so wrap loops in `sh -c '...'`; `--user` is not supported on cloud sandboxes, so use `sudo -n` inside. Do not try the whole APK with four threads just because the sandbox has 8 GB; the per-DEX loop is what avoids the OOM.

DexGuard and R8 keep manifest entry-point class names readable even when helpers are obfuscated. Start from the manifest class name, not from a guessed helper name.

## Dynamic component runner

Dry-run first. It prints every command without touching the device.

```bash
python E:/audit/android-apk/adb_component_runner.py app.apk
```

Execute, usually filtered to the surface under review:

```bash
python E:/audit/android-apk/adb_component_runner.py app.apk --run \
  --only activity --component MainActivity --max-components 1
```

It generates:

- Activities: explicit `am start -W -n pkg/component` and, for each deep link, an implicit and an explicit `am start -a android.intent.action.VIEW -d <url>`.
- Services: `am startservice` or `am start-foreground-service`, followed by `stopservice` as cleanup.
- Receivers: explicit `am broadcast` with each declared action, or an explicit broadcast without an action.
- Providers: `content query --uri content://<authority>`, read-only by default.

### Safety and interpretation

- Default is dry-run. `--run` executes on the attached device; use a test device or emulator, never a primary account.
- Providers are read-only. Do not add insert, update, or delete commands without a known schema and a disposable test data set.
- `Status: ok` means the intent resolved, not that the target component handled it. Read the `Activity:` line: a deep link can land in Chrome or the permission controller instead of the app. Follow the URL and the extras manually.
- Some activities need login or extras and will return an error even though the surface is valid. Treat an error as a routing data point, not a refutation by itself.
- Background service starts can be blocked on Android 8+. A failure there is expected and does not close the surface.
- The runner exposes surfaces, not findings. The PoC still needs a victim impact and, for root-restricted programs, a non-root reproduction.

## Third-party caller app for Parcelable extras

`am broadcast --es` only sends String extras. To test whether an exported receiver accepts a `Parcelable` from another app, build a minimal helper APK that redefines the target Parcelable with the same fully qualified class name and an identical `writeToParcel` field order, then sends an explicit broadcast carrying that object.

Minimal Windows build without Gradle:

```bash
javac -source 8 -target 8 -cp E:/Android/Sdk/platforms/android-35/android.jar \
  -d build/classes $(find src -name '*.java')
E:/Android/Sdk/build-tools/35.0.0/d8.bat \
  --lib E:/Android/Sdk/platforms/android-35/android.jar --min-api 24 \
  --output build/dex $(find build/classes -name '*.class')
E:/Android/Sdk/build-tools/35.0.0/aapt2.exe link -o build/unsigned.apk \
  -I E:/Android/Sdk/platforms/android-35/android.jar \
  --manifest AndroidManifest.xml --min-sdk-version 24 --target-sdk-version 35
python -c "import zipfile; z=zipfile.ZipFile('build/unsigned.apk','a'); z.write('build/dex/classes.dex','classes.dex'); z.close()"
keytool -genkeypair -keystore helper.keystore -storepass android -keypass android \
  -alias helper -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Helper"
E:/Android/Sdk/build-tools/35.0.0/apksigner.bat sign --ks helper.keystore \
  --ks-pass pass:android --key-pass pass:android --out build/helper.apk build/unsigned.apk
adb install -r build/helper.apk
adb shell am start -n com.evil.helper/.MainActivity
adb logcat -d | grep -E 'START u0|BAL_ALLOW|ComponentName'
```

Pitfalls:

- `zip` is not installed in git-bash. Add `classes.dex` with Python `zipfile`, not the `zip` command.
- A classloader does not block this: the target loads its own class, but the Parcel carries the attacker's field values when the FQCN and field order match.
- `dumpsys activity broadcasts` may print `extras: Bundle[{STRIPPED=1}]`; that is redaction, not non-delivery. Judge by the receiver's downstream effect.
- Use an app-scheme URI such as `grab://open?...` for the payload. An `https://` payload can resolve to no activity when the intent sets the target package.
- The clone's `CREATOR.createFromParcel` can return null; the sender only calls `writeToParcel`, so a functional unparcel path is not required for the broadcast to carry the forged fields.
- Test each switch branch separately; `ACTION_OPEN_APP` and `ACTION_VIEW_ALL` can read different getters (`deeplink` versus `viewAllUrl`).
- A `force-stop`ped target package is `stopped=true`; explicit broadcasts do not launch it. Start the target app first or set `FLAG_INCLUDE_STOPPED_PACKAGES` on the broadcast before concluding the receiver is unreachable. Confirm the state with `dumpsys package <pkg> | grep stopped`.
- Space forged broadcasts 2-3 seconds apart. A burst of activity starts can ANR System UI on a headless emulator; that is host load, not a target finding.
- A sensitive route name (`OPEN_SOS`, `TRANSFER`, `WALLET_FREEZE`, `PUSH_APPROVAL`) only proves reachability. If the route lands on login or credential UI, keep the impact at Medium/UNRESOLVED until a post-auth run shows the state change.

## WebView deep-link probe

Use this only on programs that accept dynamic evidence. For a static-only program, the probe can explain behavior but cannot produce a payable finding.

The bundled `scripts/webview_bridge_probe.py` serves a page that enumerates configured bridge names plus window properties matching common bridge patterns. For each bridge it reports own and prototype properties, function arity, a short source head, and a heuristic split between read-only and write-like method names. It never calls a bridge method. Run it on the host, expose it with a tunnel, then launch the exported deep link with a unique nonce:

```bash
python <skill>/scripts/webview_bridge_probe.py --port 8000 --bridges payments,xoox,mixpanel
cloudflared tunnel --url http://localhost:8000 --no-autoupdate
adb shell am start -W -n <pkg>/<exported-activity> \
  -d "https://<tunnel>.trycloudflare.com/pwn?nonce=$(date +%s)"
```

Summarize the JSONL log with the bundled helper:

```bash
python <skill>/scripts/summarize_probe_log.py probe.log
```

Test matrix, in order: T1 warm after login, T2 cold after `am force-stop`, T3 fresh after `pm clear` plus login. Use a unique nonce per attempt and repeat each state three times before calling it refuted. A full T1-T3 host helper can chain verification, install, the three states, evidence capture, and summary, but keep the login step manual. Never automate credentials or 2FA.

Read `probe.log`:

| Observation | Meaning |
|---|---|
| `GET /pwn` only | URL loaded; no bridge proof. Could be an open redirect or a WebView without exposed objects. |
| `GET /pwn` plus `POST /collect` with `payments.type=object` | Bridge is exposed. Lead is strong; enumerate keys, do not call write methods. A read-only candidate plus a concrete data access is the next gate. |
| No `GET` after three attempts | Refuted for that entry point and app state. |

Capture `probe.log`, filtered logcat, `dumpsys activity activities`, `dumpsys window`, and a screenshot per attempt. A single fetch without the saved server log and bridge result is not evidence; mark it UNRESOLVED.

## Windows invocation pitfalls

- `.exe` tools such as `adb`, `emulator`, and `java` work through PATH. `.bat` tools such as `sdkmanager`, `avdmanager`, and `jadx` are not command-lookup executable in git-bash even when their directory is on PATH. Call them through `cmd /c "E:\...\tool.bat" ...`, or source `E:/audit/android-apk/env.sh`, which defines shell functions for them.
- `avdmanager create avd` accepts `-k system-images;android-35;google_apis;x86_64` without quotes when the whole command is passed to `cmd /c`. Quoting the package path or adding `--sdk_root` can produce a misleading "Package path is not valid" or the help text.
- `adb root` works on the Google APIs image. `adb remount` fails with "Device must be bootloader unlocked", so do not depend on it for a system CA.
- Frida server can run directly after `adb root`; `su -c` syntax may fail on the emulator image. Start it with `adb shell "setsid /data/local/tmp/frida-server >/dev/null 2>&1 &"` and confirm with `frida-ps -U`.
- `apk-mitm` installs into the npm global prefix, which is `E:/usr/local` on this host. Add that directory to PATH before invoking it.
