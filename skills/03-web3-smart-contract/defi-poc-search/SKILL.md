---
name: defi-poc-search
description: "Use when hunting DeFi bugs: search 929 exploit PoCs."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [defi, smart-contract, poc, exploit, bounty, evm-only]
---

# DeFi exploit PoC search

Local index of 929 DeFiHackLabs PoCs with author-written attack labels, built
from commit 8a2b37f173. Use it before writing a PoC from scratch: find the
closest past incident, read its structure, adapt the mechanism.

## When to Use

- A candidate bug needs a PoC and a similar historical exploit probably exists.
- You need the shape of a class: reentrancy, price manipulation, access control,
  flashloan, signature replay, precision loss.
- You want real addresses, transaction links, and loss figures for context.

Not for: Solana programs (all PoCs are EVM), off-chain bugs, or source-level
search of a live protocol (use the actual repo).

## Files

| Path | What |
|---|---|
| `E:/audit/corpora/find.py` | search CLI |
| `E:/audit/corpora/defihacklabs-index.json` | 929 records, 0.4 MB |
| `E:/audit/corpora/corpus.jsonl` | full PoC text, used by `--show` and `--code` |
| `E:/audit/corpora/defihacklabs_index_build.py` | rebuild from a clone |

## Commands

Run from `E:/audit/corpora` (Windows python or WSL python3 both work):

```bash
python3 find.py --list
python3 find.py --type reentrancy --limit 5
python3 find.py --type flashloan --q oracle
python3 find.py --project curve --show
python3 find.py --type access --year 2026
python3 find.py --code delegatecall
python3 find.py --code "function .*withdraw" --regex --type reentrancy
python3 find.py --code flashLoan --type flashloan --max-hits 1
python3 find.py --project aave --json
```

`--type` matches substrings of canonical types, so `price`, `access`, `flash`
work. `--limit` caps files (default 20 for listing, all for `--code`).
`--show` prints the first 30 lines of the PoC, usually the @KeyInfo block with
total loss, attacker, vulnerable contract, and the attack transaction.

## Workflow

1. Classify the candidate bug with one or two canonical types.
2. Run `--list`, then a targeted query such as `--type price --q oracle`.
3. Open two or three of the newest relevant PoCs with `--show`.
4. Extract: the vulnerable function signature, the invariant broken, the attack
   sequence (setup, flash loan, calls, profit), and the assertion that proves
   impact.
5. Write your own PoC against the real target and fork block. Never copy
   addresses, amounts, or attacker contracts from the sample.

## Attack types

access-control, reentrancy, price-manipulation, flashloan, business-logic,
validation, arbitrary-call, signature, token, slippage, precision, governance,
bridge, liquidation, mev, rug-pull, donation, dos, proxy, randomness,
misconfiguration, key-compromise, other.

## Record schema

```json
{"date":"2026-09-11","project":"ORB","month":"2026-09",
 "label":"leveraged pool buyout + refund-before-sell reentrancy ...",
 "attack_types":["reentrancy","business-logic"],"primary":"reentrancy",
 "path":"src/test/2026-09/ORB_exp.sol","url":"https://github.com/..."}
```

## Rebuilding the index

`defihacklabs_index_build.py` reads `### YYYYMMDD Project - Attack label`
headings from README.md and past/*/README.md, then maps each `*_exp.sol` file to
a heading by project name: exact first, then difflib ratio >= 0.75. Labels pass
through a canonical map; when `other` grows, extend the map before touching the
matcher (typos such as "AccessControal" accounted for most of the first run's
unmatched labels). Expected result: 929 files matched, 0 unlabelled.

## Pitfalls

- Labels come from the DeFiHackLabs README authors, not from a taxonomy. Confirm
  the mechanism by reading the code, because a label may describe the symptom.
- 90 records fall under `other` (typos and unusual labels). Use `--code` or
  `--project` for those instead of trusting the type.
- `--show` prints only the first 30 lines. For the full file use the GitHub URL
  or search inside it with `--code`.
- PoCs are historical. The target protocol may have patched or redeployed, so
  re-derive the state, do not replay the old block blindly.
- Some PoCs interact with real victim addresses on a fork. Do not reuse them in
  a submission as if they were your setup.
- DeFiHackLabs is Apache-2.0. If code goes into a report or another repo, keep
  the attribution.
- Rebuild the index only after `git -C <clone> rev-parse HEAD` matches the commit
  in the index, otherwise dates and paths drift.

## Related

For report language and severity style, use the `defi-audit-reports` skill
(9.409 audit report entries, 46 firms).
