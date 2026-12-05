---
name: skill-authoring-patterns
description: "Use when writing or revising Hermes skills."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [skills, authoring, meta, context-budget]
---

# Skill Authoring Patterns

Distilled from the Scenario Labs skills repo (185 MIT skills, commit 90a863e) and Hermes conventions. Use when creating, splitting, or trimming a skill.

## When to Use

Load when the user asks to create, split, trim, or review a skill, or when a finished workflow should become a reusable skill.

- Convert a one-off procedure into a skill: yes.
- Find or run an existing skill: no, that is `skills_list` plus `skill_view`.
- Vet a third-party skill or MCP before installing it: no, use `skillspector-vetting`.

## Core rule

The description is a router. The body is a budgeted procedure. References hold depth.

## 1. Description

- Start with "Use when", third person. Name the conditions a user actually says, including synonyms and error strings.
- Never summarize the steps in the description. Its only job is the load decision.
- Hermes index caps descriptions at 60 characters, so the strongest trigger goes first. Extra keywords belong in the first body paragraph.

## 2. Body budget

- Target about 1,000 words, hard ceiling about 2,500 (roughly 4,400 tokens). Scenario enforces 2,500 in CI; Hermes does not, but the context economics are identical: after compaction, invoked skills share a re-attach pool of about 5,000 tokens.
- Facts needed on every run stay in the body. Big tables, per-mode detail, long examples, and code go to `references/` or `scripts/`.
- Link every supporting file directly from SKILL.md. Agents resolve references one level deep.
- Do not create a referenced file the agent always reads. That is a longer body plus a hop. Trim first, split last.

## 3. Structure

- Overview, Quick reference, one worked example, Common mistakes.
- One skill, one job or one output type. Split by surface, not by version.
- Names are permanent. Versions and model names are data in the description or discovered at runtime.

## 4. Family pattern

For a large domain, write a lead skill plus specialists named `<lead>-<topic>`. Specialists import the lead's `scripts/`, so the family installs as one set. Keep a family README with provenance and verification level, outside the runtime skill folders.

## 5. Sibling references without a resolver

Nothing resolves skill dependencies. Any skill that names a sibling must say how to load it and what happens when it is absent:

- `skill_view(name="...")` to load it now.
- If missing, ask the user to install it.
- Unattended, proceed from the available schemas and flag the gap in the result.

## 6. Cost and approval

Every paid or irreversible step states what happens unattended: the task's answer, a named default, or stop and report. Dry-run before spending. Put a budget or count on repeated jobs. Never claim a confirmation the host or server does not enforce; the agent then spends unasked.

## 7. Verification

- Include one runnable read-only check (a list or status call) and, when money is involved, a dry-run path.
- Expert workflows measure numbers and capture a screenshot before calling work done.
- Use a quality gate with pass, warn, or fail, and a refine loop with a round cap.

## 8. Style

- One fact per sentence, about 20 words. Split above 40.
- Three or more parallel items become a list.
- Keep condition words: only, unless, never, before, after.
- No em dash. No marketing language. One name per concept.
- Give a reason only when it prevents a mistake, in one clause. Longer rationale goes to a reference or the commit message.

## 9. Gates and tests

- Scripts ship with tests outside the skill directory, so the runtime folder holds only what the agent needs.
- Test the script's CLI entry point, not only an internal self-test. A self-test
  that calls `run()` directly can pass while `main()` passes a file path where
  the parsed object is required. Run one end-to-end CLI case against the local
  mock before shipping.
- Validate frontmatter: `name` equals the folder, description is trigger-first, supporting files are linked.
- Run the skill in a clean room against the real service when possible. A plan-only variant tests the procedure without spend.

## 9b. Porting a third-party pack

- Set `platforms:` to the hosts that should load it. A documentation-only skill
  ported with `platforms: [linux]` returns "not supported on this platform" from
  `skill_view` on Windows and never reaches the model.
- Rewrite `description` to the Hermes router (about 60 characters). Keep the
  upstream trigger list in the body.
- Split any file over a few thousand words into one reference per upstream
  section plus an index table in `SKILL.md`. A 44k-word course file cannot load.
- Verify a split by line containment, not word counts: every non-empty line of
  the original must appear somewhere in the port. Totals stay equal while a
  whole section is missing.
- When a script rewrites frontmatter, parse the scalar first and re-emit from the
  parsed value. Re-escaping raw text doubles backslashes and produces an invalid
  `\S` escape; validate with `yaml.safe_load` before writing.
- Keep a `NOTICE` at the category root with the upstream licence, the pinned
  commit and the ported file list, and record deliberate omissions so a later
  sync does not restore them.

## 10. Common mistakes

- Description summarizes the procedure instead of naming triggers.
- Body bloated with tables that are rarely needed.
- Referenced file not linked from SKILL.md.
- Sibling dependency left unstated.
- Paid step with no approval or default.
- Provider or model named by version instead of discovered at runtime.
- Install commands inside the skill. Pin them in the README instead.
- Connection setup repeated in every sibling.
- Ported skill keeps `platforms: [linux]` and silently refuses to load on the
  operator's host.
- Scripted frontmatter edit re-escapes raw YAML, doubling backslashes into an
  invalid scalar.

## Checklist

1. Trigger sentence names who, when, and the words users say.
2. Body under about 1,000 words. Detail moved to references.
3. One worked example and one Common mistakes section.
4. One runnable verification, plus dry-run if paid.
5. Unattended behavior explicit.
6. No em dash, no marketing, consistent names.
7. Supporting files linked directly from SKILL.md.
