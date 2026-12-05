---
name: hunt-oauth
description: "Use when hunting OAuth flows."
version: 1.1.0
sources: github, hackerone_public, salt_labs, descope, detectify_labs, harel_research
report_count: 22
---

## Crown Jewel Targets

OAuth vulnerabilities are among the highest-value bug classes in web security because they directly enable **account takeover, session theft, and authentication bypass** — the trifecta that programs pay most for.

**Highest-value targets:**
- **Consumer identity providers** (Google, Facebook, PayPal, Apple SSO integrations) — any compromise cascades across all relying parties
- **Mobile apps with custom deep link OAuth handlers** — Android/iOS intent handling is notoriously loose
- **Multi-tenant SaaS platforms** (GitLab, Reddit-scale apps) where one OAuth flaw hits millions of accounts
- **Gaming/entertainment platforms** with federated login (Rockstar, Oculus) — often security-immature teams
- **Enterprise SSO connectors** — critical infrastructure, high severity payouts

**Asset types that pay most:**
- OAuth authorization endpoints (`/oauth/authorize`, `/connect/authorize`)
- Token exchange endpoints (`/oauth/token`)
- Mobile deep link handlers (`push_notification_webview`, custom scheme URIs)
- Social login callback handlers (`/auth/callback`, `/oauth/callback`)

**Typical payouts:** $500–$20,000+ depending on program; account takeover findings often hit max bounty.

---

## Attack Surface Signals

### URL Patterns to Hunt
```
/oauth/authorize
/oauth/token
/connect/authorize
/auth/callback
/oauth/callback
/login?redirect_uri=
/signin?next=
/auth?return_to=
/oauth/redirect
/push_notification_webview
```

### Response Headers That Signal OAuth
```
Location: https://accounts.example.com/oauth/...
Set-Cookie: oauth_state=
WWW-Authenticate: Bearer
Content-Type: application/json (with access_token in body)
```

### JavaScript Patterns (grep in JS bundles)
```javascript
redirect_uri
client_id
response_type=code
response_type=token
state=
nonce=
oauth_token
access_token
push_notification_webview
deeplink
intent://
```

### Tech Stack Signals
- Android apps with `intent-filter` in `AndroidManifest.xml` handling `http://` or custom scheme URIs
- Apps using Doorkeeper, OmniAuth, Devise (Ruby), Passport.js (Node), Spring Security OAuth
- Social login buttons (Google, Facebook, Apple) = OAuth surface guaranteed
- `.well-known/openid-configuration` present = full OIDC surface available

---

## Step-by-Step Hunting Methodology

1. **Enumerate all OAuth entry points**
   - Spider the app for `/oauth`, `/connect`, `/auth`, `/login` paths
   - Check `.well-known/openid-configuration` and `.well-known/oauth-authorization-server`, but treat a 404 on both as common rather than as proof that OAuth is absent: a hand-rolled `oauth2/authorize` endpoint can serve the whole flow with no discovery document, so read the bundle (step 3) before concluding the target has no OAuth surface. WHY: discovery is optional in the spec, and a 404-only recon pass closes a live authorize endpoint.
   - Decompile mobile APKs: `apktool d app.apk` and grep for `redirect_uri`, `intent://`, deep link schemes

2. **Map the full OAuth flow**
   - Capture the authorization request: note `client_id`, `redirect_uri`, `state`, `nonce`, `response_type`
   - Capture the callback: note where tokens/codes land, what validates state/nonce

3. **Test `redirect_uri` validation (highest yield)**
   - Try exact host bypass: `redirect_uri=https://legit.com.evil.com`
   - Try path traversal: `redirect_uri=https://legit.com/callback/../../../evil`
   - Try open redirects on the legitimate domain first, then chain into OAuth
   - Try parameter pollution: `redirect_uri=https://legit.com&redirect_uri=https://evil.com`
   - Try encoded characters: `%2F`, `%40`, `%23` to confuse parsers

   **Pre-auth matrix (no account needed).** The authorize endpoint decides before
   any login, so the whole parameter surface can be mapped unauthenticated. The
   oracle is the redirect it issues: a REJECTED request 302s to the REGISTERED
   redirect_uri with `error=invalid_request`, while an ACCEPTED one 302s to the
   login page. Read `Location` with redirects off and compare.

   - Recover the real `client_id` and `redirect_uri` from the app bundle instead
     of guessing: grep the JS for `clientId:"`, `loginRedirectUri:` and the auth
     base URL. Page config is often base64 in `window.__env`, so decode it. If
     the endpoints are not in the main bundles, parse the webpack runtime's chunk
     map (`.u=H=>...`) and fetch chunks until the auth module appears; the login
     UI can live in a lazily loaded chunk that also names the auth API paths.
   - The authorize request frequently loads in a hidden iframe rather than a
     top-level navigation. Hook the iframe `src` setter (or read `iframe.src`)
     after triggering the login button; waiting for a URL change captures
     nothing.
   - Send one mutation per request: host suffix, subdomain, userinfo, semicolon,
     backslash, trailing dot, traversal (plain and percent-encoded), query
     append, fragment, scheme downgrade, prefix truncation,
     `response_type=token|id_token|code token`, `response_mode=form_post`,
     `prompt=none`.
   - Send `redirect_uri` twice, once valid and once attacker-controlled, in BOTH
     orders. Asymmetric acceptance (valid-first accepted, evil-first rejected)
     is a parser differential, but it is a LEAD, not ATO: the code is delivered
     only after login, so write "an authenticated run is needed to confirm which
     URI receives the code" instead of claiming account takeover.
   - `code_challenge_method=plain` or a short `code_challenge` being accepted
     weakens the server but is not exploitable when the client always sends
     S256: the attacker cannot change the challenge the client computes. Do not
     report it alone.
   - A 64-byte opaque `?a=` blob on the login redirect is encrypted state; do not
     burn time trying to decode it.

4. **Test `state` parameter (CSRF)**
   - Remove `state` entirely — does the flow complete?
   - Reuse a fixed `state` value across sessions
   - Check if `state` is validated server-side or only client-side

5. **Test `nonce` parameter (replay/bypass)**
   - Capture a nonce from one flow, attempt to replay it in another
   - Check if nonce is validated after token exchange
   - Test if nonce can be extracted via referrer leak (step 9)

6. **Test authentication step completeness**
   - For multi-step auth (e.g., email verification + OAuth): can you skip to `/oauth/token` directly?
   - Check if partial auth state (unverified email) is accepted by the token endpoint

### Relying-party invite or allowlist gates

When the RP gates entry on an identity claim (email, domain, user id) rather than
on an OAuth protocol weakness, use this order:

1. Enumerate every provider entry point (`/auth/<provider>`, `/login/<provider>`)
   and each provider's callback. Different providers can be gated differently and
   can use different IdP projects; read the `iss` claim of each issued token before
   reusing a token or cookie from one provider on another.
2. Drive a rejected login with an account that fails the gate. Record the RP's
   exact error code and displayed message; the message usually names the accepted
   identities and tells you which claim feeds the decision.
3. Decode the token the RP consumes and list `iss`, `sub`, `email`,
   `email_verified`, and provider metadata. Identify which claim the gate reads.
4. Test session decoupling: keep the IdP token cookies, delete the RP session
   cookie, and reload. If the RP session is recreated without rechecking the gate,
   the gate lives only in the callback. This narrows where to attack; it is not by
   itself a bypass.
5. Check the rejected callback's `Set-Cookie` headers. A gate that fails before
   minting RP token cookies cannot be raced from the browser; claim a cookie race
   only after observing usable cookies on the error response.
6. Test the cheapest forgery path for the gated claim: an IdP that lets the user
   set an unverified email, mutable profile attributes, plus-addressing, or a
   second provider. A denial bypass counts only when a freshly created or
   unverified identity reaches a protected RP route. Confirm the IdP actually
   applied any email change before retesting; a pending address keeps sending the
   old email claim, so it cannot test the gate. When signup is captcha- or
   rate-limit-gated, ask the operator for an alt already logged into the browser
   you can observe instead of automating third-party registration.
7. A login-time rejection is not object-level authorization. Stop at the gate
   analysis and apply `web-api-authz-matrix` only after an accepted token reaches
   a concrete protected object.

   Pitfall: verify the cookie jar of the exact browser instance your HTTP tool can
   read before acting on an operator's "already logged in" report. A GUI-driven
   browser and a CDP-controlled browser can be separate profiles, so a session in
   one is invisible to the other. When the session cannot be read by the tool that
   must send requests, stop and say so instead of repeating login instructions.

   Cross-origin consent screens and challenge iframes: see
   `references/provider-consent-and-browser-automation.md`.

8. **Hunt referrer leakage**
   - After OAuth callback with tokens in URL fragment or query, check if any on-page resources (images, scripts, iframes) receive the full `Referer` header
   - Look specifically at language switchers, analytics calls, social share buttons triggered post-auth

9. Test mobile deep links
   - For Android: craft malicious intent URIs that redirect the OAuth webview to attacker-controlled URLs
   - Check if deep link handlers validate the origin/host before loading
   - Test `push_notification_webview` patterns that accept arbitrary URLs

10. Test misconfigured client credentials
   - Check if `client_secret` appears in JS bundles or APK resources
   - Test if token endpoint accepts arbitrary `redirect_uri` values when combined with leaked `client_id`/`client_secret`

11. Verify and document
    - Confirm state is not validated → CSRF to account link
    - Confirm token lands on attacker domain → session theft
    - Confirm email verification skippable → auth bypass
    - Run Gate 0 check before reporting

---

## OIDC issuer internals: verifier wiring and single-use state

When the target is the issuer itself, not a relying party, read the verifier
constructors and the session store before probing parameters. Two defects recur
and are provable without a live victim.

**DPoP/nonce replay.** Nimbus `DPoPTokenRequestVerifier` and
`DPoPProtectedResourceRequestVerifier` take a `SingleUseChecker`; passing `null`
disables jti replay detection. Grep the issuer for the constructor call and for
`new DPoPIssuer(...)` followed by a null last argument. Prove it with two calls
using the same proof and nonce: with null the second passes, with an in-memory
checker it fails "The jti was already used ...". Rotating the nonce on success
does not replace the jti check for a proof replayed before rotation.

**Authorization-code single use.** A code is single-use only if load, state
check and save are atomic. Read the session entity for `@Version` and the
adapter's save path: a read-modify-write adapter with no optimistic lock lets
two concurrent token requests both read the expected state and both mint a token
set. Prove it at SQL level first: two transactions read the state, sleep, then
update without a state predicate; both report one row updated. Add
`SELECT ... FOR UPDATE` and a `WHERE state = expected` predicate; the second
transaction then reads the new state and updates zero rows. Treat a duplicate
token set as a replay finding, not as account takeover.

**Trust-anchor flags.** `allowSelfSigned` usually bypasses only the explicit
self-signed rejection; it does not add the presented certificate as a trust
anchor. Test with two self-signed certs: the attacker cert against the
configured anchor must fail "Path does not chain with any of the trust
anchors", while the anchor against itself passes. Do not report a trust bypass
from the flag alone.

## OpenID4VCI issuers: attestation-based client auth

EUDI/PID wallet issuers authenticate clients with two JWTs instead of a
`client_secret`: `OAuth-Client-Attestation` (issued by the wallet provider) and
`OAuth-Client-Attestation-PoP`. Map the surface first: `/.well-known/openid-credential-issuer`,
`POST /challenge` (returns `attestation_challenge`), `POST /par`, `/authorize`,
`POST /token`, `POST /nonce` (returns `c_nonce`), `POST /credential`.

Probe in this order; each distinct error proves which check fired:

| send | error | proves |
|---|---|---|
| no headers to `/par` | `Client Attestation not found` | endpoint reachable |
| attestation, no PoP | `Client Attestation PoP not found` | PoP required |
| `alg: none` | `Client Attestation JWT could not be parsed` | alg not trusted |
| valid shape, unknown client id | `Client Id is not registered` | registry gate |
| registered id, no `x5c` | `Missing JOSE X.509 certificate chain (x5c) header` | chain mandatory |
| registered id, self-signed `x5c` | `Trust anchor for certification path not found` | anchored validation |

- The client registry is PER ENVIRONMENT. A `client_id` printed in the public
  issuer manual can be registered on preprod and unknown on prod; probe both
  before concluding the flow is closed.
- `x5c` is validated against a configured trust anchor, so a self-signed cert
  cannot impersonate a wallet provider. Stop unless the program scopes the
  provider that issues attestations.
- `/token` validates the authorization code BEFORE the client attestation, so it
  is a code-validity oracle reachable without client credentials. Report it as an
  error-ordering observation, never as an auth bypass: PKCE still binds the code.
- `/credential` can require an encrypted request (`credential_request_encryption`
  with `encryption_required: true`, e.g. ECDH-ES + A256GCM). A plain JSON POST
  never reaches the bearer check, so do not call the endpoint unauthenticated
  from that error alone; build the JWE to the advertised key first.

Recipe, JWT shapes and the ES256 DER-to-raw conversion: `references/openid4vci-attestation.md`.

## Common Root Causes

1. **Weak `redirect_uri` validation** — developers whitelist by prefix (`startsWith`) rather than exact match, or whitelist an entire domain instead of specific paths. A sub-path open redirect on the same domain then becomes a full token theft primitive.

2. **Missing or unvalidated `state` parameter** — developers implement OAuth by following basic tutorials that omit CSRF protection, or validate state client-side only in JavaScript (easily bypassed).

3. **Nonce not validated post-exchange** — nonce is generated and sent in the request but never verified against the ID token after the code exchange, making replay attacks possible.

4. **Authentication step ordering not enforced server-side** — teams implement multi-step auth (signup → email verify → OAuth grant) but don't enforce the sequence server-side. The token endpoint doesn't check completion of prerequisite steps.

5. **Token/code in URL with outbound requests on callback page** — developers land users on a callback page with tokens in the query string, then that page fires analytics, social share, or CDN requests that leak the full URL via `Referer` header.

6. **Mobile deep link handlers trust all input URLs** — Android/iOS developers build webview wrappers for push notification flows without validating that the loaded URL belongs to their own domain.

7. **Misconfigured OAuth application registration** — developers register wildcard redirect URIs (`https://*.example.com/*`) or don't restrict them at all during development and forget to lock down for production.

8. **Client secrets embedded in mobile apps** — treating confidential client credentials as public, enabling an attacker with the secret to perform token requests with arbitrary redirect URIs.

9. **OIDC `sub` claim ambiguity across identity providers** — apps accepting login from multiple IdPs (Google, Microsoft, Apple) may key accounts on `sub` alone without IdP isolation. If two IdPs emit the same `sub` for different users, one IdP's attacker hijacks accounts linked to the other IdP.

10. **Allowlist keyed on an unverified email claim** — an RP that trusts `email`
    or an email-domain suffix without checking `email_verified` or IdP provenance
    turns an IdP-editable profile field into self-service entry. Test domain
    allowlists with an account whose email claim was set but never verified.

---

## Bypass Techniques

### Defender: Exact-match `redirect_uri` whitelist
**Bypass:** Find an open redirect on the whitelisted domain itself, then use that URL as the redirect_uri. The OAuth server validates the registered domain ✓, but the open redirect bounces the code/token to attacker.
```
redirect_uri=https://legit.com/logout?next=https://evil.com
```

### Defender: `state` parameter required
**Bypass:** Check if state is validated for *length/format* but not *binding to session*. Use a fixed predictable state value. Also check if PKCE is enforced — if not, the state check alone is insufficient for code injection.

### Defender: Fragment-only token delivery (`response_type=token`)
**Bypass:** Fragment isn't sent in `Referer` by browsers, but JavaScript on the callback page may read `window.location.hash` and pass it to analytics or postMessage to a parent frame. Intercept postMessage handlers.

### Defender: Host validation on mobile deep links
**Bypass:** Try URL encoding (`https%3A//evil.com`), double encoding, Unicode normalization, or null bytes to confuse the validator while the underlying webview still navigates correctly.

### Defender: Short-lived authorization codes
**Bypass:** Referrer leakage and open redirects work even with short-lived codes if the attacker has a fast receiver. For CSRF, the victim completes the flow so timing is less critical.

### Defender: PKCE enforcement
**Bypass:** Check if PKCE is required for *all* clients or only specific ones. Legacy clients or mobile apps may be exempt. Test with `code_challenge` omitted — if the server still issues tokens, PKCE isn't enforced.

### Defender: Nonce validation
**Bypass:** Check if nonce is validated client-side in JavaScript only. Intercept and modify the ID token's nonce claim if the signature isn't verified (rare but seen in misconfigured implementations). Also test if nonce is validated on *initial* request but not on token refresh.

---

## Gate 0 Validation

Before writing the report, answer all three:

**1. What can the attacker DO right now?**
Be specific: "I can send victim a crafted URL → victim clicks → their OAuth code redirects to my server → I exchange code for access token → I am now logged in as victim." If you can't complete this full chain, it may be informational only.

**2. What does the victim LOSE?**
Minimum bar: victim loses authenticated session (account access). Higher bars: victim loses linked accounts, payment methods, private data. If the attacker only learns the victim's identity without gaining access, severity drops significantly.

**3. Can it be reproduced in 10 minutes from scratch?**
Open a fresh browser/device with no prior state. If you can walk from "unauthenticated" to "authenticated as victim" in 10 minutes using only your written steps, the bug is real and reportable. If it requires lucky timing, specific victim behavior beyond "click a link," or network position, document those dependencies explicitly.

---

## Real Impact Examples

### Scenario 1: Mobile Session Theft via Push Notification Deep Link (PayPal/Venmo pattern)
An attacker discovers that the Android app's push notification handler accepts an arbitrary `url` parameter in its deep link scheme without validating the host. The attacker crafts a malicious URL using the app's custom scheme pointing to their own server. When sent to a victim (via social engineering or a compromised push notification channel), the app opens a WebView navigating to the attacker's server — which then initiates an OAuth flow and captures the OAuth token as it's returned to the "callback" now under attacker control. Result: full account takeover on a payments platform affecting millions of users. Business impact: unauthorized fund transfers, exposure of linked payment methods and transaction history.

### Scenario 2: Email Verification Bypass via Direct Token Endpoint Access (GitLab pattern)
A developer creates an account with an unverified email address. Normally the platform blocks full access until email is verified. However, the `/oauth/token` endpoint performs no verification status check — it only validates credentials. The attacker calls `/oauth/token` directly with valid (unverified) credentials and receives a fully-scoped OAuth token. This token passes all downstream authorization checks. Result: complete authentication bypass, allowing unverified/disposable email accounts to gain full platform access, undermining the email verification security control entirely. At scale on a platform like GitLab, this affects CI/CD pipeline access, repository access, and API usage.

### Scenario 3: OAuth Token Theft via Referrer Header on Language Change (Rockstar Games pattern)
The OAuth callback page for Facebook login lands users at a URL containing the `access_token` in the query string. The page includes a language-switcher widget that makes a GET request to change locale preferences. This GET request includes the full page URL as a `Referer` header — containing the Facebook access token. An attacker who can read server logs (or who compromises the language-change endpoint, or who is a malicious advertiser with pixel access) harvests Facebook OAuth tokens from Referer logs. Result: the attacker can authenticate to the victim's Facebook account and any other service accepting that Facebook token, constituting a cross-platform account takeover. Business impact: GDPR/privacy violation, cross-service account compromise, potential regulatory liability.

---

## Browser-parse vs server-parse — redirect_uri prefix-match bypass shapes

A server-side prefix-match flaw on `redirect_uri` is **necessary but not sufficient** to land the OAuth code on the attacker. The server check passing is one gate; the browser actually navigating cross-origin is another. They behave differently. Always confirm both before writing the finding as a chain → ATO.

| Server `redirect_uri` validator | Attack URL | Server `startswith()` | Browser actual host | Exploit? |
|---|---|---|---|---|
| prefix = `https://acme.example` (no slash) | `https://acme.example@evil.com/cb` | passes | evil.com (per WHATWG URL parsing — `@` is the userinfo delimiter, BEFORE the first `/` after `://`) | **YES** |
| prefix = `https://acme.example/` (trailing slash) | `https://acme.example/@evil.com/cb` | passes | **acme.example** (the `@` is now AFTER the first `/`, so WHATWG parses it as a path character) | **NO** — browser stays on acme.example |
| prefix = `https://acme.example` (substring match) | `https://acme.example.evil.com/cb` | passes | acme.example.evil.com (subdomain extension — the `.evil.com` extends the host) | **YES** |
| prefix = `https://acme.example/` (trailing slash, server normalizes `..`) | `https://acme.example/../../@evil.com/cb` | passes raw startswith | acme.example (server normalizes path; even if it didn't, browser path-normalizes too) | usually **NO** |
| prefix = `https://acme.example/` (Chromium-specific) | `https://acme.example/\@evil.com/cb` | passes | host depends — Chromium converts `\` to `/` so this becomes `https://acme.example//@evil.com/cb` and stays on acme.example | usually **NO** |

**Operational rule:** the WHATWG URL parser (used by all modern browsers since 2018) does userinfo parsing ONLY in the authority section — i.e., **before the first `/` after `://`**. Once the path begins, `@` is just a character. Server-side string-startswith checks don't model this — they pass URLs the browser will then route to the legitimate host.

**Always headless-test (Playwright / Puppeteer / a real browser) the final navigation BEFORE writing the OAuth finding as ATO-chain.** Server-side accept + browser-side stay-on-legitimate-host = **not** ATO. Verified live in `docs/verification/phase3-playwright-browser-execution.md` Test 29.

---


## Reference index

| Topic | File |
|---|---|
| Payload & Detection Patterns | [references/payloads.md](references/payloads.md) |
| OpenID4VCI attestation client auth (EUDI/PID) | [references/openid4vci-attestation.md](references/openid4vci-attestation.md) |
| Disclosed Report Citations (Backfill +9 — 2020-2024) | [references/payloads.md](references/payloads.md) |

## Related Skills & Chains

- **Subdomain takeover chain, `hunt-subdomain`** : The single highest-impact OAuth chain. For discovery use `web-api-bounty-hunt` and `bugbounty-target-selection`. Chain primitive: OAuth `redirect_uri` validator accepts any `*.target.com` subdomain + recon reveals `dev-staging.target.com` CNAMEs to a deprovisioned Heroku/S3/Azure app → claim the dangling subdomain → host an OAuth callback receiver there → craft `/oauth/authorize?redirect_uri=https://dev-staging.target.com/cb` → victim clicks → auth code lands on attacker-claimed subdomain → exchange for token → ATO. The redirect_uri whitelist passed because the subdomain is "legitimately" under target.com control.
- **Account takeover, `hunt-ato`** : OAuth state-CSRF is the textbook ATO-via-account-linking primitive. Use `triage-validation` for the severity gate. Chain primitive: `state` parameter absent or not session-bound + victim is already logged into target.com + attacker initiates OAuth flow from their own account, captures `code` before exchange + crafts callback URL with attacker's code → forces victim to visit → victim's target.com session is now linked to attacker's Google/Facebook identity → attacker logs in via Google → owns victim's account.
- **AI agent OAuth, `hunt-llm-ai`** : Modern OAuth flows for AI agents (ChatGPT plugins, Claude MCP servers, agentic copilots) reuse OAuth 2.1 + PKCE. Use `agent-mcp-codebase-audit` and `web-api-bounty-hunt`. Chain primitive: agentic AI accepts `redirect_uri` from indirect prompt-injection in a document → model crafts OAuth authorize URL with attacker callback → user clicks "approve" thinking it's the agent's own flow → tokens exfiltrated via tool-use to attacker domain.
- **SAML XSW chain, `hunt-saml`** : When OAuth is layered atop a SAML IdP, the IdP-level XSW becomes the OAuth ATO path. Use this skill's OAuth section plus `web-api-authz-matrix`. Chain primitive: SAML SP that issues OAuth tokens after assertion-validation + XSW attack on the assertion alters `NameID` to admin user → SP issues OAuth token bearing admin identity → OAuth-scoped APIs grant admin access.
- **`security-arsenal`** — Pull the OAuth `redirect_uri` Bypass Table (host-confusion `legit.com@evil.com`, `legit.com.evil.com`, path-traversal, parameter pollution, encoded-slash `%2F`, fragment-injection `#legit.com`) and the open-redirect chain catalog when exact-match validation forces you to find an open-redirect on the whitelisted domain first.
- **`triage-validation`** — Run the Pre-Severity Gate before claiming Critical on an OAuth "open redirect" that doesn't actually leak a token (only the `state` param, or the callback page doesn't include credentials in URL). State-only leakage is Low; token/code leakage with successful exchange demonstration is Critical. The exchange-the-code step is non-negotiable.