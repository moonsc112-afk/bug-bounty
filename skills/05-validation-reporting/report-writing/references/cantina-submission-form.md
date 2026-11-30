# Cantina submission form

Cantina is self-serve. One finding per submission; there is no bulk form. The program's `submissionFee` is charged per report. Read the saved program item JSON (`instructions`, every `assetGroups` entry with `outOfScope: true`, `submissionFee`, `kycRequired`) before drafting. A duplicate of a valid report may earn the fee back under the platform's pay-to-submit rules; a duplicate of a public known issue or an invalid report does not. A duplicate is not a payout.

## Fields

| Field | What to put |
|---|---|
| Target asset | The in-scope implementation or the closest listed asset. If the form lists only the program asset group, choose that and name the exact contract in the title and description. |
| Severity | The program's top-level severity, not a named impact bullet alone. A single bounded instance defaults to High unless the top-level Critical definition (direct/irrecoverable loss, protocol-wide or at-scale impact) is met. |
| Likelihood | High: publicly available tooling, no special access, no unrealistic conditions. Medium: specific but plausible. Low: highly specific confluence. Explain the attacker role and every precondition in the body. |
| Impact | High: theft or permanent freezing of a bounded subset of user funds. Critical: direct or irrecoverable loss at the top-level scale. Quote the units and the measured loss. |
| Finding Title | `[Bug class] in [contract/function] allows [actor] to [impact]`, specific and impact-first. |
| Risk | 512-character plain-text summary. Keep code identifiers intact: no spaces inside `Contract.function` or `camelCase`. Count the characters programmatically. |
| Finding Description | Use the six headings below. Long-form; code, commands and exact output are allowed. |

## Finding Description template

### Summary

Two or three sentences: what the bug is, where it is, who loses what. No throat-clearing.

### Finding Description

Root cause with `file:line`, the vulnerable code excerpt, the trigger path, the precondition, and the scope and known-issue check. State the commit and the in-scope path. Disclose mocked, substituted or simulated pieces.

### Impact Explanation

Concrete units and USD at the measured rate. Distinguish a live fork measurement from a unit harness. Say whether the loss is principal, unclaimed fees, or yield. Map to the program's top-level definition. A single bounded vault is High, not Critical, unless the top-level scale element is met.

### Likelihood Explanation

Attacker role, preconditions, why the path is plausible, and any privileged or off-chain gate. Do not hide a relayer, keeper, curator, or manager precondition.

### Proof of Concept

One runnable command and the exact output. Pin the fork block in `setUp`; a head-only run is time-sensitive and is not a reproduction. Include a negative control where possible. Attach the runnable test and the raw log.

### Recommendation

One to four concrete fixes, with a code snippet or invariant test. Name the regression test.

## Attachments and images

Text and code first. Attach the runnable PoC and the raw log. PNG evidence cards are optional and never a substitute for a runnable PoC. If the form accepts only images, render the source excerpt, the exact command and the output into one card; keep the runnable harness path in the text.

## Dedup and duplicate handling

Before spending the fee, search the program's existing findings or submissions by title and description for the affected function, behavior and impact, not only the published audits. A report can pass audit dedup and still duplicate an earlier submission. If the triager rules duplicate, do not resubmit or appeal with the same root cause. Check the platform's credit status: a duplicate of a valid report may earn the fee back; a duplicate of a public known issue or an invalid report does not. Record the duplicate ID in the engagement ledger and remove the report from the active queue.
