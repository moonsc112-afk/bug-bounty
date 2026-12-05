---
name: session-crosscheck
description: Use when cross-checking past sessions for stale claims.
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [SessionAudit, Research, Verification]
    related_skills: [bugbounty-target-selection, grounded-citations]
---

# Session Cross-check

## When to use

User says "cross cek sesi <target>", "cek cross sesi", or asks whether an earlier session's claims are still true. The target is often a vendor or program name that has appeared in several sessions. Also load for a progress check ("cek sampai mana progres <target>"), where the question is what the engagement has completed, not whether one claim is true. Also load for orientation asks about the tool's own history ("sesi apa ini sebelumnya", "which session was I in", "list sesi aktif"); those need enumeration only, no claim verification.

Scope boundary: this skill owns the generic cross-check. For Bugcrowd-specific DOM and chart extraction, per-target charts and rolling stats, load the `bugbounty-target-selection` skill and its `bugcrowd-brief-verification.md` reference, sections 1-4 and 6-7, after the generic steps. Do not duplicate those steps here.

## Workflow

1. Discover sessions with `session_search(query="<target>", limit=10, detail="full")`. Also browse recent sessions when the target is ambiguous or abbreviated; a zero-hit query can be a typo ("djj" for DJI), so infer the target from the recent session titles before concluding there is no history.
2. Read the source session whole, or scroll around the matched message. Extract every factual claim: program terms, reward tiers, scope, CVE ids, incident details, dates, and URLs.
3. Verify against primary sources only: official program pages, NVD or CVE records, vendor advisories, and the original news article. Treat aggregators as leads, not sources. Check whether the policy URL moved.
4. Classify each claim as verified, stale, wrong, or missing. Missing is often the important part: a rule change the old session never saw.
5. Write `<target>-crosscheck-<YYYY-MM-DD>.md` in the audit workspace with: source sessions and verdict, verified table, corrections (one heading each, old claim versus current fact), revised hunt plan, and sources.
6. If venue tables exist (CSV, MD, HTML), update the target row. Back up first. Verify with `csv.reader` that every row matches the header width, `json.loads` the HTML data block, and render the HTML locally to confirm the row.
7. Reply in the user's language, results first, no em-dashes, short numbered options at the end.

## Progress audit variant

When the ask is how far an engagement got:

1. Inventory the target workspace before session search: `STATUS.md` or `engagement-status.md`, `findings/`, `report/`, newest `PASS*`/`pass*` files, `result.json`, `VERDICT*`.
2. Build a done / negative / open ledger from those artifacts. Treat a one-line status as stale until the newest pass file agrees.
3. Verify only the live claims that decide the verdict: scope count, repo HEAD, disclosure state, and the current program page.
4. Write `<target>-progress-<YYYY-MM-DD>.md` with the ledger, evidence paths, and a short numbered next-step list. Record denominators in the ledger: roots verified versus roots without calldata, vaults listed versus live vaults outside the scope table. "Tested" without a denominator is not progress.
5. Reply results first, then the ledger, then the menu.

## History enumeration variant

When the ask is orientation, not verification ("sesi apa ini sebelumnya", "which session was I in", "ringkas sesi aktif"), enumerate and stop. Do not start claim checks; the user is picking a session to resume.

1. `session_search()` with no args browses recent sessions, but previews are empty (`"..."`) for many URL-titled sessions. It cannot answer this ask alone.
2. Read the state DB directly: `%LOCALAPPDATA%\hermes\state.db`, table `sessions` (`id, title, started_at, last_activity_at, message_count`) joined to `messages` (`session_id, role, content, timestamp`). Timestamps are epoch seconds.
3. Derive the topic from the first and last `role='user'` message per session, not from the title. Titles are truncated URLs or the first prompt verbatim, so they say nothing about what the session became.
4. Strip attached-context blocks (`--- Attached Context ---`, `@url:` wrappers) and cut to ~110 chars before quoting.
5. Reply as a numbered table: start time, topic, message count, `@session:default/<id>` link. Number the rows, the user answers menus by number. Drop `Subagent:` and cron rows unless they are the point; they bury the real work.
6. Close with 2-3 numbered next steps (summarize all, resume one by number, start fresh).

Full queries and trap list: `references/session-db-queries.md`.

## Pitfalls

- `session_search` truncates long messages. If a claim is cut off, say so. Do not guess the remainder.
- A discovery hit can be a context-compaction summary, not the original claim. Open the session and the program's own announcement list; the summary often omits the rule change that changes the verdict.
- Aggregators can be months stale and claim "amounts not published" while the official page has full tables.
- One program can have several reward tables (web versus device or app). Never apply a device cap to a cloud finding.
- Policy changes often live in announcements, not the main guidelines page. Check the announcement list and its dates.
- A correction is not done until every generated copy is patched. Grep the whole venue directory for the old value and the old phrasing, including hidden and gitignored files. The same row often appears in the canonical MD, CSV, HTML data block, and deep-dive CSVs; search each artifact for the literal old string, not just the file that first showed the row.
- A CVE surfaced by a search snippet can belong to a different vendor. Open the CVE record and check the affected product before repeating it under the target's name.
- A firmware fix claim needs the package, not the release note. Decrypt or unpack the build and verify the vulnerable sink still exists; a newer version can carry the same code. If the artifact is unavailable, mark the status unverified, not fixed.
- Tables rendered as images need vision analysis or browser image extraction.
- CSV files may already be malformed from unquoted commas. Confirm against the backup, fix the quoting, then assert every row width.
- Do not rewrite a CSV with `DictWriter` when the header has a trailing empty column. It shifts rows. Patch the line or repair the header first.
- A blank `session_search` preview does not mean an empty session. Browse mode returns `"..."` for URL-titled sessions; read `state.db` or open the session before telling the user there is no history.
- The current session is itself a row in `state.db`, titled with the user's live prompt and carrying a `message_count` that already includes the running turn. It is not an earlier session that asked the same question; exclude it by id.

## Verification

- Read back every file written.
- Parse CSV and JSON, assert row widths.
- Render HTML locally and query the target row text.
- Cite the exact section or announcement date for each correction.
