# React Native deep-link map from a Hermes bundle

Use when the app ships `assets/index.android.bundle` and you need the real deep-link routes, their dispatch, and their validation gates. The bundle is Hermes bytecode, not JavaScript.

## 1. Extract and identify

```python
import zipfile, struct
z = zipfile.ZipFile("app.apk")
b = z.read("assets/index.android.bundle")
open("index.android.bundle", "wb").write(b)
print(len(b), b[:8].hex(), struct.unpack("<I", b[8:12])[0])
```

Magic `c61fbc03...` means Hermes; bytes 8 to 12 are the HBC version. Version 98 is real on current apps.

## 2. Decompile

- `hbctool` supports only older HBC versions and asserts `The HBC version (N) is not supported` on a recent bundle. Do not stop there.
- `pip install hermes-dec` then `hbc-decompiler index.android.bundle out.dec`. A 100 MB bundle produced about 205 MB of pseudo-code in roughly a minute.
- Many `unknown register` warnings are normal; they do not stop the output.
- Output is register pseudo-code with string literals intact. Grep the `.dec` file, never the raw bundle.

## 3. Map routes and dispatch

Search the decompiled text for:

- exact literals: `'<scheme>://'`, `urlScheme`, `openBrowserAsync`, `loadUrl`
- dispatch: `startsWith`, `endsWith`, ``handleExternalDeeplinkUrl`
- validation: `ALLOWED_DOMAINS`, `getDomain`, `new URL`, `protocol`, `hostname`, `isAllowedDomain`

Print about 30 lines around each hit. The dispatcher is usually a `startsWith` chain where each branch jumps to a `case` label; the target case contains strip prefix, parse, validate, sink. Quote the literal and line number as evidence.

## 4. Reconstruct the gate

- Copy the validator into Python or JS and run parser differentials: userinfo `@`, double scheme, leading `//`, backslash, percent-encoded host, trailing dot, uppercase, newline, and an allowlisted host string placed in the path.
- A route name can look dangerous while the handler is safe. Example shape: `scheme://externalUrl/<url>` strips the prefix, prefixes `https://`, then accepts only when `new URL(url).hostname` is the vendor domain or the extracted domain is in an explicit allowlist. Inspect the sink: `openBrowserAsync` opens the system browser, while `WebView.loadUrl` loads in-app with the session and is the higher-impact case.
- Check the auth gate too: a route that verifies login state and routes to a sign-in screen when absent is not an auth bypass.

## Pitfalls

- Do not regex route names from the raw bundle bytes. The Hermes string table is deduplicated, delimiter-free, and often multilingual, so a scan returns joined garbage such as `scheme://asset/NEXTSTRING`. Decompile first.
- Do not treat pseudo-code variable names as meaningful. Registers (`r1`, `r13`) change per function; follow jump targets and constants.
- `hbctool asm` round-trips are not needed for a static map; the decompiler alone answers which routes exist and what gates them.
