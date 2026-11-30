# Post-audit diff triage for audit competitions

Use when the target has a prior audit report and the competition pins a newer commit.

## Prior-audit finding class vs your finding (program excludes "already audited")

- Search the audit text for the manipulated quantity, not just the function name: pricing getters, allocation maps, stored shares, and the recommendation phrases around them. Extract every finding ID with its status (`Resolved`, `Acknowledged`, `Risk Accepted`).
- A related finding is not an automatic kill. Compare three axes before deciding: entry point (unlock vs open lock, admin vs user), direction of the manipulated value (inflation vs deflation), and market operation (swap vs retire). If they differ, the finding is a distinct mechanism even when the root input is the same.
- Read the audit's recommended fix and check whether it ships in the deployed source. A fix that forces users through your entry point, or a guard that is absent, makes the report a fix-bypass rather than a duplicate. State the audit ID, quote its remediation, and name the delta in a short `Relation to prior audit` section.
- If the program excludes a whole class rather than the exact bug, say so in the report and let triage decide. Hiding a related audit is the one framing that turns a payable bypass into a bad-faith rejection. Why: the exclusion rejects re-reports, while a remaining bypass of the published remediation is new work.

- If the PDF has no usable text layer, extract it with `pdftotext -layout <report>.pdf <out>.txt` and grep the result for finding IDs, severity headers and keywords. A tiny `read_file` result on a PDF means extraction method failed, not that the report is empty.
- Build the dedup bar from status, not only titles: `grep -nE 'Acknowledged|Risk Accepted|Code Partially Corrected|Fixed' <out>.txt` and print the nearest preceding finding ID or heading. A long report's summary table often omits the status, and the program's known-issues list can be shorter than the audit's bar. Every status is a bar because the general 'previously documented' clause is wider than the page's known-issues list.
- Extract the audited commit from the report's own text with `pypdf`: join every page's `extract_text()`, then collect 7 to 40 character hex tokens and lines containing `Repo:` or `commit`. Prefer the full 40-character hash printed next to the repo URL over the short front-page label, and try `git fetch --depth 1 origin <full-sha>` on the current repo before adding another remote. Why: the report often points at an older repo name while the in-scope repo still contains the object, and a short label can be ambiguous.
- Deduplicate the supplied audit PDFs by SHA-256 before building the skip list; a bundle of many paths is often far fewer unique documents. Record the hash groups and count findings per unique report, not per path. Why: duplicate Quantstamp copies otherwise inflate the known-issue ledger and make novelty checks inconsistent.
- Record the commit the audit actually reviewed from the report introduction, then compare it with the pinned commit using the GitHub compare API: `curl -sL https://api.github.com/repos/<org>/<repo>/compare/<audited>...<pinned>`. Parse `files`, `commits`, `additions` and `deletions` to size the post-audit surface.
- If the diff from the audit's final reviewed commit to the release tag touches only audit PDFs, package metadata, or docs, record `no post-audit source delta` and stop delta hunting. The remaining work is a missed-bug review of already-audited code: label it lower expected value and choose a different hypothesis than `the new code is unaudited`. Why: a release commit can be the audit-final commit plus the report attachment, and treating that as fresh code burns the pass on an audited surface.
- If `git diff --stat <audited>..<pinned> -- <current_scope_path>` shows every scoped file as newly added, the audit may have reviewed the same contracts at an older path. Run `git ls-tree -r --name-only <audited> | grep -i <contract-basename>` to find the old path, then diff old path to current path. Why: a directory refactor makes a post-audit delta look like a brand-new file tree when the audited code merely moved; without this check you either claim false novelty or miss a real rewrite hidden by the path change.
- Map every `[Unreleased]` changelog item to an audit finding by keyword before calling it fresh surface. Post-audit changelogs are usually fix logs; mislabeling them as unaudited code wastes a hunt on already-known issues.
- Use `git show <sha> --stat` before the patch: a scoped `git show <sha> -- src/X.sol` hides the test changes in the same commit. Print the patch for each changed source file, not just the file list. Identify new branches, new require statements and new helper calls, and read the test diff: a test that asserts the new behaviour is a design ruling, not a removed guard.
- On a shallow clone, try `git fetch --depth 1 origin <audited-sha>` directly when the GitHub compare API or `--unshallow` is network-blocked, then `git diff <audited-sha> HEAD -- contracts > findings/local/<slug>-audit-to-head.diff`. Why: a single-object fetch often succeeds while the compare endpoint fails, and the saved patch is the auditable delta.
- Classify every semantic hunk as a known audit fix or NEW logic. A newly added caller-dependent condition, such as a fee exemption for a privileged caller, is new logic even when neighbouring hunks are published fixes; verify the live caller configuration and the final destination of the redirected funds before calling it exploitable. Why: a fee skip that routes value to protocol-owned receivers is intended design, not funds loss.
- Treat post-audit implementation churn as the highest-value fuzz target: run the full suite first, then write mutation harnesses against the exact changed functions.
- When all changelog items map to findings, say so explicitly in the verdict. A precise negative result is stronger than a vague "no issue found".
- Before grading a static-review candidate, read the function that would establish the precondition and every guard in that path. A candidate forbidden by an on-chain ordering check is retracted, not reported. Why: a cap setter that calls back into a finalized-registry check makes "open the cap before binding" impossible, so the apparent brick is dead code.
- Check the target's own tests for a behaviour before reporting it as a defect. When a test asserts the chosen direction, treat the direction as intended design. Why: a one-sided max in a redemption feed can be the documented policy for not pricing a depeg at par.
- For an early-return-based "gate blocks a healthy system" claim, confirm the gate's first short-circuit uses the quantity you think it does. Why: a raw-balance early return can pass on liquid funds alone, so a claim about a single unavailable valuation source is false as stated.
- Close gas-budget and stipend candidates by measurement: sweep capped calls to find the exact revert threshold, then grep every production call site for `{gas:`. No caller-side cap means verified-negative, not a finding. Why: a guard can be real yet unreachable under normal forwarded gas.
- When a stateful mock is the only reproducer, label the claim code-level and keep the finding count at zero unless the same outcome reproduces with the real collaborator. Why: a mock that flips on the second call proves the path exists, not that a production feed flips.
- Keep one focused `.t.sol` per hypothesis, run it with `forge test --match-path 'test/<name>.t.sol' -vv`, copy the passing file under the target's `findings/poc/`, and rerun the full suite before closing the ledger. Why: the focused run is the evidence, the full rerun catches collisions with inherited suites, and a claim without a passing harness never enters the deliverable.

## Reopening after a triage reply on a submitted report

Use when the operator pastes a program response about an already submitted report.

- Do not answer "the program rejected everything" from a reply alone. The reply rules on the submitted root causes and says nothing about code shipped afterward. Why: a fresh active set with new payout paths is a different root cause set and can still be payable under the same program.
- Treat each ruled finding as terminal and do not rebuild its PoC. Re-read the live `SECURITY.md` at repo HEAD and on the docs page for the current bounty window, exclusions, and severity table. A deadline change or a new exclusion class changes what is payable even when the old findings stay closed.
- Clone or refresh the repo at HEAD into a durable audit path, then size the delta against the submitted commit:

```bash
git clone https://github.com/<org>/<repo>.git E:/audit/<slug>/repo-head
cd E:/audit/<slug>/repo-head
git log --oneline --format='%h %ad %s' <submitted-commit>..HEAD
git diff --stat <submitted-commit>..HEAD
```

- Read the deployment manifest at HEAD, not the saved snapshot. Separate active set, retired sets, and addresses that exist only in source. Contracts not deployed on mainnet are out of scope when the current policy says so. Record them as watch items, not targets.
- Diff the old release tag to the new tag and the new tag to HEAD under `src/` separately. The first shows what changed in the active set, the second shows what is still unreleased. Prioritize call paths that the original report listed as not deployed or out of scope, since those are the new payable surfaces.
- Check whether the ruled findings were actually fixed in the new set. An empty diff means the code is still present, but the terminal ruling still binds; say so plainly instead of refiling.
- Update the local scope guard file with the new deadline and active addresses before any RPC or fork work, and back the file up first. Then classify each new surface through the validation gate: named victim, third-party asset, unprivileged trigger, one runnable PoC. Unverified deltas stay leads, not findings.

## Audit coverage matrix by keyword

Before choosing a surface, build a matrix of every audit PDF against the exact contract, file, and feature names in the paid tree: `pdftotext -layout`, then grep each text for the names (`VaultT4`, `operateOnBehalfOf`, `authGate`, `withdrawLimit`). A name absent from every audit is post-audit surface and should be prioritized; a name present in an audit body is prior art even when the finding title differs. Record the zero-mention rows in the coverage ledger so a later pass does not re-audit a mature core. Why: a new vault type or config module can ship live with no audit text mention, while a well-marketed core is covered by several firms and holds no fresh lead.

## Vendored fork versus upstream

When the target is a fork or reimplementation of a known protocol, formatting can make every line differ and hide the few semantic hunks.

1. Copy both versions to a scratch directory and run the repo formatter (`forge fmt` for Solidity) on both. Do not format the working tree in place.
2. Diff the normalized copies, then inspect every hunk. Filter imports, title/author comments, renamed contracts and added constructor arguments from the semantic set.
3. If the remaining hunks are only permission checks, KYC/sanctions hooks and initialization parameters, record the accounting as identical and stop. If a formula, rounding direction, storage write or state transition differs, that hunk is the audit target.

Why: a raw 2,000+ line diff of a Compound fork collapsed to 13 hunks after normalization and proved the accounting was unchanged, which closed the target instead of burning a pass on formatting noise.
