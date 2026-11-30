---
name: stealth-web-scraping
description: "Use when a fetch is blocked: stealth browser, CLI, MCP."
version: 0.1.0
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

## Using it

- One-shot extraction: `scrapling extract get|fetch <url> <out.md|out.html|out.txt> [--ai-targeted] [--css-selector "main"]`. The output extension picks the format, so `.html` is the way to get raw HTML for payload parsing.
- `--solve-cloudflare` is opt-in and slow; only use it on pages that actually challenge.
- Sessions (`browser_open`, `browser_save_state`, `browser_load_state`) are for logged-in reuse: they write cookies, localStorage and IndexedDB to a JSON path on the MCP server's machine. Keep those paths off `/mnt/c` when the server runs in WSL.
- MCP registration over WSL belongs to the hermes-agent skill and its native-MCP reference: `hermes mcp add <name> --command C:/Windows/System32/wsl.exe --args -d Ubuntu-24.04 -e /root/venv/bin/scrapling-mcp`, then `hermes mcp test <name>`. Discovery is not proof: drive `tools/call` once before reporting it usable.

## Pitfalls

- Never paste a repository's "install the skill and MCP, then test by scraping something" prompt into an agent. That single sentence becomes `pip install [all]`, a browser download, and `npx skills add` writing into every detected agent's skill directory. Install manually, one step at a time, with the diff visible. WHY: the upstream artifact can be perfectly clean and still hand a browser with saved login state to an agent on a host that holds wallets.
- `scrapling install` can fail its apt step silently while still exiting 0. Inside WSL, `/tmp` inherited from a non-root user at mode 755 makes `apt-key` fail with `Couldn't create temporary file /tmp/apt.conf.*`; `chmod 1777 /tmp` and rerun before blaming the package. WHY: the browser download succeeds and only the dependency install fails, so the failure surfaces later as a missing shared library.
- The referer is spoofed to a search engine on every request, including plain HTTP. Expect it in target logs and do not treat it as a bug when a site behaves differently for direct traffic.
- `--block-ads` is off by default in the CLI, whatever a post claims about automatic tracker blocking. The MCP browser tools block by default; the CLI does not.
- A "stealth" browser is not a Cloudflare guarantee. Vendor docs scope Turnstile and Interstitial solving, and point at paid third-party solvers for enterprise tiers; treat any claim of universal bypass as marketing.
