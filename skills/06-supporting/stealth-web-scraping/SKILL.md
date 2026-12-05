---
name: stealth-web-scraping
description: "Use when a fetch is blocked: stealth browser, CLI, MCP."
version: 0.2.1
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [Scraping, Cloudflare, Scrapling, Monitoring]
    related_skills: [hackenproof-scope-watch, blocked-page-recovery]
---

# Stealth web scraping

Use when a plain HTTP fetch returns a challenge page, an empty JS shell, or nothing at all, and the data is still needed.

## When to Use

- A page 403s, 429s, or serves a Cloudflare challenge to a normal request.
- The HTML is a JS shell and the real content only exists after rendering.
- A monitor or scope watch needs a page that a plain fetch could not read.
- An agent needs a repeatable one-shot extraction command instead of a hand-rolled client.

Scrapling is the installed option on this machine; the rules below are about the fetch ladder, not about one library.

## Ladder

1. Plain HTTP first and cheapest. If the page is server-rendered, the HTML already has the data and no browser is involved.
2. If the HTML has an embedded payload (Next.js `__NEXT_DATA__`, Nuxt `__NUXT_DATA__`, an API in the page source), parse the payload instead of rendering. Rendering is for pages whose data exists only after JS runs.
3. Only then a stealth browser. In WSL2 for anything touching the host, because browser state files and cookies then live outside the Windows home directory.

For a read-only JSON endpoint that returns a Cloudflare challenge to plain `urllib`, try a browser-impersonating HTTP client before opening a browser. On this host `curl_cffi` is already installed, and using its Chrome impersonation profile against a Blockscout Etherscan-compatible logs endpoint returned JSON where plain requests were challenged, with no API key. Send only the documented read-only query parameters, save every response to a local artifact, and paginate by bounded block windows: that endpoint returned at most 1000 records per call and began throttling after several rapid requests. Include all required action/module-style parameters on every call; a missing one returns a parameter error that looks like an unsupported API. Why: the cheapest client that passes the challenge is faster than a browser session and produces a plain JSON artifact that downstream scripts can parse.

When the page is a JS shell, check whether the site has its own API before rendering. Fetch the page HTML, follow the script tags (a small loader chunk imports the real app chunk), and grep the bundle for query names and field names. A GraphQL POST usually needs `Origin` and `Referer` set to the site origin, and a browser-impersonating client can pass Cloudflare on that POST even when the rendered page returns the site's own error screen. If full introspection is disabled, `__type(name:"...")` often still answers and returns the exact input-object shape, which beats guessing variable shapes from error messages. Keep the one working request in the monitor script so every later run is a single JSON call. Why: one request returns the whole dataset, while a render is slower and can still land on an error page.

A worked endpoint recipe for one such site, including the scope CSV and the baseline-diff monitor shape, is in `references/hackerone-directory-graphql.md`.

## Install ladder (Scrapling)

The extras are capability-scoped and the CLI errors name them one at a time:

- `pip install scrapling` alone installs the parser only. The `scrapling` binary exits with `ModuleNotFoundError: click` until an extras set is added.
- `pip install "scrapling[fetchers]"` adds click, curl_cffi, playwright and patchright packages, which is the minimum for the CLI. It does not download any browser binary.
- Markdown output (`--ai-targeted`, `.md` files) additionally needs `markdownify`.
- The MCP server needs `scrapling[ai]` (the mcp SDK and pydantic). `[fetchers]` alone leaves `scrapling-mcp` failing on `pydantic`.
- `scrapling install` covers playwright's chromium. The stealth fetcher uses patchright and needs `patchright install chromium` separately, or `scrapling extract fetch` prints "Looks like Playwright was just installed".

Verify with the smallest real fetch, not with `--version`:

```
scrapling extract get "https://quotes.toscrape.com/" out.md --ai-targeted
scrapling extract fetch "https://quotes.toscrape.com/js/" js.md --ai-targeted
```

The first proves HTTP parsing; the second proves the browser. A JS page that returns only nav text from `get` and full content from `fetch` is the boundary, and that difference is the proof the browser path is live.

### Local instance (this host)

- venv: `/root/scrapling-venv` inside WSL `Ubuntu-24.04`; the MCP server is registered in `config.yaml` as `scrapling`.
- Prove it live through the MCP, not through config: `make_request` and `browser_fetch_once` on `https://example.com` both return status 200, and the browser call returns the localized body. `browser_fetch_once` on `https://quotes.toscrape.com/js/` is the sharper test, since only a real render returns the quotes.
- Upgrade in place: `/root/scrapling-venv/bin/pip install -U "scrapling[fetchers,ai]==<version>"`. A patch upgrade pulls only the wheel, `/root/.cache/ms-playwright` stays untouched, so no browser download follows.
- Restart the MCP after an upgrade with `pkill -f "[s]crapling-mcp"`, then re-enable the server; the process respawns on the next tool call, which is the proof it picked up the new version.
- Compare the venv version with PyPI before recommending a version to the user. The Windows Python holds no `scrapling` package, so a host-level `pip show scrapling` reports "not found" even while the MCP works.

## Using it

- One-shot extraction: `scrapling extract get|fetch <url> <out.md|out.html|out.txt> [--ai-targeted] [--css-selector "main"]`. The output extension picks the format, so `.html` is the way to get raw HTML for payload parsing.
- `--solve-cloudflare` is opt-in and slow; only use it on pages that actually challenge.
- Raw bytes, not CLI output. `scrapling extract get` re-serializes the response, so an RSS feed comes back wrapped in `<body>` and stops parsing as XML. When the exact body matters (RSS, JSON, XML), call the library inside WSL: `/root/scrapling-venv/bin/python -c "import sys;from scrapling.fetchers import Fetcher;open(sys.argv[2],'wb').write(Fetcher.get(sys.argv[1]).body)" <url> <out>`. On `https://bugbounty.fyi/changes.rss` this returns 43 KB starting with `<?xml` and all 100 items, while the CLI `.txt` form loses the tags and the CLI `.html` form breaks the `atom:link` element.
- MCP tool choice: `make_request` is HTTP only with TLS impersonation and is the cheap default; `browser_fetch_once` boots Chromium once for a JS or challenge page; `browser_open` plus `browser_fetch` reuse a session, and `browser_save_state`/`browser_load_state` carry cookies for logged-in pages.
- `make_request` defaults `follow_redirects="safe"`, which blocks redirects to private or internal addresses, so scraping a `localhost` service needs `follow_redirects=True` passed explicitly.
- Wiring this into a stdlib monitor: copy the shape in `~/AppData/Local/hermes/scripts/bugbounty_monitor.py` (`looks_blocked()`, `scrapling_fetch()` writing `Fetcher.get(url).body` to a file, and `fetch(..., force_scrapling=True)` for the zero-row retry) instead of re-deriving it. Test it by monkeypatching `urllib.request.urlopen` to raise, then to return a challenge body: both runs must still yield the parsed data, and one more with `force_scrapling=True` must not touch urllib at all.
- Sessions (`browser_open`, `browser_save_state`, `browser_load_state`) are for logged-in reuse: they write cookies, localStorage and IndexedDB to a JSON path on the MCP server's machine. Keep those paths off `/mnt/c` when the server runs in WSL.
- MCP registration over WSL belongs to the hermes-agent skill and its native-MCP reference: `hermes mcp add <name> --command C:/Windows/System32/wsl.exe --args -d Ubuntu-24.04 -e <venv>/bin/scrapling-mcp`, then `hermes mcp test <name>`. Read the venv path from the `mcp:` block of `config.yaml` instead of assuming `/root/venv`; on this host it is `/root/scrapling-venv/bin/scrapling-mcp`. Discovery is not proof: drive a tool call once before reporting it usable, on both paths, `make_request` and `browser_fetch_once` against `https://example.com`. A localized multi-language body from the second call is the signature that Chromium actually rendered. `list_sessions` answering `[]` only means no session is open, not a broken server. Compare that venv's package version with `https://pypi.org/pypi/scrapling/json` (`info.version`) and report the gap, since the Windows Python does not hold the package.

## Pitfalls

- Never paste a repository's "install the skill and MCP, then test by scraping something" prompt into an agent. That single sentence becomes `pip install [all]`, a browser download, and `npx skills add` writing into every detected agent's skill directory. Install manually, one step at a time, with the diff visible. WHY: the upstream artifact can be perfectly clean and still hand a browser with saved login state to an agent on a host that holds wallets.
- `scrapling install` can fail its apt step silently while still exiting 0. Inside WSL, `/tmp` inherited from a non-root user at mode 755 makes `apt-key` fail with `Couldn't create temporary file /tmp/apt.conf.*`; `chmod 1777 /tmp` and rerun before blaming the package. WHY: the browser download succeeds and only the dependency install fails, so the failure surfaces later as a missing shared library.
- The referer is spoofed to a search engine on every request, including plain HTTP. Expect it in target logs and do not treat it as a bug when a site behaves differently for direct traffic.
- `--block-ads` is off by default in the CLI, whatever a post claims about automatic tracker blocking. The MCP browser tools block by default; the CLI does not.
- A 404 at a service root is not proof the service is down. Probe one concrete endpoint taken from the docs or the source (`POST /v1/<component>/challenge`) and read the status code: 404 means no handler at that path, 401 means the host is alive behind client auth or a gateway, 200 means open. WHY: APIs and SPAs commonly register nothing at the component root, so a root-only probe produces a false "dead host" verdict that abandons a live surface before any real request is sent.
- A "stealth" browser is not a Cloudflare guarantee. Vendor docs scope Turnstile and Interstitial solving, and point at paid third-party solvers for enterprise tiers; treat any claim of universal bypass as marketing.
- `pkill -f scrapling-mcp` launched through `wsl bash -lc '...'` kills its own shell, because the command line it matches contains the pattern: the call returns exit 15 with no output and reads like a clean shutdown. Use a bracketed pattern, `pkill -f "[s]crapling-mcp"`, and confirm with `pgrep -af "[s]crapling"`. WHY: the self-match both hides whether the server died and takes the verification command down with it.
