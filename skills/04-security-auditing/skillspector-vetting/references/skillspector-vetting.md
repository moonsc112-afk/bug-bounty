# SkillSpector vetting of local agent-skill collections

Use when the user asks to vet installed skills, skill bundles or a whole skills directory with SkillSpector. Keep the run read-only: scan, aggregate and report. Do not edit, delete or rewrite skill files from scanner output without explicit approval.

## Install in an isolated venv

- Install outside the skills tree. For this operator use a dedicated venv under `E:/tools/<tool>-venv` so C: stays lean. Use Python 3.13 with uv; SkillSpector declares Python `>=3.12,<3.16`, and its yara-python dependency has prebuilt wheels for 3.12/3.13 only.
  ```
  uv venv --python 3.13 E:/tools/skillspector-venv
  uv pip install --python E:/tools/skillspector-venv/Scripts/python.exe skillspector
  E:/tools/skillspector-venv/Scripts/skillspector.exe --version
  ```
- Prefer PyPI when `https://pypi.org/pypi/<pkg>/json` returns 200. Fall back to `git+https://github.com/NVIDIA/SkillSpector.git` only when no release exists. Name the extra third-party dependencies in the report.
- Run with `--no-llm` unless the operator supplies credentials and explicitly opts into cloud analysis. Static mode keeps skill contents local.

## Scan a collection

1. Enumerate every directory containing `SKILL.md` with Python `os.walk` and assert that count against the number of skill records in the final reports. A mismatch is a coverage gap, not a clean result.
2. Group by top-level directory. Scan each group as a collection:
   ```
   skillspector scan "<root>/<group>/" --recursive --max-skills 40 --no-llm --format json > "<scratch>/<group>.json" 2> "<scratch>/<group>.err"
   ```
3. Scan root-level single-skill directories without `--max-skills`. That flag requires detected sub-skills and exits 2 on a directory that holds only one SKILL.md.
4. On Windows omit `--output`: the CLI rejects safe file output on this platform. Redirect stdout to an explicit native `C:/...` path instead. A bare `/tmp` path is resolved to `C:\tmp` by native tools and breaks the readback.
5. Split large category batches across separate terminal calls when a foreground timeout is reached. Count the JSON reports afterwards; never assume the first batch covers the whole tree.
6. Aggregate every JSON report in Python. Multi-skill reports hold `skills[]`; single-skill reports use top-level `skill`, `risk_assessment` and `issues`. Save a CSV with columns `skill, group, score, severity, issue_id, category, issue_severity, confidence, file, line, finding` plus a JSON of the full records. Count with Python, not by eye.

## Triage before reporting

Static scanner severity is a lead, not a verdict. Triage by finding code and source context:

| Code | Typical cause | Verdict rule |
|------|---------------|--------------|
| SC8/SC9 | `__pycache__` or `.pyc` in the skill install path | Real hygiene issue because discovery skips bytecode, but usually a local cache. Report as cleanup, not compromise. |
| E1 | `curl` or API calls in SKILL.md or references/ | Read the snippet. Documented OAuth/API usage is expected. No exfiltration verdict without a destination outside the tool's function. |
| PE3 | token, `.env`, keychain, credential words | Authentication documentation, not credential theft by itself. |
| P2 | invisible text claim | Independently regex every SKILL.md for Bidi/invisible codepoints. Zero hits refutes a hidden-instruction claim; example prose in another script is not an injected directive. |
| AR2 | no disclaimer, no preamble | On this operator that is the requested output style, not a jailbreak. State it as expected. |
| SSRF1 | 169.254.169.254 or metadata URL | Writeup example payload, not an instruction to attack. |
| AST4/E2 | subprocess or `dict(os.environ)` passed to a child process | Contextual CLI plumbing, not a standalone finding. |

- A CRITICAL score dominated by documentation codes is not evidence of a malicious skill. State how many scores were CRITICAL, then name the codes that produced them.
- Record `analysis_completeness.coverage_percent` per skill. A skill at 0 percent with `static_patterns_tool_misuse: degraded` is not clean; label it not covered.
- Never auto-delete bytecode or rewrite skill text from scanner output. Offer cleanup as a separate, explicitly approved step.

## Report shape

Write in casual Indonesian, no em-dash.

1. Tool version, mode, install path and whether skill data left the machine.
2. Skill count asserted against `os.walk`, report count, raw finding count and severity distribution.
3. Triage table with counts and verdicts, plus the concrete hygiene item: bytecode directories and file counts.
4. List of skills with bytecode and list of incomplete-coverage skills with percentages.
5. Explicit no-confirmed-malicious-skill verdict when triage supports it, and what was not covered.
6. Deliver a durable markdown report plus CSV/JSON evidence. Raw per-batch files live in scratch and are pruned.

## Pitfalls

- Do not report static severity as a security finding. WHY: documentation, bytecode and example payloads dominate the score, so a CRITICAL label without a source-to-sink trace describes the scanner, not the skill.
- Do not pass `--max-skills` to a single-skill directory. WHY: the flag requires detected sub-skills and exits 2 before any analysis runs.
- Do not treat a zero-coverage skill as clean. WHY: a degraded analyzer never inspected the files that would contain the hidden instruction.
- Do not delete `__pycache__` or rewrite SKILL.md as part of a scan. WHY: the user asked for vetting evidence, and those are separate, reversible decisions.
