---
name: sherlock-report-packaging
description: Use when packaging a bounty report for Sherlock submission.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [sherlock, bounty, report, packaging]
    related_skills: [report-writing, finding-validation-gate]
---

# Sherlock report packaging

## When to Use

- a report draft is final and about to be pasted into a Sherlock submission form;
- the form shows a "No code block yet" badge, or the PoC lives in a gist, an attachment, or a local path;
- the report's numbers must be reconciled against a census, scan, or run log before submit.

Goal: the file on disk, the numbers in it, and the text in the form are the same thing, and the PoC survives the paste.

## Pre-flight

1. Fence map: list every line starting with ``` and confirm an even count, all at column 0, and that each opening fence has a language where it matters (`ts`, `rust`, `text`).
2. PoC rule: Sherlock requires the PoC as a fenced code block **inside** the report body. A gist, an attachment, or a path to a local file does not count, and the form badge stays red. If the report only cites `E:/audit/...` paths and log blocks, append the harness source as an appendix plus the exact run command and fixture layout.
3. Quoted output must match a real run line-for-line, in order. Build the block by copying lines out of the log file, never by retyping from a rendered chat or document view, which silently drops characters (a missing closing parenthesis, a lost `(reset?)` suffix). Extract the block, compare it against the fresh log's plain lines (skip timestamped and `LOG` lines), and fail loudly on any mismatch.

## Number audit (do this before polishing prose)

Every quantity in the report must be recomputable from the artifact it cites. Write a script, do not eyeball:

- load the artifact JSON, recompute counts and sums, print them next to the report's claim;
- recompute the expression, not only the printed total: a correct-looking result can carry a wrong multiplier (for 5 bps the factor is `9995/10000`, not `9950/10000`), so print the formula and the computed value from the same script;
- check the snapshot identity: slot, blockTime, file mtime. A report routinely cites an older scan than the file on disk now holds; if so either update the numbers to the artifact or regenerate at the cited slot, never leave both;
- watch for subset ambiguity: a sentence like "their combined debt is X" after naming two overlapping sets needs both totals spelled out;
- a global negative ("every market has `open_window = 0`") must be recomputed from the same artifact and scoped to the set actually enumerated; count the exceptions before writing "every", because one live counterexample converts a supported claim into a credibility loss;
- recompute period/total rows after any edit and assert the strings are gone from the file.

## Packaging

- Copy to `<name>-submission.md` with LF endings and verify sha256 equality with the source.
- Generate a copy widget (see `templates/copy-widget.html`) so the operator copies raw markdown, fences intact. Store widgets in a durable path such as `E:/audit/_widgets/`; the scratch cache is pruned after about 24 hours idle and rendered chat text loses the fences.
- Title = the H1 line without `#`. Severity goes in the body and in the form, not in the title unless the program asks.
- Keep one fenced block per log/source; never nest fences.

## Verification before handing over

- sha256 and byte size of source and copy;
- fence count and balance after every edit;
- grep for every superseded value (`605`, `$62.66M`, old slot) and confirm zero hits;
- widget payload parsed out of the HTML equals the report byte for byte.

## Pitfalls

- Copying from rendered chat drops ``` fences and can redact credentials, which breaks the pasted PoC. Always copy from the file or widget.
- A report can be internally consistent but stale against its own cited artifact. Check mtime and slot before trusting any number.
- Cold Rust release build of a solana-program-test harness runs about 9 minutes; an incremental rebuild is about 1 minute. Do not quote the cold time as the verification run.
- Em-dashes inside quoted protocol docs stay verbatim; only the author's own prose gets cleaned.
