---
name: llm-audit-benchmark
description: "Use when building an LLM audit benchmark."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [llm, benchmark, smart-contract, code4rena, evaluation, research]
    related_skills: [audit-competition-hunt, llm-fuzz-harness-eval, opportunity-vetting]
---

# LLM Audit Benchmark Construction

Build a reproducible benchmark that measures whether an LLM agent can find
high-severity vulnerabilities in real audit codebases, using public findings as
ground truth. The deliverable is a runnable harness plus a verified case set,
not a slide deck.

## When to Use

- Building preliminary evidence for a research grant or program application.
- Measuring recall, precision, and cost of an LLM audit agent on real code.
- Scaling a small prototype to 60 to 100 cases across EVM and Solana.
- Do NOT load for hunting a live bounty (use `audit-competition-hunt`) or for
  comparing fuzzing harnesses (use `llm-fuzz-harness-eval`).

## 1. Source cases from public contest findings

Code4rena is the best public source because the report pins the audited commit.
The contest platform may be inactive, but its historical repos and reports
remain a stable, public corpus. The code repo and the findings repo are usually
SEPARATE:

- Code repo: `code-423n4/<year>-<month>-<project>`. It often contains only
  `4naly3er-report.md`, not the judged findings.
- Findings repo: `code-423n4/<year>-<month>-<project>-findings`, with
  `report.md` and a `data/` directory of submissions.

Enumerate the org with `gh api "orgs/code-423n4/repos?per_page=100&page=N"`
(N=1..3), filter by year, and pair each code repo with its `-findings` repo.
Small code repos (under about 15 MB) keep cloning fast.

Parse `report.md` by its section structure:

- `# High Risk Findings (N)` starts the high-severity section.
- Each finding starts with `## [[H-xx] title](issue-url)`.
- The body usually carries a code link:
  `blob/<40-char-sha>/<path>#L<start>-L<end>`.

Parser: `scripts/parse_code4rena_report.py <report.md>` prints every high
finding with its title, issue URL, commit, file, line range, and function names.

When a finding has no blob link, recover the location from the body: grep for
`src/...sol` and for function names in backticks, then confirm them in the code
repo. A report can name the vulnerable function without ever linking the file.

Prefer same-language cases. A Solidity/Stylus finding whose evidence is a Rust
signature mismatch is unfair if the harness only indexes `.sol` files; either
drop it or include both languages in scope and in the prompt.

## 2. Pin every case and verify it

A case is one ground-truth finding. Required fields:

```json
{
  "id": "project-h01",
  "repo": "code-423n4/2024-08-project",
  "commit": "<40-char-sha>",
  "local_path": "raw/code/2024-08-project",
  "scope": ["src"],
  "severity": "High",
  "title": "...",
  "file": "src/Vault.sol",
  "function": "withdraw",
  "line_start": 120,
  "line_end": 150,
  "aliases": {"functions": ["withdraw"], "files": ["src/Vault.sol"]},
  "summary": "two sentences on the exploit path",
  "source": "https://github.com/code-423n4/.../issues/N"
}
```

Clone at the exact SHA, not the default branch:

```bash
git init -q "$dir"
git -C "$dir" remote add origin "https://github.com/<repo>.git"
git -C "$dir" fetch -q --depth 1 origin "<sha>"
git -C "$dir" checkout -q FETCH_HEAD
```

If the SHA fetch fails, fetch `--depth 200` and check out the SHA. Code4rena's
repos accept an unadvertised SHA in most cases.

Verify before scoring, and fail the build on any error:

- `git rev-parse HEAD` equals the pinned commit.
- The ground-truth file exists and is inside the declared scope.
- `line_start` and `line_end` are within the file.
- The named function appears inside that range.

One ground truth per case makes any other real bug a false positive. That is
acceptable for a prototype; label the metric as a lower bound on precision and
plan a multi-label, two-reviewer expansion for the paper-grade set.

## 3. Build the harness

Minimum viable structure:

- `cases.json` plus a case loader that walks the scope and excludes `test/`,
  `tests/`, `lib/`, `script/`, `out/`, `cache/`.
- Two modes: a tool loop (`list_files`, `read_file`, `search`,
  `submit_findings`) and a full-context baseline that concatenates the scope
  under a character budget.
- Provider layer that speaks OpenAI-compatible chat completions, plus a mock
  provider, an oracle provider that returns the ground truth, and a noisy
  oracle that adds one deliberate false positive.
- Scoring that requires a file match plus one of: function match, line-range
  overlap, or title/summary token Jaccard at least 0.30.

Useful scoring details:

- Normalize paths to lowercase, strip `./`, and accept a path suffix match so
  `Vault.sol` matches `src/Vault.sol`.
- Match a function through aliases, because a report may call it
  `liquidateWithReplacement` while the code names it `executeLiquidate`.
- Require severity High or Critical for the primary recall; keep a separate
  `location_recall` that counts a right file and function with a wrong severity.
- Count unmatched candidates as false positives, including duplicates of a
  matched finding. Report false positives per KLOC.
- Sum KLOC per case for case-weighted cost, and dedupe by repo for
  `unique_kloc`. Do not present the case-weighted sum as unique code.
- Cost per valid finding = provider cost divided by high-severity true positives.

## 4. Validate in this order

1. `verify`: every case passes the commit, file, range, and function checks.
2. Oracle provider: recall 1.000, precision 1.000.
3. Noisy oracle: recall 1.000, precision 0.500, exactly one false positive per case.
4. Mock provider: recall 0.000 and no phantom matches.
5. Unit tests for matcher edge cases: wrong file, wrong function, missing lines,
   medium severity, fenced JSON, bare list JSON.
6. A real model, only when an API key is available.

Never present the oracle, noisy, or mock runs as model results. Label them
"harness validation" and leave the real-model table empty until a provider has
actually run. If no key is present, say so and ship the runnable command rather
than inventing numbers.

## 5. Provider notes

- Kimi: base URL `https://api.moonshot.ai/v1`, key `MOONSHOT_API_KEY` or
  `KIMI_API_KEY`. `kimi-k3.1-pro` fixes `temperature` at 1.0 and rejects an
  explicit value, so omit the parameter for Kimi. It supports a 1M-token
  context, tool calling, a batch API at 60 percent of the standard price, and
  context caching.
- Any OpenAI-compatible endpoint works; pass `--base-url`, `--model`, and the
  key through the environment. Never paste a key into chat or a helper script.
- Record prompt and completion tokens from the provider's `usage` field. If a
  provider omits usage, report cost as unknown instead of guessing.

## 6. Deliver a reproducible package

- Keep code under `E:/audit/<benchmark-name>` on this host, not on C:.
- Zip the harness, cases, results, tests, README, and a `scripts/fetch_cases.py`
  that clones each unique pinned repo. Exclude `raw/` and `__pycache__/` from the
  zip; the fetch script recreates the repos.
- README must carry: case table, quick start (`fetch_cases.py`, `verify`), the
  scoring definition, the validation table, and an explicit limitations section
  (one ground truth, read-only static analysis, no real-model baseline yet).
- For the user's application kit, put the proposal, outreach email, and form
  answers in `Documents/kimi-for-science/` or the matching program folder, each
  as its own markdown file with its own `MEDIA:` line.

## Pitfalls

- The main Code4rena repo often has no judged findings. Pair it with the
  `-findings` repo before concluding the contest has no report. WHY: the code
  repo is the audit target, while the findings repo is the assembled result.
- A finding body can omit the blob link. Grep the report for `src/...sol` and
  backticked function names, then confirm the symbol in the code repo. WHY: a
  missing link is not a missing finding.
- Do not include a cross-language finding whose second language is outside the
  indexed scope. The agent cannot see the mismatch and the case is unsolvable
  by construction. WHY: a Solidity-only harness cannot read the Rust signature
  that proves the bug.
- Do not claim a real-model baseline from oracle or mock output. WHY: those
  providers return the answer key or nothing, and the resulting table is
  meaningless to a reviewer.
- On Windows, native Python does not resolve MSYS paths like `/e/audit`. Use
  `E:/audit/...` in Python, `git -C`, and zipfile calls. WHY: the MSYS mount
  path is a shell convenience, not a Win32 path.
- Keep the benchmark read-only unless the case explicitly ships a runnable
  PoC. Compiling every repo turns a reasoning benchmark into a toolchain
  benchmark and multiplies setup failures. WHY: the LLM contribution is
  reading and hypothesis formation, not dependency installation.
- Generate `cases.json` from a Python script written with `write_file`, not from
  a shell heredoc. Natural-language summaries contain apostrophes and quotes
  that terminate a quoted heredoc mid-file and leave a truncated manifest.
  WHY: the case file is the single source of truth for verification, scoring,
  and the final zip, so a parse failure there invalidates every later step.

## Reporting preferences

- Chat in casual Indonesian, no em-dash, and close with numbered next-step
  options.
- Quote the harness validation separately from model results.
- State plainly when there is no API key or no real run; offer the exact
  command and the option to run it once the user supplies a key through the
  environment.
