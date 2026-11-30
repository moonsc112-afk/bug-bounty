# Local stealth browser stack (Scrapling)

Escalation route for a page the hosted rungs cannot render: JS-only bodies,
Cloudflare Turnstile/Interstitial, or sites where Jina and `web_extract` both
return nav-only chrome. The stack runs the browser locally (WSL on this host)
and is callable from the agent as an MCP server, so repeated fetches cost one
tool call instead of a manual browser session.

The library is Scrapling (BSD-3, `D4Vinci/Scrapling`). Its own packaging is
split across extras, and getting that wrong is the main source of wasted
installs.

## Extras ladder (install only as far as needed)

| Goal | Install | Failure if skipped |
|---|---|---|
| Parsing only | `pip install scrapling` | no CLI at all; `scrapling` exits with "install with any of the extras" |
| CLI + HTTP fetch | `pip install "scrapling[fetchers]"` plus `markdownify` | a `.md` output path raises `Markdown conversion requires the "markdownify" package` and points at the `[rag]` extra, which is not the lean fix |
| MCP server | `pip install "scrapling[ai]"` | server exits on import with `ModuleNotFoundError: No module named 'pydantic'` even though `[fetchers]` installed cleanly |

`scrapling install` downloads the Playwright chromium build, NOT the stealth
browser the fetcher actually uses. Run `patchright install chromium` after it
(a few hundred MB). Skipping it makes every stealth fetch print "Playwright was
just installed or updated" and produce nothing.

In WSL, if the browser dependency step fails with apt lines like
`Couldn't create temporary file /tmp/apt.conf.*` and GPG verification errors,
`/tmp` is not world-writable: `chmod 1777 /tmp` and re-run. This is a
permissions fault in the distro, not a broken package.

## Proof the browser is actually rendering

A JS page through the HTTP fetcher returns a small nav-only body (a couple of
hundred bytes: menu links, no content). The same URL through the browser
fetcher returns the full rendered content. Use that byte delta as the check; a
exit code of 0 and a saved file prove nothing on their own.

```bash
# HTTP fetcher (no browser)
scrapling extract get "https://quotes.toscrape.com/js/" out.md --ai-targeted   # ~200 B, nav only
# Stealth browser fetcher
scrapling extract fetch "https://quotes.toscrape.com/js/" out.md --ai-targeted  # full content
# Precision extraction
scrapling extract get "<url>" out.md --ai-targeted --css-selector "main"
```

The plain fetcher also spoofs `Referer: https://www.google.com/` (visible in
its log line), so do not read that header as something the page sent.

## Registration as an MCP server (WSL-hosted)

Register the WSL venv binary, not a Windows copy, so the browser and its cache
stay out of the home directory that holds wallet and key material. The command
must avoid a bare `--` separator (see `hermes-agent`'s
`references/native-mcp.md`): use wsl's `-e` form.

```bash
hermes mcp add scrapling --command C:/Windows/System32/wsl.exe \
  --args -d Ubuntu-24.04 -e /root/scrapling-venv/bin/scrapling-mcp
```

Discovery reporting 17 tools is transport proof only. Drive one real
`tools/call` before calling it usable (`make_request` with
`{"url": ..., "extraction_type": "markdown"}` returns JSON with `status` and
`content`; `browser_fetch_once` on a JS URL is the browser proof).

## Tool surface and where it can reach

17 tools in four groups: HTTP (`make_request`, `open_request_session`,
`session_make_request`), browser sessions (`browser_open`, `browser_fetch`,
`browser_fetch_once`, `close_session`, `list_sessions`), page reads
(`browser_extract`, `browser_screenshot`, `browser_observe`), and interaction
(`browser_actions`, `browser_evaluate`, `browser_network_requests`,
`browser_network_request`).

Three carry real weight beyond reading:

- `browser_save_state` / `browser_load_state` read and write Playwright state
  JSON (cookies, localStorage, IndexedDB) at a path the caller chooses, on the
  machine running the server. Keep the server in WSL and never point state at
  `/mnt/c/...`, which is the one route back to the Windows home directory.
- `browser_actions` clicks, fills and submits; on a logged-in session it can
  perform account actions, so keep monitoring runs read-only.
- `browser_network_request` returns request headers and response bodies,
  including `Authorization` values, from captured traffic.

Scraped content is sanitised for prompt injection (hidden elements,
`aria-hidden`, templates, zero-width characters, HTML comments) only while
`main_content_only` stays at its default of true.
