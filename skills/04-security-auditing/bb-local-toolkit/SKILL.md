---
name: bb-local-toolkit
description: "Use for local bug bounty tool paths; routes to bug-bounty."
version: 2.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
sources: community, operator_experience
metadata:
  hermes:
    tags: [bug-bounty, tooling, paths, windows]
    related_skills: [bug-bounty, web2-recon, security-arsenal]
---

# Bug Bounty Local Tool Paths

This skill is the local-path companion to `bug-bounty`. The workflow lives in
`bug-bounty`; load it with `skill_view(name="bug-bounty")`. If it is missing,
ask the user to install it.

This file used to be a 1,559-line copy of `bug-bounty`, 97.7% identical. The
copy drifted and is retired. Only the host-specific path table remains.

## Verified on this host, 3 Dec 2026

Every path below was checked with `command -v` on this machine. These are bash
paths, which is the shell Hermes uses on Windows.

| Tool | Path |
|---|---|
| subfinder, httpx, dnsx, nuclei, katana | `/e/tools/bin/` |
| ffuf, dalfox, qsreplace, interactsh-client | `/e/tools/bin/` |
| trufflehog, gitleaks | `/e/tools/bin/` |
| echidna | `/e/tools/bin/echidna` |
| slither | `~/.local/bin/slither` |
| solc | `/e/tools/venv/Scripts/solc` |
| gau, anew | `~/bin/` |

Missing on this host: `assetfinder`, `gf`, `arjun`, `paramspider`, `kr`,
`cloudenum`, `sqlmap`, `subzy`, `semgrep`, `secretfinder`, `ghauri`.

## Wordlists and templates

- Wordlists: `$WORDLISTS`, default `~/wordlists`. It is not installed here.
  Clone SecLists first:
  `git clone --depth 1 https://github.com/danielmiessler/SecLists ~/wordlists`.
- Nuclei takeover templates: `~/nuclei-templates/http/takeovers/`, verified.
- The old `~/wordlists/burp-parameter-names.txt` and
  `~/nuclei-templates/takeovers/` paths were wrong for this host. The corrected
  commands live in `bug-bounty`.

## What to load

- Workflow, phases, payloads: `bug-bounty`.
- Live recon pipeline: `web2-recon`.
- Payload syntax and bypass tables: `security-arsenal`.
