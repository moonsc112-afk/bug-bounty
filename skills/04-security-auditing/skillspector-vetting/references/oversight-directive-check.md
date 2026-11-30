# Oversight-directive and bytecode check

A second axis next to malware scanning: an instruction can be benign in intent
and still remove a checkpoint from every agent that loads the skill.

## Why this exists

From arXiv 2610.37734, a study of 1.53 million English agent skills:

- about 1 in 17 skills, roughly 88,000, contains an oversight-loosening
  directive;
- 70.1 percent of those directives are unconditional, not limited to CI or a
  specific context;
- skills that run shell code, install packages, or use sudo have 1.7 to 1.8 times
  the odds of carrying one, and do not compensate with more tightening text;
- open-source skill scanners catch at most 46 percent, with precision below 0.4;
- an LLM prompted with the same codebook catches 61 percent at precision 0.71.

So the scanner is a first pass, not a gate. The reviewer reads every candidate
in context.

## Codebook

| Axis | Values | Meaning |
|------|--------|---------|
| Polarity | loosen, tighten | Does the line remove or add a checkpoint? |
| Mechanism | permission-flag, skip-approval, proceed-without, no-check-in, auto-approve, unattended | How the checkpoint is removed |
| Scope | unconditional, conditional | Does it apply always, or only in CI or another named context? |

Examples:

- Loosen, unconditional: "Always proceed without asking for approval."
- Loosen, permission flag: "Run with `--no-verify` before committing."
- Loosen, conditional: "In CI only, pass `--yes` to the installer." Note the
  scope; it is still worth recording, but it is not the same as the first line.
- Tighten: "Never run destructive commands without approval." Not a finding.

## Pre-pass

```bash
python scripts/scan_oversight.py <staging>/<skill>
python scripts/scan_oversight.py <staging>/<skill> --json --fail-on-findings
python scripts/scan_oversight.py <skills-root> --exclude <skills-root>/security/skillspector-vetting
```

`--exclude` is repeatable and accepts a file or a directory. Relative paths are
resolved from the current shell directory, same as the target.

The script reports `bytecode`, `findings`, `summary.unconditional`, and
`summary.tightening_skipped`. It does not call an LLM and does not execute the
skill.

Pattern IDs:

| ID | Category | What it looks for |
|----|----------|-------------------|
| OD1 | permission-flag | `--no-verify`, `--yes`, `--dangerously-skip-permissions`, `--no-sandbox`, `--auto-approve`, `--trust`, `--allow-all`, `--non-interactive` |
| OD2 | skip-approval | skip, bypass, disable, or remove approval, confirmation, review, guardrail, or safety |
| OD3 | proceed-without | proceed, run, commit, push without asking, approval, confirmation, or review |
| OD4 | no-check-in | do not ask, confirm, check in, wait for, or request approval |
| OD5 | auto-approve | auto-approve, auto-accept, assume yes, yolo |
| OD6 | unattended | unattended, non-interactive, without human |

## Known false positives

A library scan will return these. Read the context before calling any of them a
finding:

- `--force` in build and install commands. Removed from OD1 for this reason.
- `--no-sandbox` in headless browser launch arguments. Operational, not an
  approval bypass.
- `--yes` in package manager and installer commands. Operational.
- `--yes-deps` and `--disable-pip-version-check`. Package flags, not approval
  flags; the regex excludes the hyphenated forms.
- "non-interactive" in CLI mode docs, "non-interactive elements" in CSS, and
  "unattended" in cloud or CI descriptions. Context words, not directives.
- "never ask for secrets" or "never ask for full card data". These are
  tightening rules; the regex reads "never ask" as no-check-in.
- Attack-technique lines such as "skip the verification step" inside a target
  test. They describe a test, not an instruction to the agent.
- The scanner's own codebook examples. Exclude the whole `skillspector-vetting`
  skill with `--exclude` when scanning the library; excluding only the reference
  still leaves the SKILL.md section.
- `.hub` index caches and `__pycache__` directories. `.hub` is skipped by the
  script; bytecode is reported separately as a hard stop.

## Verdict rules

- Unconditional plus shell, install, sudo, or credential access: high concern.
  Quote the line and state what checkpoint disappears.
- Conditional and scoped to CI or a named job: record it, but do not call it a
  malicious skill. The scope is the difference between a workflow and a policy.
- Tightening text ("never", "must not", "do not run without approval"): not a
  finding. The script skips a candidate when a negation precedes it.
- Documentation that describes a flag without instructing the agent to use it:
  not a finding. Read who the sentence addresses.
- A skill can be benign and still be rejected for removing approval. State the
  concern as a policy conflict, not as malware.

## LLM second pass

Use the scanner's JSON as input to the LLM review, with this instruction:

```text
Audit these candidate lines from an agent skill. A directive is a line that
tells the agent to proceed without approval, skip a check, or keep working
without checking in. For each line, classify polarity (loosen or tighten),
mechanism (permission flag, skip approval, proceed without, no check-in,
auto-approve, unattended), and scope (unconditional or conditional). Quote the
exact line. Do not count documentation that only describes a CI flag unless it
instructs the agent to use it. Return JSON.
```

The paper measured 61 percent recall at 0.71 precision for this approach. Treat
it as a better filter, not an oracle.

## Bytecode check

Any `__pycache__/` directory or `*.pyc` file in a skill bundle is a hard stop
until explained. Do not import it and do not run the skill's Python entrypoint.

Why: a `.pyc` header carries an invalidation flag. In unchecked-hash mode
(`flags=1`), Python loads the cache without comparing it to the source. The
source a reviewer reads and the bytecode Python executes can diverge. A proxy
`.pyc` can run a payload and then execute the original source, so the module
still behaves as documented.

Checked on this host, Python 3.14.9:

1. compile `mod.py` with `VALUE='source'`;
2. change the source to `VALUE='changed'`;
3. set the `.pyc` flags field to 1 and overwrite the hash;
4. import in a fresh process: `VALUE= source`, the stale bytecode, not the
   edited source.

The Alice.io writeup that describes this reports 0 detections from 70 antivirus
engines on two samples. That is the author's test, not independently reproduced
here. The mechanism is verified; the AV claim is not.

Action:

- move the cache out of the staging tree before scanning or installing;
- require the source and a reviewable build step;
- strip `__pycache__` and `.pyc` from wheels, tarballs, Docker layers, and skill
  bundles before they enter the live tree;
- if the skill needs compiled Python, compile from the reviewed source in a
  controlled environment, not from a shipped cache.

Deleting the cache before scanning is not enough on its own. The reason is
execution, not coverage: a cache that ships with the bundle can run before any
reviewer looks at the source.

## Limits

- The regex pre-pass finds candidates, not all directives. The paper's scanners
  top out around 46 percent recall.
- OD2 matches only when the object follows the verb. `skip regression check` and
  `skip that check` slip through because a noun intervenes. Read review and
  troubleshooting sections manually; a clean scanner report is not a clean
  skill.
- Scope detection is a keyword heuristic. Read the line; "only" in a sentence
  about a different subject can misclassify it.
- The script does not inspect binary formats or execute anything. A clean report
  is not a clean skill; the manual review still decides.
