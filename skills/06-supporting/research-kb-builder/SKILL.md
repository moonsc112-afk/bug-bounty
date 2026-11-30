---
name: research-kb-builder
description: "Use when building a local KB from X threads and repos."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
tags: [research, knowledge-base, github, x, bug-bounty]
metadata:
  hermes:
    tags: [research, knowledge-base, github, x, bug-bounty]
    related_skills: [github, grounded-citations, finding-validation-gate]
    category: research
---

# Research KB builder

Turns a shared X thread plus a GitHub link into a verified local knowledge base, and a repeatable reverse-engineering workspace for EVM/Solana bounty work.

## When to Use

- The operator shares an X/Twitter thread pointing to a GitHub org, repo list, or article collection.
- A claim like "34 repos, +20k stars" needs verification before being repeated.
- Linked articles must become local, searchable markdown rather than bookmarks.
- A repeatable RE workspace is needed for EVM/Solana bounty findings.

## Core rules

1. Treat the tweet's numbers as claims. Recount with `gh api` before repeating them.
2. Keep heavy data on the E: drive on this host. Keep C: lean.
3. Pass native Windows paths (`E:/...`) to native programs. An MSYS `/e/...` path handed to Python resolves to `E:\e\...` and creates stray folders.
4. Verify every extraction. A file-size histogram reveals silent extraction failures that a success counter will not.
5. Never auto-delete a Hermes profile used for an experiment. Leave cleanup to the operator.

## Step 1: read the whole X thread

- `web_extract` on the status URL. When it redirects to an X Article, the result is truncated and a footer names the cache file holding the full text.
- Read the omitted middle with `read_file` at the footer's offset. The actual method sits in the middle chapters, not in the intro.
- Capture replies separately. Replies often carry the sharpest criticism (noise, false positives, speed), which is useful context.

## Step 2: audit the GitHub org with gh

```bash
gh api "users/OWNER/repos?per_page=100&type=owner&sort=updated" \
  --paginate \
  --jq '.[] | [.name, (.stargazers_count|tostring), (.size|tostring), (.updated_at[0:10]), (.description // "")] | @tsv'
```

Save the raw JSON too and derive tables from it in Python. Never hand-sum stars or hand-count repos. Check whether repos are self-contained docs or only link hubs: a 47-line README with 32 outbound links is an index, not a cheatsheet. Check for a single repo dominating the star count, and for forks passed off as originals.

## Step 3: clone selectively

- `git clone --depth 1` into `E:/security-kb/...`. Skip oversized image bundles and state that decision in the index.
- If checkout fails on NTFS because a filename contains `<` or `>`, keep the repo but extract its zipball with sanitized names:

```bash
gh api repos/OWNER/REPO/zipball --output E:/.../repo.zip
```

Then extract with Python `zipfile`, replacing `[<>:"|?*\x00-\x1f]` with `_` in each path component.

## Step 4: fetch linked articles and verify the extraction

- Extract unique article URLs from the cloned README files into JSON.
- Batch `web_extract` with 5 URLs per call inside `execute_code`, and write files with plain Python `open()` rather than one `write_file` tool call per article. This avoids tool-call limits.
- Always inspect the resulting size distribution. `web_extract` can return nav-only markdown for some WordPress sites. A median around 5 KB with several sub-1 KB files means extraction failed.
- Fallback: fetch raw HTML with `urllib` plus a browser user-agent and extract the `entry-content` block. Use `scripts/extract_entry_content.py` from this skill. Set `FETCH_TIMEOUT=60` and retry transient timeouts; keep the old file if the retry fails.
- Record source URL and fetch date as HTML comments at the top of every saved article. Build an `ARTICLES.md` index from those headers.

## Step 5: build the index

Generate `INDEX.md` from the saved JSON with Python: sort by stars, dedupe, sum totals, and attach a hand-curated relevance column. State plainly when a collection has zero coverage of the operator's actual domain; do not imply otherwise to be encouraging.

## Step 6: install reverify only as a pattern source

```bash
export UV_CACHE_DIR=E:/tools/uv-cache
uv venv E:/tools/venvs/reverify
uv pip install --python E:/tools/venvs/reverify/Scripts/python.exe 'reverify[full]'
E:/tools/venvs/reverify/Scripts/reverify.exe backends
```

Smoke test with a claims JSON containing one true and one deliberately false claim; expect `VERIFIED` and `REFUTED`, and a non-zero exit. Do not wire its MCP server into Hermes without a separate explicit decision. Its engines target PE/ELF/Mach-O, not EVM bytecode, so the transferable part is the loop: claim, deterministic check, receipt, ledger.

## Step 7: RE workspace template

Create `target.md`, `evidence/`, `findings.md`, `unknowns.md`, `dead_ends.md`, `spec.md`, `build/`, `tests/`, `review.md`, `AGENTS.md`. Require `spec.md` before any PoC. Require a negative control: the PoC must fail against a patched copy of the contract. Require held-out fork states. Record findings as Observed / Inferred / Unknown with a tx hash or block attached. Add a generator script so each new target is one command.

## Step 8: persistence experiment when asked

- Create an isolated profile: `hermes profile create NAME`.
- Plant three synthetic facts: one in `profiles/NAME/memories/MEMORY.md`, one in a skill body, one in a scratch file.
- Run one-shot fresh sessions with `hermes -p NAME -z '...'` and instruct the model not to call tools unless testing on-demand reads.
- Mutate the memory and the scratch file, then repeat. Tool results do not survive a fresh session; file and memory contents do, but only memory is injected automatically.
- Leave the test profile in place and report its name for the operator to delete.

## Verification checklist

- Repo count and star total recomputed from the API JSON.
- Every cloned directory exists and has a measured size.
- Article count equals the URL count, with zero failures after retries.
- Median article size is plausible for full text, not navigation.
- Smoke test shows both a `VERIFIED` and a `REFUTED` verdict.
- Generator smoke test creates a complete target folder.
- Default profile memory untouched after any profile experiment.
