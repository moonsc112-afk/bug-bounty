# ASM scan to bounty shortlist

An external attack-surface scanner (a subfinder + naabu + httpx wrapper, an ASM
dashboard, or a home-made recon pipeline) produces a host inventory, not a hunt
list. This file is how to run one against a web bounty scope and turn its output
into conditions a human can verify. Worked example: frogscope, but the rules hold
for any host:port scanner.

## 1. One program, one store

- One targets file per program, one store per program, one timestamped output
  folder per run. Never mix two programs in one database, or the diff compares
  unrelated hosts.
- Keep the store copy in the run folder. Run N+1 is only useful if run N is still
  there to diff against.
- Folder shape that works: `targets.txt` (comments stripped), `scan.log`,
  `report.md`, `report.html` (offline), `assets.xlsx`, `shortlist.md`,
  `store.sqlite`, `README.txt` with run key, profile, rate and target count.
- The operator's kit that implements this layout may already exist under
  `Documents/`; check before rebuilding it.

## 2. Before the first packet

- Scope file only lists assets named in the program, one per line, `#` comments.
  A wildcard in the program is not a wildcard in your file.
- Set a per-host rate limit (default 25/s is polite; drop it when the program
  caps lower).
- Large scopes hit the scanner's host-confirmation threshold and cancel under a
  non-TTY shell. Pass the approve-hosts value explicitly instead of discovering
  it from an empty scan log.
- Record the authorisation confirmation in the run README. The scanner stores a
  checkbox, not proof.

## 3. What the scanner can and cannot see

The model is host:port, not URL.

- Only the root path of each open port is probed. A login at `/login`, an admin
  panel at `/admin`, or a `.env` at `/.env` is invisible unless a collector was
  pointed at it.
- A collector CSV with several paths per port usually collapses to one endpoint
  per host:port, and the last row can win: a 404 can overwrite the login page
  and silently delete the finding. Feed bare `host:port` lines, one row per port.
- No crawling, no CVE matching, no injection testing. The output is exposure
  surface: panels, defaults, certificates, dangling DNS, disclosures.

## 4. Shortlist before reading findings

Raw findings are one row per rule per host. One unauthenticated Jenkins becomes
three rows; one certificate becomes four. Collapse before triage:

- Keep the exposure families: takeover, management console, panel exposure,
  disclosure, remote access. Add `AUTH_OVER_PLAINTEXT`, `DIRECTORY_LISTING`,
  `ERROR_DEBUG_PAGE`, `DEFAULT_INSTALL_PAGE` when the program pays for them.
- Drop the posture bulk by default: `NO_WAF`, `HSTS_MISSING`,
  `VERSION_DISCLOSURE`, `EOL_*`, `SHARED_INFRA`, `API_SURFACE`,
  `NONSTD_PORT_LIVE`, `UNPROTECTED`, `PLAINTEXT_NO_UPGRADE`, and
  `ORIGIN_REACHED_DIRECTLY` unless the program pays for WAF bypass.
- Group by (host, condition). Merge `MGMT_CONSOLE_*` with all `PANEL_*_EXPOSED`
  into one "exposed panel" row that keeps the rule list as evidence. Merge
  `TAKEOVER_*` with `DANGLING_A_RECORD`. Drop `DISCLOSURE_MEDIUM` when the same
  host already shows the specific `DIRECTORY_LISTING` or `ERROR_DEBUG_PAGE`.
- Pull evidence from the finding's own detail: the exact endpoint list, panel
  product/group, and the field that matched (`body_preview`, `auth_required`,
  `takeover_grade`). A condition without an endpoint and a matched field is not
  verifiable.
- Print what was suppressed, with counts. The user needs to know the filter is
  a filter, not the whole result.

## 5. The number to quote

Compute the ratio, not the total. Group findings by family and state how many
survive a paid-impact filter against the posture bulk. In one real run 108 of
151 findings (72 percent) were protection, encryption, and hygiene posture, and
four rules alone produced 59 percent of the rows. A raw count says "the target
is noisy"; the filtered count says whether the tool shortens the hunt.

## 6. Verify each condition before drafting

| Condition | Must prove | Stop line |
|---|---|---|
| DNS takeover candidate | CNAME reaches a provider and the provider serves its unclaimed-resource page | never claim or register the name |
| Exposed panel | dashboard content readable without login and belongs to the target | never submit credentials |
| Plaintext auth | the form posts credentials over HTTP, not a static page | no credential replay |
| Information disclosure | the response body is target data, not a stock page | no bulk download |
| Directory listing | internal file names present | take one name as evidence |
| Debug page | stack trace leaks path, version, or secret | no forced errors beyond one request |

The validation bar is unchanged: HTTP 200 is not a finding. Show data read or
state changed inside scope, with a saved raw response and its hash.

## 7. Continuous value is the diff

Schedule a second run and read "what changed" instead of rescanning by eye. New
host or panel is a lead; a vanished host is not. Do not recompute a run's diff by
hand: the presence history is append-only, and replaying it marks new assets as
returned.
