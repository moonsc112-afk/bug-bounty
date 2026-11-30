# Adopting a vetted security tool

Use when the verdict is done and the user wants the tool actually fixed,
published and usable in their own workflow. This is the adoption path, not the
vetting path.

## 1. Reproduce CI before changing code

```bash
gh api repos/<org>/<repo>/contents/.github/workflows/ci.yml --jq .content | base64 -d
```

Read the workflow and run its commands in order in a venv on ext4, with the
scanner pins named in the Dockerfile installed. Capture a baseline:

```bash
python -m pytest -o addopts="" -q --tb=no -p no:cacheprovider > pt.log 2>&1
grep -E '^(FAILED|ERROR)' pt.log; tail -2 pt.log
ruff check <package> tests
```

Run a long suite as a background script logging to a file, then poll the log.
Never read the suite's exit code from a piped command. Clear `addopts` so a
project-mandated `-ra` cannot push the pass/fail summary out of the log's last
lines.

## 2. Fix the contract, not the assertion

- A test that names a missing document wants that document with the exact
  keywords it checks. Add the file; do not relax the test.
- A lint gate on import order or an unused import is fixed with
  `ruff check --fix` on the paths CI actually checks.
- A scanner hanging under a supervisor usually means its subprocess inherited
  an open stdin. The diagnosis and the `stdin=DEVNULL` proof are in
  `tool-smoke-test-lab.md`, live-scan section.
- Add tests for a new tool in `tools/` even though CI only lints the package
  and tests: pytest discovers them, so the new logic is still gated.

## 3. Move changes between Windows and WSL without a fake diff

Copy only the intended files. A whole-tree tar or copy across the mount flips
CRLF and produces a huge line-ending diff that hides the real change. Restore
with `git checkout -- .` and re-copy individual files. Commit from one side
only, then check `git status` and `git diff --stat` before pushing.

## 4. Publish

- Push to the user's fork when upstream denies writes. Add the fork as a remote
  and set branch tracking there; verify the pushed commit through the API.
- When `gh pr create` cannot exec git (bundled git denied on Hermes desktop),
  create the PR with `gh api repos/<org>/<repo>/pulls -X POST -f title=... -f
  head=<user>:<branch> -f base=main -F body=@body.md`. The API path does not
  shell out to git.
- A fork's Actions tab may need a one-time enable by the repo owner, and a PR
  from a new fork contributor can sit with zero check runs until an upstream
  maintainer approves workflows. Both are account-side: give the user the exact
  step. Local full-suite output is the evidence until CI reports.

## 5. Make it repeatable for bounty work

- One scope, one run, one output folder. Keep a store per program so run N+1 can
  diff against run N; never let two programs share one store.
- Default host-approval gates off for non-interactive scans; require an explicit
  override when the operator accepts the scope.
- Export report, workbook, shortlist and a copy of the store together, and
  verify the HTML export has zero external URLs before calling it offline.
- Write a runbook (scope format, profile and rate-limit guidance, manual
  verification gate) and a scoring sheet (status, impact, evidence hash, scope
  gate). Findings stay leads until a human confirms them in scope.
- End with numbered options; the user picks by number.
