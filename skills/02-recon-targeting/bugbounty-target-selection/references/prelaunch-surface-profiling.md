# Pre-launch surface profiling (no program yet)

Use when the operator shares a product, app, or company URL and no bug bounty
program exists. Goal: a durable, evidence-backed profile and a cheap watch, with
zero testing against live user data. Everything here is passive or one-off
public GETs.

## Order of work

1. Confirm no program exists, and record how you checked.
2. Inventory DNS, certificates, mail posture and domain timeline.
3. Separate edge from origin (CDN, load balancer, auth service).
4. Fingerprint the identity provider, site builder and form backend.
5. Write the hypotheses with the test each one needs, ranked by impact.
6. Write the boundary section (what you did not touch, and why).
7. File it under `E:/audit/<target>/`, then numbered watch triggers.

## 1. Program absence

- `https://hackerone.com/<team>`, `https://bugcrowd.com/<program>`,
  `https://immunefi.com/bug-bounty/<slug>/`.
- `/.well-known/security.txt`, `/security`, `/responsible-disclosure`,
  `/vulnerability-disclosure` on each host.

A missing security.txt is a fact about disclosure readiness, not a bug. Search
engine absence is not proof of absence: write "no program found (search, not
definitive)" and move on.

## 2. Certificate transparency

```python
import json, urllib.request
UA = {"User-Agent": "Mozilla/5.0"}
def get(u, t=25):
    r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t)
    return r.status, r.read(500000).decode("utf-8", "replace")
st, body = get("https://crt.sh/?q=%25.example.com&output=json")
subs = set()
for row in json.loads(body):
    for n in row.get("name_value", "").split("\n"):
        n = n.strip().lower().lstrip("*.")
        if n:
            subs.add(n)
print(sorted(subs))
```

CT lags by days. A host that resolves on a certificate issued this week can be
absent from the log entirely, so follow any resolved subdomain with
`openssl s_client -connect <host>:443 -servername <host> | openssl x509 -noout
-subject -issuer -dates -ext subjectAltName` before concluding there is nothing
there.

## 3. DNS and mail posture

```python
import json, urllib.request
def doh(name, typ="A"):
    u = f"https://dns.google/resolve?name={name}&type={typ}"
    j = json.loads(urllib.request.urlopen(
        urllib.request.Request(u, headers={"User-Agent": "recon"}), timeout=12).read())
    return j.get("Status"), [(a.get("type"), a.get("data")) for a in j.get("Answer", [])]
```

Sweep a bounded candidate list (15 to 40 names): `auth`, `api`, `app`, `login`,
`sso`, `id`, `account`, `console`, `admin`, `portal`, `dashboard`, `status`,
`docs`, `developer`, `sandbox`, `staging`, `demo`, `m`, `link`, `go`, `learn`,
`support`, `help`, `careers`, `investors`, `blog`, `cdn`, `assets`, `mail`.
Report only the hits. A hit is a surface; a miss is not evidence of absence.

Always read `TXT` and `_dmarc`: SPF, DMARC policy, and, most usefully,
third-party verification records. Prefixes such as `google-site-verification`,
`anthropic-domain-verification`, `atlassian-domain-verification`,
`MS=`, `facebook-domain-verification`, `stripe-verification`,
`apple-domain-verification` name vendors the product page never mentions. Treat
the named vendor as inference about the stack, not as a claim about architecture.

## 4. Domain timeline

```python
# RDAP, no API key
# https://rdap.verisign.com/com/v1/domain/<domain>
```

Read `registration`, `expiration`, `last changed` and registrar. An old brand
domain with a recent `last changed` plus a young product domain is a rebrand
trail: find the previous brand name and profile both hosts, because the older
domain may still serve the same build and older hostnames may still resolve,
regardless of registrar.

## 5. Edge versus origin

Read response headers before reading the page:

| Signal | Means |
|---|---|
| `Via: 1.1 *.cloudfront.net`, `X-Amz-Cf-Pop`, `X-Cache` | CloudFront in front |
| `Server: awselb/2.0` | an AWS ALB origin behind the CDN |
| 200 with `Content-Length: 0` | edge answered, origin root has no route |
| `X-Cache: Error from cloudfront` | origin 4xx/5xx, not an edge 404 |

## 6. Identity provider fingerprint

Do not attempt a login. A single unauthenticated GET identifies most providers:

| Probe | Result | Provider |
|---|---|---|
| `GET /login` | 302 `/error?error=Client+does+not+exist`, header `x-amz-cognito-request-id` | Amazon Cognito Hosted UI |
| `GET /authorize` | 302 `/error?error=Required+parameters+missing` | Cognito |
| `GET /realms/<r>/.well-known/openid-configuration` | JSON issuer | Keycloak |
| `GET /oauth2/default/.well-known/openid-configuration` | JSON issuer | Okta |
| `GET /u/login` | Auth0 style login | Auth0 |
| `GET /.well-known/openid-configuration` | JSON | generic OIDC, read `issuer` |

What to write down for later, not test now: allowed `redirect_uri` patterns,
grant types (implicit versus code with PKCE), self sign-up enabled, MFA policy,
account enumeration through sign-up and forgot-password errors, unverified email
change, and the recovery path. Recovery matters most for products that promise
"no seed phrase": identity recovery is then the wallet's weakest link.

## 7. Site builder and form backend

Pull the page, list its JS, then read the bundles as text:

```python
import re, urllib.request
UA = {"User-Agent": "Mozilla/5.0 Chrome/131"}
def get(u, t=30):
    r = urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t)
    return r.status, r.read(4000000).decode("utf-8", "replace")
st, html = get("https://www.example.com/")
assets = sorted(set(re.findall(r'(?:src|href)="(/assets/[^"]+\.js)"', html)))
blob = "".join(get("https://www.example.com" + a)[1] for a in assets)
for pat in [r'https://[a-z0-9.\-]+\.supabase\.co', r'sb_publishable_[A-Za-z0-9_\-]+',
            r'https://[a-z0-9.\-]+\.lovable\.app', r'VITE_[A-Z_]+']:
    print(pat, sorted(set(re.findall(pat, blob)))[:10])
```

Interpretation:

- `VITE_SUPABASE_URL` plus `sb_publishable_*` means the marketing form writes to
  Supabase through Lovable Cloud or a similar builder. The publishable key is
  meant for browsers, so its presence is not a vulnerability.
- `GET <project>.supabase.co/rest/v1/` with that key: 401 means the schema is not
  anonymously enumerable; 200 returns an OpenAPI document listing tables. Listing
  table names is the limit. Do not query rows.
- A `*.lovable.app` host hotlinked for images or video is a builder preview still
  serving assets. Note it; do not treat it as production.
- Analytics IDs (`G-...`) and verification records are inventory, not findings.

## 8. Other passive sources

- `https://api.github.com/orgs/<org>` then `/repos?per_page=100`: an org with no
  public repos and no public members is still worth recording.
- `robots.txt`: `Disallow:` lines can name internal routes (`/full`, `/admin`).
- `sitemap.xml`: the real page inventory.
- LinkedIn slugs, press releases, and the funding announcement: entity, stage,
  investors, and sometimes the previous brand name.
- App store search: verify the DEVELOPER, not the name. A same-name package can
  belong to an unrelated company in another country. If the listing 404s, do not
  invent a store presence.

## 9. Hard boundaries

- No `SELECT`, no `count`, no CSV export from any table holding users, leads,
  KYC, or balances.
- No sign-up, password reset, OTP, or login attempt.
- No client-id, tenant, or user enumeration.
- No fuzzing or burst traffic; keep every probe a single GET.
- If the operator later obtains authorization, get the scope in writing and
  route on-chain assets through `chain-scope-guard`.

## 10. File skeleton

1. Snapshot: entity, address, leadership, funding, product, stage, token status.
2. Timeline: previous brand, domain dates, funding date, partnership dates.
3. Verified assets table: one row per asset with the exact evidence.
4. Architecture as claimed, with a layer diagram and the public source for each claim.
5. Hypotheses ranked P1/P2/P3, each with the component and the test.
6. Recon actually run.
7. What was deliberately not run, and why.
8. Monitoring triggers.
9. Disclosure status, channels, and a ready-to-send outreach note.
10. Verdict: payable today or not, and what converts it.
11. Appendix: re-verification commands.

## 11. Watch triggers

Storefront or app launch; SDK and sandbox; docs or developer portal in CT; bug
bounty or security.txt; on-chain deployments tied to the parent ecosystem; new
custody or venue partnerships; security and wallet engineering job posts; public
repos appearing. A two-week manual check is enough; if a cron monitor is wanted,
watch stable bytes and emit only on transition so an unchanged tick stays silent.
