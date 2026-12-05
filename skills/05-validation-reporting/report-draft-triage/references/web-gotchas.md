# Web and API class gotchas

Reference for `report-draft-triage`. For each class: **minimum proof** (what the
PoC must show), **common N/A** (patterns that get auto-closed), **overclaim
traps** (claims that need extra evidence). Apply only the section matching the
claimed class.

Ported from the YesWeHack `claude-kit` `gotchas` skill (GPL-3.0-or-later),
framing removed. Smart contract classes live in `evm-gotchas.md` and
`solana-gotchas.md`.

---

## XSS

**Minimum proof**
- JS execution on the target origin (`alert(document.domain)` proves it).
- Injection context stated: HTML body, attribute, JS, CSS, URL, JSON.
- Type stated: reflected, stored, DOM.

**Common N/A**
- `alert(1)` on a `null` origin, a sandboxed iframe, or a `data:` / `blob:` URL.
- Self-XSS.
- HTML injection without JS execution, unless tied to a real attack.
- XSS through a renderer the target does not actually use.
- `javascript:` href that needs the victim to paste a URL manually.

**Overclaim traps**
- Session theft claimed while the cookie is `HttpOnly`.
- Account takeover without a PoC that takes over an account.
- CSP bypass without the CSP header and the bypass technique shown.

---

## SQLi

**Minimum proof** (one of)
- Data extraction: a sentinel value, table name or DB version returned.
- Time-based: a controlled `SLEEP(n)` with several runs at varying `n`.
- Boolean-based: a controlled true/false oracle with a response differential.

**Common N/A**
- A WAF blocked the payload and the report calls that confirmation.
- An error message mentioning SQL with no controlled injection.
- A generic 500 on a quote character.
- A leaked DB banner with no injection proven.

**Overclaim traps**
- "Full database compromise" without dumping a controlled sentinel row.
- Escalating into destructive post-exploitation to prove reach. A sentinel, a
  controlled delay or a boolean oracle is enough. Dumping the DB, `xp_cmdshell`
  or `INTO OUTFILE` is damage, not proof, and usually a rules breach.

---

## SSRF

**Minimum proof**
- An inbound request observed on a hunter-controlled endpoint, with the log.
- Blind SSRF: time-based confirmation across multiple controlled hosts.
- Reach demonstrated: internal hostname, cloud metadata, localhost service, or
  protocol smuggling (`file://`, `gopher://`, `dict://`). A collaborator hit
  alone is not enough.
- Response data exfiltrated when claimed.

**Common N/A**
- DNS resolution only, which proves a lookup, not a request.
- Blind SSRF to an attacker domain with no reach. Webhooks, link previews and
  image proxies legitimately make outbound requests.
- SSRF to public domains only.
- Blocked by WAF, library or network policy.

**Overclaim traps**
- "Cloud metadata access" without the metadata response body.
- "Internal network scan" with no successful internal hit.
- Blind SSRF rated High or Critical with no demonstrated reach. It is Low or a
  non-finding.

---

## IDOR / BOLA

**Minimum proof**
- Two hunter-controlled accounts, A and B.
- A reads, modifies or deletes a resource belonging to B.
- The response carrying B's data is shown, with B's identifier visible.

**Common N/A**
- Sequential ids with no evidence of actual access.
- Reading your own data through another id.
- Resources that are public by design.
- Admin endpoints reachable only by admins.

**Overclaim traps**
- "Mass account takeover" without the takeover primitive on B.
- Cross-tenant impact inferred from one account that was never tested.
- A non-guessable identifier (UUIDv4, HMAC, long opaque token) scored as if the
  ids were enumerable. If an attacker cannot discover the id at scale, score
  `AC:H` and say where the id would come from.

---

## CSRF

**Minimum proof**
- A working PoC page that, visited by an authenticated victim, performs the
  sensitive action.
- The action is sensitive: a state change, privilege grant or data modification,
  not logout and not search.
- SameSite status verified. `Lax` blocks most cross-site POSTs; the PoC must work
  despite it.

**Common N/A**
- CSRF on logout, search or another low-impact action.
- "No CSRF token present" with no exploitation.
- `SameSite=Lax` or `Strict` blocking the request.

**Overclaim traps**
- Account takeover via CSRF without a chain that takes over.
- Rating by mechanism instead of by the forced action. A reversible low-value
  state change is Low even with a perfect PoC. High needs an email or password
  change, a fund transfer, a privilege grant or data deletion.

---

## RCE

**Minimum proof** (one of)
- In-band command output (`id`, `whoami`, `hostname`).
- An out-of-band callback carrying a payload-specific marker.
- The injection point and payload shown literally.

**Common N/A**
- Suspicious behaviour on payload submission with no execution.
- A stack trace mentioning `system()` or `exec()`.
- Theoretical RCE through a dependency with no reachability in the app's code
  path.

**Overclaim traps**
- "Full server compromise" without the privilege level. Prove execution with a
  harmless marker and stop. Do not pivot, escalate, move laterally or read other
  users' data. Report the primitive and describe impact without exercising it.
- Code injection in a sandboxed context called RCE (a sandboxed template engine
  or browser-side eval).

---

## SSTI

**Minimum proof**
- Template syntax confirmed (`{{7*7}}` returns `49`, `<%=7*7%>` returns `49`).
- Engine identified.
- Sandbox escape shown if the engine is sandboxed.
- For RCE impact, the RCE minimum proof applies.

**Common N/A**
- Literal reflection of `{{7*7}}` with no evaluation.
- Math evaluation in a sandboxed expression engine with no escape path.

**Client versus server**
- `{{7*7}}` returning `49` in Angular or Vue is CSTI, not server-side SSTI. Its
  impact is XSS. Report it as XSS and prove JS execution.

---

## XXE

**Minimum proof**
- An external entity defined and resolved.
- File read: a known file's content returned.
- Or OOB: a callback carrying file content base64'd or as a named entity.

**Common N/A**
- The parser accepts external DTD references but does not resolve entities.
- An error mentioning entity processing with no controlled read.

**Do not**
- Demonstrate impact with an entity-expansion bomb. That is a DoS, excluded by
  most programs. Prove XXE with a controlled read or an OOB callback.

---

## Open redirect

**Minimum proof**
- One URL that redirects to a hunter-controlled domain.
- The mechanism sits on a security-relevant path: auth callback, OAuth
  `redirect_uri`, password reset, login flow.
- A chain showing real impact, such as OAuth token theft.

**Common N/A**
- Redirect on a non-sensitive path with no chain.
- Redirect requiring the victim to paste a URL.
- Same-origin redirects.

**Overclaim traps**
- Claiming token or code theft through a `redirect_uri` you cannot PoC. If the
  real consent flow is unavailable to you, the ATO chain is theoretical and not
  replayable. Report only the redirect you can prove and say the chain is
  unverified.

---

## Auth bypass

**Minimum proof**
- A specific endpoint or flow reached without the required auth state.
- The endpoint is sensitive: admin, paid feature, another user's data.
- The bypass mechanism shown: request manipulation, missing header, modified
  parameter, parser confusion.

**Common N/A**
- Data also available unauthenticated by design.
- Test credentials the program intentionally exposes.
- Documented public endpoints.
- Reaching a protected route that only renders the client shell. Loading `/admin`
  and seeing the SPA is not a bypass; the API behind it still returns 401 or 403.
  Show a protected action or protected data actually returned.

---

## Information disclosure / secret leak

Covers secrets in JS bundles, comments, API responses, git and config exposure,
and secrets hardcoded in mobile apps.

**Minimum proof**
- The exact location: file, URL, decompiled path.
- The secret is still valid: one authenticated call succeeds with it, with the
  secret redacted in the report.
- The concrete access it grants.

**Common N/A**
- Public or publishable keys meant for the client: Google Maps browser keys,
  Firebase `apiKey` config, Stripe `pk_...`, Sentry DSNs, reCAPTCHA site keys,
  analytics tokens. These ship in the client by design. A leak is a finding only
  if you prove a non-intended capability, and then the finding is that
  capability, proven separately.
- Expired, revoked or rotated credentials.
- A key present in the JS with no test that it is live or privileged.
- Placeholder and test values (`sk_test_...`, `changeme`, documented samples).

**Overclaim traps**
- Reporting the presence of a secret as impact. Impact is what the secret does.
- Treating any long random string as a leaked secret without identifying what it
  authenticates.

---

## Race condition

**Minimum proof**
- A broken invariant under concurrency: the same operation in parallel produces a
  result impossible sequentially (a one-time coupon applied N times, a balance
  credited twice, a single-use token consumed twice).
- The concurrency method and request count stated: single-packet attack, Turbo
  Intruder, parallel clients.
- Before and after state shown, including the persisted post-state.

**Common N/A**
- "Sent 100 requests, several succeeded" with no broken invariant.
- Duplicate submissions on an idempotent endpoint.
- Response-time jitter mistaken for a race.
- A rate-limit bypass with no state impact, which is a rate-limit finding and
  often out of scope on its own.
- Hammering that degrades the service, which is DoS.

**Overclaim traps**
- Double-spend or balance inflation from two 200 responses with no persisted
  state change.
- One lucky duplicate reported as reliable exploitation. State the win rate.
- Scaling the burst to thousands to prove it. A small burst that breaks the
  invariant is the proof; volume past that is abuse.

---

## CORS misconfiguration

**Minimum proof**
- The response reflects an attacker-controlled `Origin` in
  `Access-Control-Allow-Origin` **and** returns
  `Access-Control-Allow-Credentials: true`.
- The endpoint returns session-authenticated sensitive data tied to the victim's
  cookies.
- A PoC page on the attacker origin doing
  `fetch(url, {credentials:'include'})` that reads the victim's actual data.

**Common N/A** (where most CORS reports die)
- `ACAO: *` without `ACAC: true`. The browser refuses credentials to a wildcard
  origin, so no credentialed read is possible.
- Reflected origin returning only public data.
- `ACAC: true` with a fixed, trusted origin.
- Preflight reflecting the origin while the actual request does not, or the body
  carrying nothing sensitive.
- "`null` origin allowed" with no working sandboxed-iframe PoC.
- A bearer-token API. CORS reflection does not hand over the token.

**Overclaim traps**
- "Account takeover via CORS" with no page that reads victim data. Name the
  endpoint and show the data.
- High from header reflection alone. No credentialed sensitive read means no
  impact.

---

## Path traversal / LFI

**Minimum proof**
- A file outside the intended directory retrieved with its content shown.
- The exact parameter and payload, including the encoding that worked (`../`,
  `%2e%2e%2f`, `....//`, absolute path, null-byte truncation).
- Traversal and LFI kept distinct. If code execution is claimed, show the
  executed output.

**Common N/A**
- Reading a file inside the served directory, which is by design.
- `403`, `404` or `500` on `../` payloads. An error is not a read.
- Filename reflected in an error with no content.
- A non-sensitive file with no security value.
- A payload the framework or WAF normalized. Show it resolving to content.

**Overclaim traps**
- "Arbitrary file read equals RCE" without a proven include-and-execute
  primitive.
- "Any file on the server" inferred from one `/etc/passwd`. State what the
  process user can actually read.
- Dumping many files or other users' data to prove reach. One representative
  sensitive file is the proof; mass exfiltration is damage.

---

## Class not listed

Apply general PoC and impact rigor. The report should explain the class and its
impact model in the first paragraph, because the triager will not have a
class-specific mental model to fall back on.
