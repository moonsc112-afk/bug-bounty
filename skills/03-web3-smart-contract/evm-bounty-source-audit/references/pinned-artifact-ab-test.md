# A/B a pinned artifact against its own fix commit

Use when the program scopes a version that is not HEAD: `status: pending`, a launch date, or a
registry entry naming a commit (`source: org/repo@abc1234`). The question is not "does HEAD have this
bug" but "does the artifact the program points at carry it". The project already wrote the answer as
a regression test; run that test at the pin.

## Procedure

1. **Find the fix commit and its red commit.** `git log --oneline <pin>..HEAD --grep='^fix'` then
   `git show -s --format='%ad%n%s%n%b' <fix>`. A good fix message names the red commit, the test
   file, and the failure mode (`Red at <sha>: <test>, N of M points`).
2. **Applicability gate, before any build.** Check the symbol the fix patches exists in the pinned
   source: `git show <pin>:src/<File>.sol | grep -c <Symbol>`. Zero means the fix targets a feature
   added after the pin, so the pin cannot carry that defect. Record it as not applicable and move
   on; do not widen the claim to "the pin ships N known bugs". Fixes that touch a mechanism present
   at the pin (a long-standing design the fix rewrites) pass this gate even when the fix's parent
   commit is newer than the pin.
3. **Worktree at the pin.** `git worktree add <dir> <pin>`. The worktree does not receive submodule
   contents: `git submodule update --init --recursive` in the main clone, then
   `cp -r lib/<dep> <worktree>/lib/`. An empty `lib` fails in seconds with `Source "lib/..." not
   found` repeated to `There are more than 256 errors. Aborting.` and reads like a broken repo.
4. **Copy the test file(s) from HEAD** into the worktree and run
   `forge test --match-contract <Name> -vv`. Copy only what that contract needs: forge compiles the
   whole test tree, so one test file that references a post-pin helper breaks the compile of an
   unrelated suite and looks like a failure of the suite you were running.
5. **Resolve missing helpers as test support.** Tests written with the fix often call a helper added
   by it (`Core.netOfInputFees`, `Core.v3PaysOnBudget`). If the helper is pure arithmetic, backport
   it into the pinned source with an explicit `test-support, not part of the code under test`
   comment; otherwise inline the expected-value arithmetic in the test. Keep the oracle the
   project's own (Router executing the door's bytes; chain state, not a restated constant).
6. **Run the same test at HEAD.** The A/B is the evidence:

   | pin | HEAD | verdict |
   |---|---|---|
   | red | green | the pinned artifact carries the defect, and the test is valid |
   | green | green | the artifact is clean; the fix targeted code that is not at the pin |
   | red | red | broken test or environment, not a finding |

7. **State the artifact in the finding.** Name the registry/commit tested and the caveat that a
   re-pin before launch voids the object. A source bug in a pending version is a pre-launch
   deployment risk, not a live loss, until the program deploys it.

## Quantify before grading

Run the repo's own mocks to price the exposure before naming a severity: an honest run, an exploit
run, and an exploit run with a realistic caller minimum. Report the numbers and the minimum the
caller must accept for the defect to settle. If the defect only manifests after the caller already
accepted a near-total loss, it is a correctness note, not loss of funds.

## Cost and cleanup

- A large via-IR repo takes more than 10 minutes per tree on a 16 GB host even at low
  `optimizer_runs`; two trees is a 20 minute wait. Run in background with the log redirected and
  read the `Suite result:` line, or offload the build to a sandbox.
- A foreground timeout leaves an orphan `solc` process holding gigabytes. Kill it by PID after the
  run (`Get-CimInstance Win32_Process` to identify), and do not kill a `forge` whose command line
  belongs to another session.
- Keep the worktree and the two logs under the target's `evidence/` so a reviewer can reproduce
  both sides of the A/B.
