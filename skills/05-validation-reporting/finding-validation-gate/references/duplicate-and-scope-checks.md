# finding-validation-gate reference

Material moved out of SKILL.md. Load on demand.

### HackerOne scope and public-duplicate pass

Do this mechanically; the policy summary card is not the scope list.

- Scope: `curl -sS -L https://hackerone.com/teams/<program>/assets/download_csv.csv`, then parse `identifier`, `asset_type`, `eligible_for_bounty`, `eligible_for_submission`, and `max_severity`. A 200 on the program page or a search result does not prove the package is listed.
- Asset-level duplicate base rate: fetch `https://hackerone.com/<program>/policy_scopes` and read the `Resolved Reports` count for each asset; `https://hackerone.com/<program>/hacktivity` lists recent resolutions but hides titles for private programs. The count is not a duplicate check, it is the prior-art base rate. When several reports have resolved on the same executable or asset, a private duplicate is plausible: state duplicate confidence as a percentage and never `no duplicate`.
- Full policy: fetch `https://hackerone.com/<program>` with a stealth browser (`browser_fetch`, `solve_cloudflare=true`). The ordinary extractor collapses sections and hides the Android and iOS out-of-scope lists. Search the full text for `duplicate`, `known issue`, `out of scope`, and the platform-specific exclusions before framing impact.
- **Secondary scope can cover an asset absent from the structured list.** A
  first-party component such as a browser extension, desktop helper, or SDK can
  be missing from the scope CSV and still fall under a prose clause such as
  "Any resource that is verified that belongs to us" with a named verification
  channel. Treat it as unresolved, not out of scope: quote the clause, draft the
  exact question to that channel, and keep the report out of the send kit until
  the program answers. WHY: the asset list catalogs named assets, and a
  first-party product can be payable only through the secondary clause;
  submitting without confirmation risks an N/A ruling.
- Public duplicates: fetch `https://raw.githubusercontent.com/ajaysenr/HackerOne-Disclosed-Reports/main/index.json`, filter `program_handle`, then search `title` and `weakness` for the component and bug class. Compare root cause, entry point, impact, and fix line by line. A related report on the same feature is not a duplicate when those four differ; it is a duplicate when the same root cause and the same impact are already covered.
- Private duplicates: the disclosed archive and hacktivity cannot show private reports. Report `no public duplicate found; private known issues not checked`, never `no duplicate`.
- Policy exclusions are a separate kill from duplicates. Re-read the Android out-of-scope list before assigning severity: clickjacking or content spoofing without significant impact, crash-only malformed-intent findings, best-practice notes, and PoCs that need a third-party app are commonly excluded even when the component is in scope.
- Read the verb in a policy line. `will be rated as low` is a severity cap, not a kill; `will be closed as invalid` is a kill. A desktop or local finding covered by "issues requiring local account access ... will be rated as low in most of the cases" is in scope at Low even when its technical CVSS is 5.5 Medium. Preempt the "ability to reverse-engineer an application, lack of binary protection" exclusion by stating the finding is the shipped runtime behavior, such as a hardcoded fallback key used at startup, not the ability to unpack the bundle.

When a report cites the owner's own review as its grading, search the local
engagement directory for that review before calling the citation unsupported.
An internal owner review may exist only as a working copy and appear in no
public repo; the citation stands when the owner is the author. Say the review
is not public, not that it does not exist, and quote the exact graded lines.
WHY: "absent from the public audit bundle" and "does not exist" are different
claims, and the first does not stop the owner from recognizing their own
grading.

**Search the platform's existing submissions, not only published audits.** Open
the program's findings or submissions list and search titles and descriptions
for the affected function, behavior, and impact. An earlier submission is prior
art even when no audit names it. A report can pass audit dedup and still
duplicate an existing submission. Do this before spending a submission fee.
Why: a triager compares against the program's own submissions first, and a
clean audit-only dedup table does not protect the fee. An acknowledged design
decision kills the finding. New code touching the same surface re-opens it;
check commit age, not listing age.

**Quantify duplicate risk before a deep dive, not only before a fee.** The moment
a candidate appears, list the program's already-paid or accepted findings (the
platform findings list, published writeups, and audit issues marked Acknowledged
or Fixed) and reduce each to one line: faulty function or field, trigger, impact.
Match the candidate to that list by ROOT CAUSE, then state duplicate confidence
as a percentage naming the prior-art item it rests on. Above roughly half, do not
deepen the candidate until you name the differentiating fact (a distinct root
cause, a newly reachable caller, or a materially larger impact) and verify it.
Report that number whenever the operator asks how likely a duplicate is, and rank
competing candidates by it. WHY: depth is the expensive resource, and a candidate
already covered by a paid finding is a zero however clean the PoC.

When the program page links completed audit
reports, read each one for the exact mechanism claimed, including the composition
of two individually safe functions. If the link is a GitBook file block and the
PDF URL is not in the rendered page, search the exact report title plus
`filetype:pdf`, download it, run `pdftotext -layout`, and grep for the affected
function. A remediation status of `ACKNOWLEDGED` is prior art even when the
recommendation was not implemented. Treat a handed-over report's assertion that
nobody previously composed the mechanisms as a lead to verify, not as evidence of
novelty; an audit issue that already describes the same composition is terminal
prior art. Treat every status in a listed audit's finding table as a dedup bar:
`Acknowledged`, `Risk Accepted`, `Code Partially Corrected` and `Fixed` all make
the mechanism known, because the general eligibility clause bars previously
documented mechanisms even when the page's known-issues list is shorter. Dedup
is by root cause: a new trigger, a new victim, or a new impact on the same
branch is still the same finding unless the program's severity matrix explicitly
splits impacts. WHY: a variant that differs only in the trigger reads as novel
to the author and as a duplicate to the triager. A fix present only on a dev branch or in a newer deployment is not
proof of novelty when the original issue was acknowledged.

**An owner's own audit is a grading instruction.** When that audit grades two variants of the same root cause differently (for example, a full-exit variant LOW because a safe function is one call away, and a partial-exit variant MEDIUM because no atomic safe path exists), the audit has drawn the severity boundary. File against the variant it grades highest and quote the grading; if the lower variant is already filed, add the higher variant as a follow-up with its own PoC and the audit's grade, not as a second report, because the platform dedups by root cause. WHY: a triager reads the filed lower variant as the whole finding, while the owner's own split is the strongest evidence that the sibling variant is distinct.

Before calling a newer release unaudited, extract each listed PDF with `pdftotext -layout` and compare the audit's pinned commit or PR with the release source diff. The release's `VERSIONS` entry is often added in a later commit than the code it names; when the audited PR is the code that became the release, the surface is covered even though the report predates the version entry. Also compare the report's file list with the files actually changed: an unchanged component with an existing report is not a fresh surface. WHY: treating version timestamps as audit coverage invents novelty and spends the submission fee on a duplicate.

**Mitigation regressions are still dedup candidates.** When the candidate lives in code added to remediate an earlier audit finding, open that finding and its developer response before drafting. A new rounding error or over-correction in the same branch is a variant of the audited root cause, not a new root cause, unless the program's severity matrix explicitly splits the impact class. Quote the original finding and the response in the report, explain the difference (for example, attacker theft versus value destruction by the fix), and grade conservatively: a public audit makes the branch prior art, so the submission fee is not credited when the triager calls it a duplicate. Submit only when the new impact is independently payable under the matrix and the original finding or response did not describe the mechanism.

**A fixed audit finding with an incomplete fix is still a known-issue risk.** Re-run the post-fix source against the exact guard the original finding did not cover. A fix that corrects a returned value can leave the same post-swap charge outside a hard cap; report that residual defect only when it is a distinct guard bypass with a distinct impact, name the exact line the fix missed, and state plainly that the original finding is prior art. Expect a known-issue or variant ruling, disclose the overlap, and do not present the cap bypass as clean novelty. A public web and GitHub search is not a substitute for the private findings list when the program gates submissions. Verify the remediation that actually shipped, not the audit's recommended patch: the fix may land on a different path (a keeper roll, a cleanup hook) that closes the audited case while leaving your trigger untouched. Scope the report to the path the deployed fix does not cover, name the shipped fix and the untouched path, and price the duplicate risk accordingly.

For repo-hosted
targets, also check the
fix PR's merge state and the comments on any closed fix PR: an unmerged fix
with a maintainer rationale is an intended-behaviour ruling, not an unfixed
bug, and a fix merged only into a non-release branch is not present in the
shipped code. An open PR whose body names the exact behavior as fixed is a dated internal record under a previously-known-issue clause; price that root cause at zero even when a local PoC passes and hunt a different root cause. When a maintenance document says a gap is unpatched, re-read the
current source and run a targeted probe before repeating the claim; docs can
lag the code in both directions. WHY: a doc or a closed PR is a snapshot of an
argument, while the gate has to judge the code that is actually deployed.

Read the product documentation linked from the program page for the affected
feature, not just the bounty page and `SECURITY.md`. Source NatSpec counts as
product documentation: grep the affected action's comments and README for the
same mechanism and any stated mitigation (`recommended`, `avoid`, `must not`,
`cap`) before calling it new. A comment that tells operators to zero a cap or
block buys during a pending action is an accepted-risk statement, even when no
external audit names it. A sentence that names the
behaviour and calls it intended ("this is a feature, not a bug") plus an
explanation of the dilution or drain is an intended-behaviour ruling: quote it
in the report and either rebut that exact claim with the PoC or kill the
finding. Why: a design note in the product docs is still the owner's
classification, and a triager will find it even when the bounty page never
mentions the mechanism.

A documented configuration choice is not a code defect. When the protocol's own
docs say a parameter disables a guard, a PoC showing the consequence of that
value proves a config risk, not a bug. Kill it unless the docs promise the
guard is mandatory and the affected instance is in the covered production set.
Read the live config and listing of every affected instance before treating a
mechanism demo as a payable finding.

**A documented nonzero use kills a "must be zero" invariant.** Before claiming a
field must be zero or empty because a sibling check enforces that, grep the type
comment, README and changelog for a legitimate nonzero use: a native bridge fee
paid through `value`, a native input amount, a gas reimbursement. A mocked
response that sets the field is code-path evidence only, not proof the
production API can return it; the program's invariant list and API
trust-boundary decision then decide scope.

**The target's own tests can be the intended-behaviour ruling.** Before calling
a panic, revert, or failed claim a defect, grep the test tree for the exact
error constant, panic string, and entry point. A test that asserts that failure
and then succeeds after the eligibility condition changes encodes the owner's
intent; an open upstream issue or a code asymmetry does not override it. Why: a
test that expects `PENULTIMATE_NOT_EXIST` immediately after stake and passes
after one epoch advance is terminal evidence that the join-epoch failure is by
design, and a report built on it is a guaranteed rejection.

Before calling a non-zero stored field a defect, byte-verify the state flags and
array occupancy that the deployed program itself checks. A cleared active-debt
flag, an empty borrow-slot region, and a stale timestamp are the intended
post-repay state, so the resulting zero-value refresh and the later liquidation
rejection are expected behaviour. Derive the field offsets from the SDK IDL's
account type order: a source struct walk or a sentinel-byte pattern can land in
padding and manufacture a fake defect region. An unattributed aggregate is a
lead, never a victim count.

When public material is near but not the same mechanism, answer the objection in
the report. Name each adjacent item, the file and function it concerns, and the
precondition that differs from this finding. WHY: triagers group adjacent public
research on the same program with a new report, and an unstated distinction is
read as an undisclosed duplicate.

### Scoring a local findings corpus for duplicates

When dedup runs over a local findings directory, load
`references/dedup-corpus-scoring.md` for the scoring-index cleanup rules before
trusting any duplicate score.
