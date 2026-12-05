# Flutter / Dart AOT APK analysis with Blutter

Use when the APK ships `lib/<abi>/libapp.so` and `assets/flutter_assets/`. The Dart logic is AOT-compiled into the snapshot; `jadx` recovers only the thin Android shell, so Java/Kotlin decompilation is a dead end for the real request builders and crypto helpers.

## Identify the target

```bash
unzip -l app.apk | grep -E 'libapp\.so|flutter_assets|shorebird\.yaml'
unzip -l app.apk | grep -E 'lib/(arm64-v8a|armeabi-v7a)/'
```

Blutter prints the exact `Dart version`, `Snapshot` hash, and `Target` when it runs. Match both the Dart version and the Android ABI; a build for a different version can emit plausible but address-wrong pseudo-code.

## Build and run

Run in WSL on this host and keep the 200 MB+ output off C:.

```bash
cd /root
 git clone https://github.com/worawit/blutter
cd blutter
python3 scripts/build.py android arm64     # or: python3 scripts/build.py android arm
./bin/blutter_dartvm<version>_android_arm64 /path/to/libapp.so /root/<target>_blutter
```

If the build script rejects the target, build the variant that matches the APK's ABI, not the newest one. A split APK may contain only one ABI; an arm64 Blutter build against a v7a `libapp.so` can still produce coherent asm, but treat addresses as approximate and use it for schema recovery only.

## Read the output

- `out/asm/<package>/...` is pseudo-asm grouped by Dart library. Start with `net/http_api.dart`.
- `out/pp.txt` and `out/objs.txt` hold strings and object metadata; they are faster than grepping the asm for a literal.
- `net/hy_interceptor.dart` or equivalent shows the auth carrier (`Authorization`, `Bearer `, API-key header).
- `utils/rsa_encrypt.dart` or equivalent shows request encryption and response-signature verification.
- `repository/`, `controller/`, and `page/` show callers and the parameters the UI passes.

## Recover an HTTP method

1. Locate it: `grep -n "static _ <method>" out/asm/<package>/net/http_api.dart`.
2. Read about 120 to 200 lines around the address. `SetupParameters` names the parameters, `AllocateArray` plus adjacent string literals give the JSON body keys and order, and the `fetch` call gives the HTTP method and path literal.
3. Grep callers with `grep -R -n "HTTPApi::<method>" out/asm/<package>` to see which values the UI supplies and whether a token argument exists.
4. Reconstruct the request in the notes next to the asm snippet. Do not rely on `strings` alone: it shows literals but not which method builds them, the body order, or whether a token is attached.

## Pitfalls

- A 403 from an API Gateway edge is not proof the route is missing. Try every stage prefix embedded in the binary (`/Stage`, `/Stager`, `/dev`) and every execute-api host variant. The user API and the shop/commerce API can be different hosts.
- An endpoint that answers 200 without a token is not automatically an auth bypass. Check the app's own call site first: if `HTTPApi::<method>` has no token parameter and the interceptor adds nothing for that route, the endpoint is probably public by design. Public OTA, version, and health routes are common.
- Identical `sign` values across responses usually mean identical signed `data`, not a static signature. Compare the exact canonicalized data; only claim an unbound signature after the data differs and the signature still verifies.
- A presigned-URL generator that accepts `bucket` and `objectKey` from the client is the authz test. The access key and session token in the presigned query are scoped to that object, not raw cloud credentials.
- Do not download a file whose name looks like a research canary or security marker. The signed URL in the response is the proof; fetching the marker adds no impact and can trip an alert.
- `flutter_assets/` may contain a Shorebird `app_id`, public keys, and feature flags. Read them, but do not treat the app_id as a secret; the file itself says it is not.

## Evidence to keep

Save the asm snippet, the reconstructed request, the response shape, and the exact app version/ABI. Redact bearer tokens, presigned query strings, and session tokens before writing the report.
