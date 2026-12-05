---
name: skill-library-maintenance
description: "Use when maintaining a Hermes skill library."
version: 1.1.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, maintenance, audit, archive, eval]
    related_skills: [skill-library-audit, skill-eval-harness, skill-authoring-patterns, hermes-agent]
---

# Skill library maintenance

Lead skill for keeping the Hermes skill library lean: audit, consolidate, fix
drift, archive, then eval. The specialists hold the detailed procedures.

## When to Use

- The library has grown past about 100 skills and the operator asks about
duplicates, stale entries, or context cost.
- After a batch install or import.
- Before adding an improver loop that edits skill files.
- A single skill was consolidated and its regression baseline is missing.

## The loop

1. **Snapshot.** Count `SKILL.md`, record body hashes and support files, and state
the timestamp. The library can change from concurrent sessions.
2. **Audit.** Read the usage window from `$HERMES_HOME/state.db`, detect exact and
near duplicates by body and headings, and check path drift with the shell the
skill uses.
3. **Decide.** Pick one owner per duplicate pair. Keep the newer or more complete
copy. List the 0-load and 0-inbound skills.
4. **Apply.** Consolidate only with an explicit order. Back up, patch, check line counts, and load the new size. For one `SKILL.md` over the cap, follow `references/skill-split-recipe.md` (index plus topic references, section-preserving verification).
counts, and load the new size.
5. **Archive.** Move dead skills outside `skills/`, with a manifest, per-file
hashes, and a restore script. Never delete.
6. **Eval.** Build or refresh the case pack before any improver loop. Run every
case in a fresh session and record a measured baseline; a threshold without
outputs is not a baseline. Main pack: 36 of 40, at least 3 of 4 per skill, 0
gate violations. The meta-skill family has its own pack at
`$HERMES_HOME/evals/skill-evals/2026-12-04-skill-family/`, gate 11 of 12,
measured 12/12.
7. **Improve.** Retrieve feedback, propose one small edit, require a human merge,
re-run the affected cases. No auto-applied skill edits.

## Load the specialist

| Question | Load |
|---|---|
| Inventory, readiness, duplicate detection, path checks | `skill-library-audit` |
| Build cases, checker, baseline, smoke | `skill-eval-harness` |
| Write, split, or trim one skill | `skill-authoring-patterns` |
| Hermes paths, config, hooks | `hermes-agent` |

Load with `skill_view(name="...")`. If a sibling is missing, report it, proceed
with the commands in this skill, and flag the gap. Do not install anything
unattended.

## Hard rules

- Audit is read-only until the operator orders a change.
- Archive outside the skills root. `_archive` and `.archive` inside it are still
indexed.
- Never delete a skill. Archive, manifest, hash, restore.
- Never auto-apply a skill edit. A skill file is a persistent instruction and a
feedback channel is untrusted input.
- Usage window is the staleness signal, not file age. State the window.
- Eval before the improver loop. A loop without a harness optimizes on vibes.

## One runnable check

```bash
python "$HERMES_HOME/evals/skill-evals/2026-12-03/verify.py"
```

Read-only. Exit 0 means the working pack is intact. If the pack is missing,
report the gap and fall back to the audit count; do not rebuild it unattended.

## Deliverables

- Audit report and CSV.
- Cleanup report with what was applied.
- Consolidation folder with replacement, patch, backup, README.
- Archive folder with manifest, hashes, restore, README.
- Eval pack with cases, checker, fixtures, results, verify.

Reply in Indonesian, no em-dash, numbers over prose, numbered options at the end.
