# Scope-ref and delegated-review verification

Use when a program's scope names a branch/commit, or when a repo review is delegated to a
subagent. Both failures below produce a plausible report on the wrong code.

## Resolve the scoped ref, not what the repo looks like

- Read the asset description for the literal wording. "Latest main at time of submission" and a
  pinned `commitHash` are different scopes; do not assume the default branch.
- For "latest main", resolve `gh api repos/<owner>/<repo>/commits/main --jq '.sha, .commit.committer.date'`
  and record both. Never use the repo object's `pushed_at`: it reflects any branch, so a busy
  feature branch makes an old `main` look fresh.
- For a pinned scope, extract the commit from the page payload and confirm it resolves:
  `gh api repos/<r>/commits/<sha>` and `gh api repos/<r>/compare/<sha>...<branch>`.
- Compute drift as commits after the pin on the pinned branch. A pin far behind HEAD means the
  live/deployed code is NOT covered: drift is a disqualifier, not a lead. A recent pin with a
  small ahead count means the scope tracks the code.
- If the repo is active but the scoped branch is months old, the interesting work may live on an
  unscoped branch. Treat that code as unpaid until the team confirms otherwise; the
  in-development/deprecated exclusion can also remove a brand-new file.
- Check the FILES list, not line counts. The compare API caps `files` at 300 and can report
  `changes: 0` for large entries; path plus status (added/modified/removed) is the reliable signal.

## Verify a delegated review before trusting it

- Brief the child with repo, ref name and expected HEAD sha, and require the artifact to state
  `git rev-parse HEAD` and `git branch --show-current`.
- On return, run the same two commands in the child's clone and compare. A child can clone the
  default branch, a feature branch, or a stale shallow copy, then produce clean verdicts on the
  wrong tree.
- Re-check every "file absent" claim at the scoped ref: `gh api repos/<r>/contents/<path>?ref=<sha>`
  or `git -C <clone> ls-tree -r --name-only <sha> | grep -i <name>`. Absence on a feature branch
  says nothing about main.
- Spot-check one or two cited line ranges in the scoped tree before repeating any claim. A wrong
  commit invalidates every "clean" verdict even when one candidate happens to be real.
- Record the child's artifact path and the verified sha in the parent note, so a later session does
  not re-run the same wrong-tree review.

## Sherlock program payload extraction

- The page embeds a Next.js flight payload with escaped quotes. Unescape `\"`, find `"scope":`,
  then `json.JSONDecoder().raw_decode` from there. The first `"scope":` may be prose; prefer
  `"scope":{"contracts":` when possible.
- `scope.contracts` can be a list of `[network, [ {address, ...} ]]` pairs, not a dict;
  `scope.nonContracts` holds repo pins as `repoName`, `branchName`, `commitHash`.
- The payable subset is the per-file `data.selected` flag inside the `nonContracts` tree. Count it:
  Aave V4 lists 318 files but only 34 selected, spread across Hub and Spoke.
- `payout`, `liveSinceTimestamp` and `lastUpdatedTimestamp` are in the same payload. Parse them
  from the unescaped string; the rendered "Live since / Last updated" labels can misalign.
- A 404 on a pinned repo means the scope is unreadable (private or deleted), not that the program
  is dead. Mark it as an unclosed prior-art gap.

## Long multi-program scans

- Checkpoint after each program to JSON and skip completed ids on restart. A 30-program scan with
  GitHub calls will not finish inside one foreground command; the resume path is the feature that
  makes it usable.
- Prefer `gh api` over bare `urllib` for api.github.com; it carries auth and a retry loop. Keep a
  2-3 attempt loop with a short sleep and short per-call timeout.
- Use `commits/<branch>` for the scoped branch; `pushed_at` is any-branch and misleads.

## Platform gate: reports and deposits

- Sherlock charges 250 USDC native on Polygon per report, refunded on close unless the report is
  spam, AI-generated, or clearly out of scope. Other tokens and networks are not detected.
- An AI-generated report forfeits the deposit and risks a ban. The agent stops at recon, PoC and
  draft; the operator writes the final narrative and submits.
- Do not open a scope question as a report. Ask through the platform's Discord or the team channel
  first; a submitted question can still cost the deposit.
