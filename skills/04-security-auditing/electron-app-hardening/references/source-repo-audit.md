# Source-repo audit of an Electron app with a local daemon

Use when the app's source is public and the task is a security review or an
advisory candidate, not a fork. The deliverable is a small set of findings with
`file:line`, a precondition, and a fix, plus an honest list of surfaces that are
already closed. A null result is valid; an inflated hardening note is not.

## 1. Get the source without downloading the world

```bash
gh api repos/<owner>/<repo> --jq '{size,license,stars,created,pushed,size_kb:.size}'
gh api users/<owner> --jq '{login,type,created_at,public_repos}'
gh api "repos/<owner>/<repo>/releases?per_page=5" --jq '.[].assets[] | "\(.name)\t\(.size/1048576|floor)MB\t\(.download_count)"'
```

A full `git clone --depth 1` of a 100 MB+ repo can exceed a 3-minute timeout on
a slow link, because assets and docs dominate the pack. Use a blobless sparse
clone for the code only:

```bash
git clone --filter=blob:none --depth 1 --sparse <url> repo
cd repo
git sparse-checkout set src packages config test scripts
git rev-parse --short HEAD   # record the commit you audited
```

Root files (`package.json`, `SECURITY.md`, `electron-builder.yml`) come with the
cone. Leave `docs/assets` out; fetch individual docs from raw when needed:

```bash
curl -sL https://raw.githubusercontent.com/<owner>/<repo>/main/docs/plugin-security.md
```

Locate code without a full checkout:

```bash
gh api "search/code?q=repo:<owner>/<repo>+createPublicKey" --jq '.items[].path'
```

GitHub code search covers the default branch only and caps results, so treat an
empty result as "not found by this index", not proof of absence.

## 2. Read the boundary in order

| Surface | Typical files | What closes it |
|---|---|---|
| Daemon bootstrap | `src/daemon/server.ts` | Token from stdin or env then deleted; bind `127.0.0.1`; parent-death exit |
| Auth middleware | `app.ts` `onRequest` hook | Bearer compare with `timingSafeEqual`; explicit exempt routes with their own tokens; CORS allowlist; OPTIONS before auth |
| Window | `src/desktop/window.ts` | `sandbox`, `contextIsolation`, `nodeIntegration:false`; `will-navigate`; `setWindowOpenHandler`; runtime token only to a verified main frame |
| Preload | `preload.cts` | Allowlisted functions, not raw `ipcRenderer`/`fs`/`shell` |
| IPC handlers | `main.ts` | Per-channel `event.senderFrame === mainFrame` check; `handle()` passthrough is not a guard |
| Loopback servers | file/preview/plugin-ui servers | Unpredictable path token; `realpath` plus `relative()` check; refuse `.` segments; range handling |
| Archive extraction | `archive-extraction.ts` | Reject `..`, absolute, drive letter, backslash, symlink; exclusive create; entry and size caps |
| Plugin supply chain | `plugin-releases.ts`, `plugin-market.ts` | Signature verify with pinned keys, publisher allowlist, digest match, manifest id/version match, fail closed |
| Preview proxy | `preview-proxy.ts`, `preview.ts` | Target constructed as `127.0.0.1:<assigned port>`, never from project config |
| Child processes | `project-process.ts`, publish/preview spawn | Env scrub (`OHMYGAME_*`, `DAEMON_*`), whitelisted command, `shell:true` only for fixed strings |
| Telemetry | `analytics.ts`, `diagnostics.md` | Default state and the settings toggle that persists it |
| Updates | `updater.ts`, release workflow | Signed feed or integrity check; unsigned build warning |
| Plugin catalog | `config/preinstalled-plugins.json` | The actual plugin set and where each package is fetched from |

Read `docs/plugin-security.md`, `docs/diagnostics.md` and `SECURITY.md` before
calling anything a bug: they often name the accepted trust model, including
native plugins running without a sandbox and telemetry being opt-out.

## 3. Classify before writing

Three buckets, decided by reachability:

1. **Reachable by remote or imported data.** A cloud catalog field that becomes
   a window URL, an archive that sets a preview command, a game page that opens
   a popup. These are advisory candidates even at Low.
2. **Reachable only by a compromised renderer.** Missing sender checks, a
   permissive `openExternal`, a file open by renderer-supplied path. Hardening
   unless an XSS sink exists; map the sink first.
3. **By design.** Native plugin code, project build scripts, the agent's local
   tool access. Not findings; the product cannot do its job without them.

For every candidate record: precondition, impact, fix, validation status
(static or runtime). A missing `realpath` on a directory that only receives
extracted, symlink-free build output is a note with its precondition named, not
a finding.

## 4. Report shape

- Indonesian, casual register, no em-dash.
- One-line verdict first, then a finding table (finding, evidence `file:line`,
  impact), then a short "already correct" list with evidence so the null result
  is credible.
- State static versus runtime coverage. Do not imply a PoC ran when it did not.
- Check `SECURITY.md` for the disclosure channel. If the repo has no bounty
  program, say the reward is reputation before the user plans around a payout.
- End with three or four numbered next actions.

## 5. Runtime confirmation without rebuilding

Static evidence alone often gets "trusted local" or "by design". If the app
ships a packaged Electron build, its renderer is reachable over the Chrome
DevTools Protocol.

Quit every instance first, including the tray process, then launch with the
switch:

```bat
"%LOCALAPPDATA%\Programs\<App>\<App>.exe" --remote-debugging-port=9222
```

```bash
curl -s http://127.0.0.1:9222/json/list   # page target and its webSocketDebuggerUrl
```

Attach to the page target and evaluate in the main frame, which is what the IPC
sender check accepts:

```js
// Runtime.evaluate with awaitPromise: true, returnByValue: true
window.<bridge>.<method>("arg", "http://127.0.0.1:8080/")
```

Prove the effect from the target side, not from a screenshot: serve the loopback
URL and log `User-Agent`, `Sec-Fetch-Dest`, `Referer`, plus a JS beacon
(`fetch("/beacon")`). An Electron UA on the document request and a beacon from
page JS is the evidence. Node 22+ exposes a global `WebSocket`, so `/json/list`
to `webSocketDebuggerUrl` to `Runtime.enable` and `Runtime.evaluate` is a small
script with no dependencies; list targets again to see the new window.

- The switch is per process. Launching a second copy while the app is running
  hits the single-instance lock and silently drops it.
- Evaluate in the main frame. An iframe target fails sender checks that the
  main frame passes.
- The port is loopback-only while the app runs; close the app after.
- If the release build blocks the switch, build from source
  (`bun run dev:desktop`) and use DevTools; say which path produced the
  evidence.
- Do not call it reproduced until the server log shows the request. A window
  that opens but never requests the URL is a different bug.

## 6. Advisory submission

Check that the SECURITY.md link actually accepts outside reports before sending
the user there:

```bash
gh api repos/<owner>/<repo>/private-vulnerability-reporting --jq .enabled
```

`true` means `/security/advisories/new` works for a non-maintainer. If it is
false and SECURITY.md has only a TODO for an email, the repo has no working
channel; say that instead of pointing at a dead form.

Use `templates/github-security-advisory.md`. One report should carry the
strongest reachable finding and mention related Low issues as hardening; two
thin Low advisories read worse than one credible report. Give every candidate a
CVSS 3.1 vector and score, and label static versus runtime in the body.

## Pitfalls

- Do not judge code quality by stars. Stars front-run adoption; sum release
  `download_count` and quote it beside the star count.
- Do not audit only `src/`: `config/preinstalled-plugins.json` and
  `electron-builder.yml` reveal the real plugin supply chain and packaging.
- Do not call a documented behavior a vulnerability. The stronger the threat
  model in `docs/`, the more likely a finding is already accepted design.
- Do not report a Low as Medium to make the audit look productive. The user
  submits advisories; an inflated severity gets rejected and costs credibility.
- Do not promise a bounty. Open-source agent apps usually run a GitHub security
  advisory channel with no payout.
