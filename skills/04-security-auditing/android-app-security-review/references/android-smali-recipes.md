# Android smali verification recipes

Use these checks when a lead survives manifest triage. Each recipe ends with what would actually confirm a bug.

## WebView navigation and URL policy

- Find the client subclass: search_files pattern `shouldOverrideUrlLoading|shouldInterceptRequest`, file_glob `*.smali`, scoped to the decompile directory.
- A policy is only as strong as its coverage: `onPageStarted` must reject and call `stopLoading`; `shouldOverrideUrlLoading` must return true to block; `shouldInterceptRequest` must return a 403 for screened schemes. SSL errors must be cancelled, never proceeded.
- For a URL policy, read early returns first (for example the `about:blank` branch before host validation), then rejection of backslash, control characters, userinfo, opaque URIs, host/port checks and `toASCIIString` normalization. java.net.URI accepts host forms Chromium rejects; a parser differential is a bypass only if the validated string is the one the engine actually loads.

## Exported platform services

- `exported=true` with no permission tag is insufficient evidence. Base classes may enforce the permission: AOSP `RecognitionService.java` checks RECORD_AUDIO with a PermissionChecker preflight plus `checkPermissionAndStartDataDelivery` before `onStartListening`.
- For forwarding services, trace both sides: a client API creates a session under the app UID, while the base class checks the original caller. A bug exists only if the caller's missing permission is never checked on either side.

## Caller checks that swallow exceptions

- Read the try/catch around signature checks to the return value. If the check throws SecurityException and the catch returns null, unauthorized callers get no data. If the catch falls through to the data-producing branch, it is a leak.
- Verify each helper's semantics from its own smali; obfuscated names do not indicate what the helper does.

## Sensitive-site blocklists

- Check normalization on both sides: canonicalization of the server-provided host list and runtime lowering, suffix/prefix stripping and parent-domain walk of the visited host. A mismatch between the two is the bypass candidate.
- A domain-only blocklist is weak against IP-literal access by design; only report it if the code claims IP coverage or an IP path reaches the protected content in practice.

## JS bridges

- `addJavascriptInterface` persists across navigations of that WebView. Check whether the bridged WebView can navigate at all (WebViewClient, window.location callers, URL parameters in the local HTML) and whether generation or host guards exist on every annotated bridge method.
- A bridge on a pinned local asset with no navigation path and narrow forwarding methods is not exposure.

## WebView bridge review from source (Kotlin/Java)

Use this when the target ships source rather than only an APK. The boundary rules are the same, source only shortens the evidence chain.

- Read the domain allowlist helper BEFORE the WebViewClient. `url.contains(host)` on a full URL is not host equality: a link whose path or query contains the trusted host stays in the WebView and inherits every bridge attached to it. Trace the helper into `shouldOverrideUrlLoading`; a branch that returns false for a non-account "known" domain means WebView navigates there itself. WHY: the bridge follows the WebView origin, so a substring test turns any crafted URL into a bridged origin.
- Date the bridge attachment separately from navigation. `addJavascriptInterface` at WebView creation with no removal per page exposes the object to every later origin. Enumerate every `@JavascriptInterface` method and record which ones produce an observable native effect (payment sheet, permission flow, UI state). Methods that only log are not impact. WHY: bridge presence alone is an observation; a callable method with a native effect is the finding.
- Check callback IDs before calling a bridge spoofable: `UUID.randomUUID()` per request defeats guessing. Record that path as REFUTED. WHY: a random transaction ID closes the obvious callback-injection theory without a device.
- Treat user-supplied text interpolated into `evaluateJavascript` as self-XSS when the speaker and victim are the same principal. Record it as hardening, not a payable finding. WHY: same-principal impact does not cross a trust boundary.
- A WebView-only wrapper has no deep-link surface unless the manifest declares a scheme or host intent filter. MAIN/LAUNCHER alone is not a deep link. WHY: the absence of a filter is a refutation, not a gap to assume around.
- Without a device, keep the source-level boundary violation as CONFIRMED and the runtime effect as UNRESOLVED. Write the harness or ADB probe that shows an external origin invoking a bridge method and changing native state; never present the static trace as a validated exploit. WHY: the program pays for demonstrated impact, and an untested PoC presented as evidence destroys credibility.

## Efficient tooling

- `search_files` with `path: E:\audit\<t>\apktool` and `file_glob: '*.smali'` beats `grep -r` on large decompilations.
- The apktool output `AndroidManifest.xml` is already plain XML; use the rea `inspect_android_package` `summary` detail for a quick component projection.

## OAuth callbacks and ActivityResult reachability

- A callback activity that puts a URI in `setResult` only delivers it to the activity that launched it. Trace the launcher contract and every launch call site before claiming an externally supplied callback URI reaches a second activity's `onActivityResult`; an external explicit intent returns the result to the external app, not to the app's own consumer.
- Read the callback validator's expected-parameter list: presence checks accept arbitrary values. If a consumer feeds a callback query parameter such as `destination_url` straight into `WebView.loadUrl`, trace the launcher path before ranking it: (a) for a `singleTask` callback activity, an `onNewIntent` that calls `setResult` only under `getPackageName().equals(getCallingPackage())` blocks third-party injection, because `getCallingPackage()` reports the attacker's package and an `ActivityResult` cannot be forged; (b) the external-VIEW branch of `onCreate` normally forwards to `getLaunchIntentForPackage(getPackageName())` (the main activity), not to the consumer waiting for a result. When both gates hold, record the sink as REFUTED despite the missing URL validation.
- Look for one-time state consumption (removing a pending state from a map) as the CSRF control before calling a connector callback state-less.

## Approval receivers and PendingIntents

- Check the manifest `exported` attribute first. A receiver with `exported=false` and no intent filter is not reachable by a third-party broadcast, regardless of what its action strings suggest.
- PendingIntent flags `0xc000000` mean FLAG_UPDATE_CURRENT | FLAG_IMMUTABLE. A helper that clears FLAG_MUTABLE and ORs FLAG_IMMUTABLE closes the extras-tampering path.
- Verify the receiver base class's caller-scope check (signature or trusted-caller verification) before treating a forged decision broadcast as a HITL approval bypass.

## Widget providers with Parcelable state

- An `AppWidgetProvider` is a broadcast receiver. Exported widget providers accept explicit broadcasts even when their intent filters only name system actions; check `onReceive` for custom actions such as `ACTION_OPEN_APP` and `ACTION_VIEW_ALL`.
- If the action reads a `Parcelable` extra (for example `EXTRA_ACTIVE_STATE`) and turns a getter such as `deeplink` or `viewAllUrl` into `Intent(ACTION_VIEW, Uri.parse(...))` with the target package, a third-party app can forge the Parcelable by redefining the same FQCN and field order. Build the helper APK and observe `START u0` and `BAL_ALLOW_SAW_PERMISSION`.
- Test each action separately; they can read different getters. Rate the impact by where the URI lands: a bare app screen is Medium/Low, a WebView load or a state change is higher.

## Deep-link route enumeration

- Before fuzzing a `DeepLinkActivity`, decompile its route enum and list the sensitive route classes (`LoginByToken`, `PushApproval`, `Transfer`, `WalletFreeze`, `OpenSOS`). They tell you which URIs are worth carrying through a forged-Parcelable broadcast; a route that only opens a screen is not impact, while a route carrying a token or challenge session may be.
