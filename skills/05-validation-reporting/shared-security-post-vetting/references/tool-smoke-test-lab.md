# Tool smoke-test lab

For a shared security tool whose verdict hinges on whether it works: run it
against a local app whose bugs you planted yourself, then score detection
against that ground truth. Level of effort: one stdlib server, one venv, one
scan. Do this before writing any "50+ checks" or "professional reports" line
into a verdict.

## 1. Target app (stdlib only)

Canonical implementation: `scripts/lab_target.py` (`--port`, `--base`, `--slow`,
`--sql-error`). It is the recipe below, already parameterised. Verify it with
`scripts/lab_verify.py` (13 checks), and prove the whole harness with
`scripts/selftest.py` before you trust any verdict it helps produce.

A `ThreadingHTTPServer` on `127.0.0.1:8899` with one handler, plus a request log
(`method`, `path`, user agent) so coverage can be counted independently of the
tool's own counters.

| Endpoint | Ground truth | Why it is planted |
|---|---|---|
| `/` | links to every endpoint | crawl seed |
| `/search?q=` | reflected XSS, raw echo | reflection detector |
| `/sql?id=` | error-based SQLi, returns a DB error string on a quote | error-signature detector |
| `/user?id=` | IDOR, no auth, different body per id | object-level authz |
| `/download?file=` | path traversal, `os.path.join(base, name)` with no normalisation | traversal detector |
| `/redirect?url=` | open redirect, 302 to any URL | redirect detector |
| `/about` | static, not vulnerable | false-positive probe |
| `/slow` | always sleeps 5s | timing detector false-positive probe |

Keep the bug count small and labelled. Six classes is enough to separate a
working scanner from a reflection matcher.

Rules that make the run honest:

- Every response omits CSP/HSTS/X-Frame-Options, so a header check has a known
  true positive rather than an ambiguous one.
- The `/slow` endpoint is the timing-injection probe. A time-based detector that
  fires there without a baseline measurement is reporting endpoint latency.
- Log every request. The tool's "URLs discovered" counter is a self-report.

## 2. Config for a no-AI minimal run

Patch the shipped example config instead of hand-writing one, so required keys
stay present:

- Flip every `enabled: true` inside the provider block to `false`.
- `payload_generation.use_ai: false` (the static payload path must work alone).
- Replace `enabled_checks` with a short subset: sqli, xss, path traversal, lfi,
  open redirect, idor.
- `quick_scan: false` (quick mode scans only the seed URL).
- `default_format`/`formats` to JSON only.
- `verify_ssl: false` for a local http target.

## 3. Running it (WSL from Windows)

Shortcut: `python scripts/lab_verify.py --spawn --port 8899 --base /root/lab`
starts the target, checks all 13 ground-truth behaviours, and reports which one
broke. Use the commands below when you need the target to stay up for a scanner.

Write a runner script and launch it, do not inline a long pipeline:

```bash
# script lives in the Hermes scratch dir, addressed as /mnt/c/... from Linux
wsl.exe -d <distro> -u root -- bash /mnt/c/Users/<u>/.../run.sh > "C:/Users/<u>/.../run.log" 2>&1
```

Command-form rules that cost real retries:

- The `>` redirect is applied by the Windows-side shell (git-bash), so its target
  must be a native `C:/...` path. A `/mnt/c/...` redirect target resolves under
  the Git install and fails with "No such file or directory".
- Arguments inside the string are parsed by Linux, so paths passed there are
  `/mnt/c/...` or `/root/...`.
- Multi-line Python, heredocs, and `$vars` do not survive `wsl.exe ... bash -lc
  "..."`. Write the script to the scratch dir once and call it by its `/mnt/c`
  path.
- `subprocess.run(..., shell=True)` on Windows runs `cmd.exe`, so `find` and
  `grep` are the Windows binaries and return empty or wrong output. Use the
  terminal tool's git-bash for those greps, or do the text work in Python.
- Long `pip install` runs: `terminal(background=True)` on a `set -x` script that
  logs to a file, then poll the log. `process_manage(wait)` is clamped around
  180s, so a poll loop is more reliable than one blocking wait.
- Put the venv on the WSL ext4 filesystem (`/root/<lab>/.venv`), not under
  `/mnt/c`, or imports and installs crawl.

## 4. Reading the result

Report JSON keys worth parsing: `target`, `discovered_urls`, `vulnerabilities`,
`severity_summary`, `duration`. Per finding: `severity`, `type`, `url`,
`parameter`, `payload`, `evidence`.

```python
import json, glob
d = json.load(open(sorted(glob.glob("reports/*.json"))[-1]))
for v in d.get("vulnerabilities", []):
    print(v.get("severity"), v.get("type"), v.get("url"),
          v.get("parameter"), str(v.get("evidence"))[:100])
```

Score sheet to fill before writing the verdict:

| Planted class | Detected | Severity | Evidence quality |
|---|---|---|---|
| reflected XSS | yes/no | | string only, or request/response |
| error-based SQLi | yes/no | | duplicates? |
| IDOR | yes/no | | does it compare another account? |
| path traversal | yes/no | | file content or status only |
| open redirect | yes/no | | Location followed? |
| missing headers | yes/no | | |

Also record: total findings, duplicate count per finding, request count, and
whether the report carries the raw request that produced each finding.

### Harness gotchas that cost reruns

- Put the traversal target file OUTSIDE the app's base directory. A secret
  written next to the app is readable without any traversal, so a 200 proves
  nothing and a correct app still fails the check. Write it one level up and
  request `../name`, then confirm the in-base read and the out-of-base read
  return the same 200 but different content.
- `urllib.request.urlopen` follows 302 automatically, so an open-redirect
  assertion sees the final 200 and no `Location`. Use an opener whose
  `redirect_request` returns `None`, then assert `302` plus the header value.
- Serve the seed URL with a parameter (`/?q=hello`) when the crawl only keeps
  discovered links. With a bare `/` in `quick_scan` the scanner can test only
  the seed and still print success.
- Classify the finding mix before scoring detection. On a stdlib lab, missing
  header checks fire once per URL per header and can be 90%+ of the output;
  report the real-finding ratio, not the raw total.

## 5. What the score means

- A detector that flags IDOR on any `200`, or compares only response length
  deltas, produces leads. Say so; do not upgrade it to "finds IDOR".
- Five identical criticals on one parameter means the dedupe pipeline does not
  collapse findings even when `dedupe: true` is set.
- Findings with only a string `evidence` field cannot go into a bounty report.
  The tool output is a lead generator, and the verdict should say that.
- Zero findings on the planted target, with exit 0 and a success banner, is a
  failure report. Grep the run log for the swallowed exception and quote
  `file:line`.

## 6. Wrapper tools: verify the analysis core without the network engine

A tool that shells out to other people's binaries (subfinder, httpx, naabu,
nmap, tlsx) divides cleanly, and the cheap half is the half worth scoring
first.

1. Venv on ext4, `pip install -e ".[dev]"`. A wrapper needs only two or three
   pure-Python deps, because the heavy work is subprocess calls and rules read
   from YAML.
2. `pytest -o addopts="" -q --tb=no -p no:cacheprovider` for one summary line;
   clearing `addopts` stops a project-mandated `-ra` from burying it. Expect
   the live-scan tests to skip on missing binaries: count the skips and report
   the live path as unverified rather than failed.
3. Drive the committed demo dataset end to end: `init`, `ingest
   examples/<sample>.csv --project demo --label ci`, `findings --limit 500
   --json`, `report`, `export-html`. Then check the export is self-contained:
   `grep -oE '(src|href)="https?://' out.html | wc -l` must be 0.
4. Run one live command with no binaries present and quote its error. This is
   the fresh-box result and it belongs in the verdict either way.
5. Read the Dockerfile `ARG`/`COPY` lines for which binaries ship and at what
   pin. Degrading gracefully in code is not the same as being installed.
6. Never run a handler that calls `input()` in a non-TTY shell, and never read
   `$?` after a pipe.

Score sheet for an ASM-class tool:

| Claim | Evidence to demand |
|---|---|
| counts services, not rows | sample rows in to endpoints out, exclusion classes named |
| no version-banner severity | grep the scoring module for CVSS/version mapping, read where `confidence` is set |
| honest about blind spots | `rules coverage`/`doctor` listing inert rules and missing fields |
| runs offline | exported HTML with zero external URLs |
| safe by default | loopback bind, auth on every route, constant-time key compare |

Label every number as coming from the demo dataset: it demonstrates the engine,
not real-world precision.

## 7. Live-scan path: reproducible gotchas

Once the Go/ProjectDiscovery binaries are installed, these four traps cost
reruns every time they are rediscovered:

1. **Redirect stdin.** PD tools read stdin even with `-list`/`-host`, and a
   `Popen` without `stdin=DEVNULL` inherits a pipe that never EOFs. Symptom: a
   scan sits at `resolving_targets` for minutes with `dnsx` alive at 0% CPU.
   Prove it with `timeout 15 dnsx -l ip.txt -ptr ... < /dev/null` (fast) versus
   the same command without the redirect (hangs). Report the `Popen` line.
2. **First httpx run pulls a model.** httpx v1.10.0 downloads ~9 MB from
   `huggingface.co/datasets/happyhackingspace/dit` to `~/.dit/model.json` before
   its first probe. On a box with slow or blocked HF access the first probe
   stalls; a second run is fast. Check the file's presence before timing a scan.
3. **A wrapper that ingests URLs collapses paths.** Feed its own scan output and
   keys look like `host:port`. Feed a hand-made httpx CSV with `-path` and every
   path on one port folds into a single endpoint, with the last row's title
   winning (a 404 can overwrite a login page). Feed bare `host:port` lines and
   one row per port, otherwise the key becomes `http://host:port:port`.
4. **Diff state is append-only.** Calling `diff_runs` twice for one run appends
   presence twice, turning genuinely new assets into `returned` and `added` to
   0. Read the persisted `runs.diff_json` instead of recomputing.

Also: an ingest gate may refuse a file written seconds ago as "still running"
(`--allow-incomplete` to override), and a static port-category list can label
origin ports 8080/8443 as `cloudflare_alias` on a target with no CDN.
