# Answering "what did you work on here"

Trigger: "apa saja bug bounty yang kau kerjakan di sini", "what have you worked
on", or the same question after a long campaign.

## Scope first

"Here", "ini" and "di sini" mean THIS session by default. Answer with the one
program worked in this chat: its surfaces, the artifact paths, and the outcome.
Then offer the workspace-wide ledger as a separate cut in one line. Answering a
session question with the whole workspace inventory buries the program that was
actually worked; the user will ask again, which is the signal you mis-scoped.

Only when the user says "workspace", "semua", "seluruh" or "all sessions" do
the full inventory: register entries, `E:/audit` tree, and session DB scan
(excluding the current session from hit counts).

## Read the whole register, not just its headings

Names without their own `## ` section live inside "Other parked targets (brief)",
"Shortlisted, recon only" and multi-target roundup sections. A brief entry can
already record a deep pass, so grep the whole file for the candidate's name
before ranking or presenting it as untouched:

```bash
grep -in "<name>" <profile>/skills/research/bounty-target-verdicts/SKILL.md
```

Reclassify from that evidence and correct any shortlist document that ranked the
target as fresh, in the same turn. `references/evm-program-outcomes.md` is the short
lookup for recently closed or narrowed EVM programs; consult it before opening the
full register for those names.

## Depth labels and counts

Report four buckets with counts taken from the register, never from memory:
submitted, rejected, deep pass ended verified-negative, and recon or pass 1 only.
Name the artifact path that justifies each row, and verify the path exists before
citing it (`ls` the folder, `ls -la` the report) so the answer is checkable.

Close with 3-4 numbered next actions; this user picks a number.
