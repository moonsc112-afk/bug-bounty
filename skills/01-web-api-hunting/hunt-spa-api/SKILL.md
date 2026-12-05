---
name: hunt-spa-api
description: "Use when mapping a SPA's hidden API."
version: 1.0.0
sources: authorized-engagement
curation: uncited
---

## When to use this skill

Trigger when:
- A target host returns a tiny HTML shell + big `/static/js/*.js` or `/_next/static/*` bundles (React/Vue/Angular/Next/Svelte SPA)
- You see a subdomain named `console`, `app`, `dashboard`, `portal`, `admin`, `panel`, `manage`, `internal`
- Recon surfaces any `*api*`, `*-api*`, `api.*` host
- A login page is OAuth/SSO-gated (the *frontend* auth tells you nothing about whether the *API* enforces auth)

The core insight: **a SPA is a client to a backend API, and it ships the full map of that API — hosts, routes, sometimes keys — to anyone who views source.** The login page being protected says nothing about whether the API behind it checks tokens. Auth is frequently enforced on the *gateway/login* and missing on a *route group* of the API.

DO NOT skip this because "the app needs login" — that's exactly when this pays off.

---

## The play (5 steps)

### 1. Pull the shell + enumerate the bundles
```bash
curl -s https://console.target.com/ -o index.html
# React/CRA:
grep -oE '/static/js/[^"]+\.js' index.html
# Next.js:
grep -oE '/_next/static/[^"]+\.js' index.html
# generic:
grep -oiE 'src="[^"]+\.js[^"]*"' index.html
```
Download every bundle (they can be multi-MB — that's fine, it's all route data):
```bash
mkdir bundles
for j in $(grep -oE '/static/js/[^"]+\.js' index.html | sort -u); do
  curl -s "https://console.target.com$j" -o "bundles/$(echo "$j"|tr '/' '_')"
done
```

### 2. Harvest API hosts, routes, and secrets from the bundles
```bash
B=bundles/*.js
# Backend API hosts (incl. dev/beta/staging variants — often weaker auth)
grep -ohiE 'https://[a-z0-9.-]*(api|console|backend|service)[a-z0-9.-]*\.target\.com[a-z0-9/_-]*' $B | sort -u
# Versioned API base paths
grep -ohiE '/api/v[0-9]+/?' $B | sort -u
# Route literals — minified bundles store routes as STRING segments, not full URLs.
# Grep for quoted "resource/action" strings:
grep -ohiE '"[a-z0-9_-]+/[a-z0-9_/-]+"' $B | tr -d '"' \
  | grep -iE '(login|user|account|order|billing|invoice|payment|deal|report|token|otp|password|reset|admin|profile|auth|upload|export|role|permission|dashboard|wallet|finance|sales)' | sort -u
# Secrets (validate before trusting — most AIza keys are Maps/analytics, not Auth)
grep -ohiE '(AIza[0-9A-Za-z_-]{35}|AKIA[0-9A-Z]{16}|sk_live_[0-9A-Za-z]+|eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}|apiKey["'"'"']?\s*[:=]\s*["'"'"'][^"'"'"']+)' $B | sort -u
```
**Note:** minifiers store routes as concatenated string segments (e.g. `"account/payment/list"`), NOT full `/api/v2/...` URLs — so a naive `/api/v*` grep returns nothing. Grep for the **resource-word route strings** and prepend the base yourself.

**Lazy-loaded (async) chunks — don't stop at HTML-referenced bundles.** CRA/webpack SPAs reference only runtime+main+vendor in index.html; numbered async route chunks are named inside main.js's chunk map and loaded at runtime, so grepping only `/static/js/*.js` from the shell truncates route coverage to eager chunks.
```bash
grep -oE '[0-9]+:"[a-f0-9]+"' bundles/*main*.js        # {chunkId:"hash"} pairs
# reconstruct /static/js/<id>.<hash>.chunk.js, download each, re-run route/host/secret harvest
# asset-manifest.json (if present) lists them all -> hunt-source-leak
```

### 3. Establish a CONTROL — find an endpoint that IS gated
Before declaring anything vulnerable, send an unauthenticated request to an endpoint you expect to be protected, and capture what *correct* rejection looks like:
```bash
curl -s -X POST https://api.target.com/api/users -H 'Content-Type: application/json' -d '{}'
# secure → {"error":"Missing or invalid authorization header"} or HTTP 401
```
This is your differential. A sibling API (e.g. a second API host, or a different route group on the same host) is the ideal control — same stack, so a different response = real authz gap, not a quirk.

### 3b. Calibrate the JSON endpoint before calling it gated

A `200` on an SPA page route is not an auth result. Client-side routers often serve the same HTML shell for `/`, `/account/profile`, and `/account/info`; compare the body length or hash across three routes, and if identical, discard the page route as a health check.

Use the JSON XHR instead, and take its verb from the bundle's API object rather than guessing. Minified code keeps the map readable enough:

```js
fetchInitData:function(e){return a.A.post((0,o.dw)("initData.do"),e)},
userInfo:function(e){return a.A.get((0,o.dw)("user-info","v2"),e)}
```

Read the call site for required params: `common.userInfo({bindInfo:!0,oauthBindInfo:!0,securePhoneBindInfo:!0})`, an `appId` query value, or an app-id header such as `AppId-Mc`. A JSON `200` with `{"code":200,"message":"params missing"}` or `{"code":516,"message":"appId invalid"}` means the route is alive but under-specified, not dead. Add the missing params until the response becomes the auth rejection (`{"code":503,"message":"User not login"}` or HTTP 401). That rejection is the control you can trust.

Do not discover params by firing mutation endpoints; read the JS and calibrate on GETs. Once the GET rejects unauthenticated, replay it with two of your own sessions and compare body hashes. The `web-api-authz-matrix` skill's `ab-response-compare` reference has the verdict table.

### 4. Test each route family UNAUTHENTICATED, both methods
For every discovered route, send it with **no `Authorization` header** and compare to the control:
```bash
for r in <routes>; do
  curl -s -o /tmp/r -w "[%{http_code}] $r\n" -X POST -H 'Content-Type: application/json' -d '{}' "https://api.target.com/api/v2/$r"
done
```
Interpret:
- **`401`/`"Missing authorization"`** → gated (correct). Move on.
- **`200` with data** → unauthenticated data exposure. **Finding.**
- **`400 "field X is mandatory"`** → the route processed your request and reached *business-logic validation* without an auth check → **auth bypass; supply the field minimally to confirm.**
- **`200` + verbose DB/stack error** (e.g. `PROCEDURE db_x.sp_y does not exist`) → reached the data layer unauthenticated; also a SQLi-surface signal.
- **Mandatory fields named like `is_admin` / `is_internal` / `requested_by` / `role_id` / `account_type`** → **authorization derived from client-supplied parameters** — set the privilege flag and you self-elevate. Critical-class.

### 5. Pivot & prove (minimally)
- IDs returned by one endpoint (`account_id`, `order_id`, `deal_id`) are the keys the *other* endpoints consume — they prove the whole router is reachable, not just one route.
- Test `dev-`/`beta-`/`staging-` API variants — they frequently have weaker/disabled auth.
- Check the response headers: `Access-Control-Allow-Origin: *` compounds the issue (any web origin reads it from a victim's browser).
- **STOP at minimum-necessary proof.** A handful of records (or a `totalCount`) confirms the missing check. Do NOT enumerate the table — see `redteam-mindset` data-minimization boundary. The finding is the absent auth, not the data volume.

### Auth-gated bundles: read them from the browser

A whole app behind a login can 303 every `/_next/static/chunks/*.js` request to
`/sign_in`. `curl` then returns the HTML shell with HTTP 200 and a `.js` name,
which looks like "the bundle is not public" but is an auth gate on the asset
route. Check `Content-Type` and the first bytes; if it is HTML, fetch the
chunks from a browser tab that already has the session:

```python
# browser_exec, same origin as the app
js("""(async()=>{const urls=[...new Set(performance.getEntriesByType('resource')
  .map(r=>r.name).filter(n=>n.includes('/_next/static/chunks/')&&n.endsWith('.js')))];
  const out={}; for(const u of urls){const t=await (await fetch(u)).text();
  const m=[...new Set([...t.matchAll(/["'`](\\/api\\/[^"'`\\s]{1,120})/g)].map(x=>x[1]))];
  if(m.length) out[u.split('/').pop()]=m.slice(0,80);} return JSON.stringify(out);})()""")
```

Read the chunk text for:

- allowlist arrays such as
  `["/api/internal/tokens","/api/internal/auth/challenge/verify","/api/merchant/signup"]`
- header construction such as `x-<product>-account-id`,
  `x-<product>-merchant-mode`, `Authorization: Bearer`
- the RSC payload `self.__next_f.push`: route segments and component names, not
  the full route table
- `robots.txt` on the apex: checkout routes such as `/sessions/`,
  `/*/payments/*`, `/*/instructions/*`

A client-controlled account or mode header read from `localStorage` is a
tenant-boundary hypothesis. Test it with two accounts and report a 2xx with the
second account's data; never assume the header is validated from the code alone.

---

## What "the API behind the SSO login" really means

A common, dangerous architecture:
- `console.target.com` (the SPA) → login is **Entra/Okta/Google OAuth** (looks airtight).
- `api.target.com` (the backend) → some route groups enforce the bearer token, **some route groups forgot the middleware.**

The frontend login is theatre if the API doesn't independently validate the token on every route. Always test the API directly, bare, regardless of how locked-down the login UI is.

---

## Anti-patterns

- **"The app requires login, so the API must be protected."** No — test the API directly, unauthenticated. The whole point.
- **"curl got HTML instead of JS, so there are no bundles."** Check whether the
  asset route is auth-gated (a 303 to `/sign_in`, or an HTML content type on a
  `.js` URL); fetch the chunks from the browser session before declaring the
  bundle absent.
- **"`/account/profile` returned 200, so the API is open."** A client-side route
  can serve the same shell for every path. Compare body hashes across routes;
  the real endpoint is a JSON XHR with a distinct response.
- **"Minified bundle, can't read it."** You don't need to read it — grep it for hosts/routes/secrets. 5 minutes.
- **"`/api/v1/foo` returned 404, so no API here."** Wrong base or wrong method. Try `/api/`, `/api/v2/`, POST not GET, and the exact route strings from the bundle (Express's 404 echoes the path — use it to calibrate).
- **"AIza key found → critical secret."** Validate first — most are Maps/analytics keys (`CONFIGURATION_NOT_FOUND` on identitytoolkit = not Auth-enabled). Don't over-claim.
- **Dumping the whole dataset once you get a 200.** Stop at PoC. (`redteam-mindset`.)
- **Account-creation / write endpoints as "proof".** Read endpoints prove the auth gap without creating state. Never POST a `create`/`signup`/`upload` to "demonstrate" — that's a destructive write needing explicit per-action authorization.

---

## Related Skills & Chains

- **`hunt-api-misconfig`** — once the API is mapped, run the broader misconfig matrix (method tampering, mass assignment, JWT alg confusion) per route.
- **`hunt-idor`** — the `account_id`/`order_id` pivots feed straight into IDOR testing across discovered routes.
- **`web-api-authz-matrix`** — once a JSON XHR rejects unauthenticated, build the two-account object/role matrix; its `ab-response-compare` reference covers the metadata-only comparator.
- **`hunt-source-leak`** — sourcemaps (`*.js.map`) reconstruct original source for deeper route/secret extraction; same harvesting muscle.
- **`hunt-nextjs`** — for Next.js targets, layer the middleware-bypass (`x-middleware-subrequest`) and `/_next/data` route tests on top of this.
- **`redteam-mindset`** — the data-minimization boundary governs step 5: prove the missing check, don't exfiltrate the table.
- **`recon-scope-triage`** — verify the API host actually belongs to the target before testing (don't pop a same-named third party's API).
