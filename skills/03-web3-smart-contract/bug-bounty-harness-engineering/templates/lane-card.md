# Lane card template

Copy to `lanes/cards/<id>.md` and fill every field. A lane without an abort
condition is an open invitation, and a lane without a file boundary will read
half the repo before it answers.

```
lane: <short name>
target: <files or directories the lane may read>
pertanyaan: <one question, answerable with BUG ADA / BUG TIDAK ADA>
selesai bila:
  - <machine-checkable condition, e.g. a grep returning at least two file:line hits>
  - ada verdict dan minimal dua bukti file:line
batas: <minutes, token cap, and what it may not read>
```

## Executor contract, paste under the card

```
KLAIM: <one sentence, answer the card question with yes or no>
BUKTI: <file:line>, <file:line>
VERDICT: BUG ADA | BUG TIDAK ADA | TIDAK BISA DISIMPULKAN
PERINTAH: <the command you ran, or "tidak ada">
BATAS: <what you did not check, and which file would settle it>
```

## Rules the card must carry

- One question per lane. Two questions produce one answer and one guess.
- Read-only unless the card says otherwise: `read_file` and `search_files`
  only, no terminal, no build, no writing outside the declared output path.
- `TIDAK BISA DISIMPULKAN` is a valid result; an invented answer is not.
- Verdict names the outcome, never the anomaly: a card asking "is the old value
  still used?" answers `BUG TIDAK ADA` when the code moved on, not `ADA`
  because a difference exists.
- The lane states its own blind spots in BATAS. That line is what a later fork
  run, or the judge, checks first.

## Wrapper settings that must not be typed per lane

model, reasoning effort, `--max-turns`, `--run-budget`. Put them in one runner
script and read the cost back from the session store; a hand-typed command is
where the effort silently reverts to a default that returns empty output while
still billing the tokens.
