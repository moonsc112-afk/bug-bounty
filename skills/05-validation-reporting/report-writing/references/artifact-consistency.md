# Artifact consistency: making the report's numbers reproduce

The last gate before packaging. Every figure and every evidence pointer in the body must resolve to something a reviewer can open or rerun. A single number that contradicts the file it cites costs more than a missing feature bullet, because it discredits the rest at once.

## Procedure

1. Inventory the claims. Grep the draft for digits, for `.json` / `.txt` artifact names, and for absolute paths. Write the list down; prose hides figures better than tables do.
2. Recompute each one from the artifact, in code, and print reported versus recomputed side by side. Never eyeball a total that a script produced.
3. If they differ, check for snapshot drift first: slot, block height, generation time, and the first row of the artifact. A scan rerun overwrites the file the earlier draft cited. Then look for a frozen copy of the same artifact in the submission's evidence directory: when that copy matches the live file, the body is wrong rather than the artifact, and no amount of drift explains the gap.
4. Decide, then make the two sides agree:
   - update the body to the artifact on disk and cite the same slot or height, or
   - copy the original snapshot into the submission evidence directory, hash it, and cite that copy plus its sha256.
5. Recheck the arithmetic that no artifact covers: sums of rounded rows, quotients, percentages, basis points.

## Reconciliation patterns

- **Snapshot drift.** Slot, count and every total move together by a small amount. That is a different scan, not a bug in the body. Do not mix a slot from one snapshot with totals from another; the combination is what a reviewer cannot reproduce.
- **Wider versus narrower population.** "These obligations hold $X" is ambiguous when the sentence just introduced two sets. The total over the full near-threshold set and the total over the flagged subset are both correct answers to different questions. Fix the antecedent (`the 122 carry $A, the 119 flagged ones $B`) instead of overwriting a number.
- **Unit confusion.** Obligations, borrow rows, unique reserves and flagged subsets are different denominators. Before calling a count wrong, test the plausible units against the artifact; if one lands on the body's number, the sentence has the wrong noun and the fix is the noun. If none reproduces, the count is stale from a superseded snapshot: replace it with the computed value. A companion figure that still matches (same dollars, same total) does not prove the same set is being counted.
- **Rounded table rows.** Two-decimal rows can sum one unit away from the stated total. Confirm from the unrounded source before "fixing" the total; the total is usually the accurate one.
- **Field scale.** A field named `*Pct`, `*Bps` or `*Ratio` may hold a fraction, a percent, or a percent scaled by 100. Calibrate it against one row whose value the body already states before computing any threshold: `headroomPct: 2.6655` against a body sentence saying 2.67% is a percent, so a `< 5` filter means 5%, while the same filter on a 0.05 fraction means 5 bps. One wrong reading can turn a 122-row population into a single row.
- **Basis points.** 5 bps is 9995/10000. Subtracting the bps from 10000 and then also scaling by 100 produces 9950, a figure that looks plausible and is 10x off. Recompute percentage arithmetic in code even when the constant in the PoC is right; the prose multiplier is a separate string.

## When the artifact is stale

Freeze, do not hand-wave. Copy the exact file into the submission's evidence directory, record slot or height and the sha256 in the body, and make the body cite that copy. Keep the live working copy out of the report: the next scan overwrites it and the citation rots. If the artifact cannot be reproduced at the cited slot without an archive endpoint, say so and update the body to the snapshot that does exist.

## Proof pointers

- A local absolute path means nothing to an external reviewer. Replace it with the inlined log or source, or with the exact command plus a hash the reviewer can check.
- A fenced block of program output passes a platform's "has a code block" check and still fails the program's proof requirement. Append the harness source (or the single test that drives the claim) and the command that runs it; otherwise every claim in the body rests on files only you can open.
- When the PoC depends on fixture dumps, name the fixture directory, what is real in it (mainnet accounts, bytecode, prices) and what was injected (clock, capacity), so the reviewer can rebuild it from their own RPC.

## Verification snippet

```python
import json, pathlib

d = json.loads(pathlib.Path("artifact.json").read_text())
rows = d.get("rows") or d.get("all") or d.get("obligations") or []

def pick(row, *names):
    return next((row[n] for n in names if n in row), None)

print("slot", d.get("slot") or d.get("blockHeight"))
print("rows", len(rows), "| unique", len({pick(r, "obligation", "owner", "key") for r in rows}))
print("flagged", sum(1 for r in rows if pick(r, "flag", "auto_rollover", "auto") == 1))
print("total $M", sum((pick(r, "usd", "debt", "market_value_usd") or 0) for r in rows) / 1e6)
```

Adapt the key aliases to the artifact's actual schema once, then keep the same script for every number in the body.

Print the reported value next to every recomputed one, and keep the transcript; it is the evidence that the body and the artifact agree.
