---
name: defi-audit-reports
description: "Use when writing DeFi reports: search 6.5k audits."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [defi, smart-contract, audit-report, severity, bounty, evm]
---

# DeFi audit report search

Local index of 9.409 catalog entries from gcf3711/audit-report-archive: 46 firms,
6.561 report files present in the HF repo (PDF, HTML, MD). Use it to see how a
finding is written, how severity is argued, and what evidence a firm demands.

## When to Use

- Drafting a bounty submission or audit finding and you want the house style of
  the firm that audited the protocol.
- Checking how a similar bug class was rated by a reputable firm.
- Finding whether a target was already audited and by whom.

Not for: proving a bug (use a PoC), or reading Solana-native reports (coverage is
mostly EVM and mixed Web2).

## Files

| Path | What |
|---|---|
| `E:/audit/corpora/gcf_find.py` | search CLI, optional PDF text preview |
| `E:/audit/corpora/gcf-reports-index.json` | 9.409 records, 1.5 MB |
| `E:/audit/corpora/gcf-catalog/` | original 46 catalog JSONs |
| `E:/audit/corpora/gcf_index_build.py` | rebuild index and in-repo map |

## Commands

```bash
python3 gcf_find.py --list
python3 gcf_find.py --firm trailofbits --limit 5 --urls
python3 gcf_find.py --q aave --year 2025
python3 gcf_find.py --license apache --in-repo
python3 gcf_find.py --firm cantina --type html --q uniswap
python3 gcf_find.py --firm mixbytes --q lido --limit 1 --fetch
```

`--fetch` downloads one report into `reports-cache/` and prints the first pages
of extracted text (pypdf). `--in-repo` hides entries whose file is missing from
the dataset repo.

## Licence classes (verified 2026-11-26)

| Class | Count | Meaning |
|---|---|---|
| Apache-2.0 | 107 | safe to reuse in a corpus with attribution |
| CC-BY-SA-4.0 | 433 | derivatives must stay CC-BY-SA |
| CC-BY-ND-4.0 | 321 | verbatim only, no adaptations |
| platform | 1.482 | governed by Cantina, Code4rena, ChainSecurity terms |
| no-license | 5.140 | read and cite, do not redistribute |
| metadata-only | 1.926 | no file in the archive |

## Data quality

- 6.561 of 9.409 entries have a file in the repo; 2.848 are catalog-only.
- Some firms are 0% in repo: pashov, zokyo, blocksec, paladin, cdsecurity,
  coinspect, verilog, chainsafe. For those, `--fetch` tells you to use the
  source URL in the record.
- Dates vary in precision (`2026-06` versus `2026-06-17`). Sort works, exact
  day does not always exist.
- A catalog entry can predate a re-audit. Check the date against the target's
  current deployment before citing it as coverage.

## Workflow

1. Search by protocol name or firm: `--q <protocol>` or `--firm <firm>`.
2. Prefer `--in-repo` so the file can actually be opened.
3. Preview with `--fetch` (first pages: disclaimer, risk classification, summary
   of findings).
4. Note the structure: severity table, finding template (Description, Impact,
   Recommendation, Proof of Concept), and how impact is quantified.
5. Use it as a style reference only. The finding must come from your own PoC
   against the live target.

## Pitfalls

- Read the finding body, not only the title. A report can describe the same scenario under a different impact or as a sub-case of another finding; a later report that changes the impact is still prior art. Search the extracted text for the exact function or parameter name, then read the surrounding finding.
- Do not copy finding text into a submission. Bounty platforms treat it as
  plagiarism and it is usually wrong for the target.
- A report's severity is not a precedent you can cite to a platform. Argue from
  impact.
- CC-BY-ND reports cannot be converted into dataset text for redistribution.
  Keep them as read-only references.
- `--fetch` is capped by `--max-bytes` (default 20 MB). Large PDFs are skipped.
- pypdf extracts text unevenly from scanned PDFs; if the preview is empty, open
  the file manually.
- Pair this skill with `defi-poc-search` when you need an exploit pattern rather
  than report language.
