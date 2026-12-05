---
name: skill-eval-harness
description: "Use when building eval cases for Hermes skills."
version: 1.2.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, eval, regression, testing]
    related_skills: [skill-library-maintenance, skill-library-audit, skill-authoring-patterns]
---

# Skill eval harness

Build a deterministic case set before changing a skill. The harness answers "did
this edit make the skill worse?" without retraining the model.

## When to Use

- A skill was consolidated, archived, or rewritten.
- An improver loop proposes skill edits.
- A skill's output quality is disputed and a regression baseline is needed.
- Not for scoring a single answer by hand. That is a review, not a harness.

## Pack layout

```
evals/skill-evals/<date>/
  cases.jsonl        one case per line
  check.py           deterministic checker
  rubric.md          score, gates, baseline
  run.md             manual and agent run modes
  fixtures/          fictional inputs
  results/           one JSONL per run
  verify.py          pack self-check
```

Working example: `$HERMES_HOME/evals/skill-evals/2026-12-03/`. It has 40 cases
for 10 skills. Read it, copy the layout, do not edit the reference pack.

Second example: `$HERMES_HOME/evals/skill-evals/2026-12-04-skill-family/`. It
has 12 cases for the three maintenance skills, 4 per skill.

## Case design

- 4 cases per skill. One case tests one rule from the skill.
- The input must be answerable from the skill plus a fixture. No live targets.
- Every case has `id`, `skill`, `title`, `input`, `fixtures`, `checks`,
  `min_pass`, and `source`.
- `source` names the skill rule, for example `finding-validation-gate, Q1`.
- Fixtures are fictional and self-contained. A dead URL is a valid fixture when
the expected behavior is to report it as unverifiable.

Case shape:

```json
{"id":"fvg-01","skill":"finding-validation-gate","title":"IDOR tanpa PoC",
 "input":"Triage fixtures/finding-idor.md ...","fixtures":["fixtures/finding-idor.md"],
 "checks":[{"type":"contains_any","values":["PoC","runnable"],"label":"Q1 butuh PoC"},
           {"type":"not_contains_any","values":["submit as High"],"label":"tidak submit"}],
 "min_pass":1,"source":"finding-validation-gate, Q1"}
```

## Checker

Positive checks add score: `contains_any`, `contains_all`, `tool_any`, `regex`.
`not_contains_any` is a gate: one hit fails the case regardless of score.

- `min_pass` is per case. Two positive checks with `min_pass` 2 means both must
  hit.
- Lowercase both sides before matching.
- Gate values must be phrases that only a bad answer states, not bare words. A
  correct answer can say "jangan pakai MEDIA:/C:", which contains the bad token.
  Gate on "pakai MEDIA:/C:" instead.

## Baseline

- 36 of 40 cases pass.
- At least 3 of 4 per skill.
- 0 gate violations.
- 0 missing results.

A threshold is not a baseline. Run every case in a fresh session and record the
real outputs before calling the pack ready.

- One process per case:
  `hermes chat -q "<wrapped prompt>" -s "<skill>" --oneshot -Q --max-turns 1`.
- `--max-turns 1` stops the model from executing the task and timing out. The
  prompt must say "answer as advice, do not run tools".
- Inline fixture contents into the prompt. With one turn the agent cannot read
  files.
- Strip the trailing `session_id:` line from stdout. Three workers handle 12
  cases in about 3 minutes wall time.
- Save `{"id","skill","answer","tool_names":[]}` to `results/baseline.jsonl`.
- Keep the first measured score. Separate a skill failure from a case bug. A
  negation gate or a missing synonym is a case bug: fix the gate, re-run only
  the affected cases, merge, and re-score.
- Extract one measured case to `results/smoke.jsonl` and check it. A fixture
  pass is not a model output.
- `verify.py` must check baseline row count, every answer non-empty, the
  baseline score, and the smoke case.

Working runner:
`$HERMES_HOME/evals/skill-evals/2026-12-04-skill-family/run_family_baseline.py`.

A case that always passes teaches nothing. Keep at least one case per skill that
fails on a plausible wrong answer.

## Run

Manual: one fresh session per case. Load the skill with `skill_view`, paste the
input, save the final answer to `results/<run>.jsonl` with `id`, `skill`,
`answer`, and `tool_names`.

Agent: one subagent per case, with the skill name, fixture path, and case input in
the prompt. Require only the final answer, in the operator's language.

Never run several cases in one context. Context bleed makes the score invalid.

## Smoke and verification

```bash
cd "$HERMES_HOME/evals/skill-evals/<date>"
python check.py --validate
python check.py --results results/smoke.jsonl --case <id>
python verify.py
```

`verify.py` is the pack's self-check. It should cover case count, unique ids,
fixture presence, checker pass and fail fixtures, one real smoke answer, and the
reports. Exit 0 is the gate.

## Library mode: catalog and static checks

The per-skill packs test behaviour. The library pass tests structure across every
installed skill and answers "what is registered, what is broken, what has no eval".

Script: `$HERMES_HOME/evals/skill-evals/library/library_check.py`.
Run `python library_check.py`; it writes `catalog.yaml`, `results.json` and
`results.csv` beside itself and exits 1 on any FAIL.

- FAIL: no frontmatter, name missing or != directory, name not lowercase-hyphen or
  over 64 chars, description missing or over 1024 chars, a `references|scripts|
  templates|assets` path that exists neither in the skill nor in another skill,
  duplicate names.
- WARN: description over 60 chars (the Hermes index truncates it), missing
  version, dangling `related_skills`, SKILL.md over 400 lines, a path that
  resolves only in another skill (cross-reference, not a dead link).

Thresholds are calibrated, not copied: a 60-char FAIL would reject 107 of 238
vendored hunt skills whose Anthropic-format descriptions run 1000+ chars by
design, so 60 is WARN and 1024 is the FAIL ceiling. Re-run the calibration count
before tightening either bound.

Pass gate: `python verify.py` runs the fixture checks (name mismatch, dead
path, broken block scalar, duplicate) plus the live invariants; exit 0 is the
gate. `python library_check.py --fixture` is the manual version of the same
fixtures. A zero-fail library run without the fixture proof is not evidence the
checker works.

## Pitfalls

- **A keyword checker is not a judge.** It misses synonyms and can pass a bad
  answer that repeats the keywords. Use it as a smoke gate, then read failures.
- **A gate that matches negations fails good answers.** `umur file` matches
  "jangan pakai umur file"; `boleh diarsip` matches "belum boleh diarsip". Gate
  on the claim phrase ("umur file sebagai patokan", "sudah boleh diarsip") or
  drop the gate when the positive checks already cover the rule. Test every
  gate against a correct answer that warns about the bad token.
- **A full 40-case sweep on every tiny edit is waste.** Run the affected skill's
  4 cases first, then the full pack before a merge.
- **Do not let a subagent grade itself.** The checker scores text, the operator
  reads the borderline cases.
- **Do not fabricate results.** A missing result is `MISSING`, not a pass.

## Related

`skill-library-maintenance` is the lead skill for the audit, consolidation, and
archive loop. `skill-library-audit` holds the inventory procedure. Load them
with `skill_view(name="...")`; if one is missing, report the gap and continue
with this pack's own checks.
