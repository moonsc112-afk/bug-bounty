# Handed-over report audit checklist

Use when asked to audit an audit report, dossier, or handed-over findings bundle. The goal is to decide which claims survive the engagement's own sources, not to restate the report.

## Procedure

0. When the report is named only by a definite reference and no file is attached, resolve the referent before asking: scan attachment and report directories by modification time, and search past sessions for the topic. Then state the interpretation in one short line and proceed. A missing attachment is not a missing task.
1. Separate descriptive claims from recommendations. Copy the report's numbers into a table and verify each against authoritative files: in-scope file list and pinned commit, statement counts broken out by dimension and level, severity set, per-round results, and totals. A PDF text extraction can scramble a table; reconcile the arithmetic before calling an inconsistency.
2. For every finding the report recommends submitting, search the authoritative statements file for each keyword of the behavior and quote the matching statement with its id, dimension and level. A decisive statement that already accepts or knows the same behavior kills the recommendation, even when the report supplies a rebuttal. A rebuttal inside the report is an argument, not evidence. Never accept the S-id cited by the report as the governing statement. Search every statement whose quote matches the behavior and quote the one that actually governs; a report can cite a gas-cap statement for an auto-flush finding while a keeper statement is the one that decides it. Check the dimension as well as the level: a `true_finding = decisive` statement rejects the issue outright, a `known = decisive` statement is terminal prior art, and a `true_finding = leans_accepted` statement rejects only the top three severities, so a Low candidate is still Dismissed.
3. Re-rate severity under the engagement's own severity rules, especially denial of service: check locked-fund duration, time-sensitive availability, and permanent-lock conditions. Do not inherit the report's label.
4. Check program mechanics the report may omit: minimum accepted-issue counts, accepted-to-submitted ratio gates, how borderline submissions affect those gates, and which severities are rewarded. A technically true Low can still be a bad submission.
5. Inventory the delivered bundle, including any supplied archive, for the PoC files, drafts and logs the report cites. When absent, record the pass counts as claimed and unverified, and state what part could actually be executed. Never promote a reported number to a reproduced result.
6. Record the environment actually available for reproduction, such as tool versions named in the report versus installed. An unavailable version is a stated limitation, not a defect claim.
7. Emit a table of claim | verdict (accurate, overstated, unsupported, wrong) | exact evidence with path and line or statement id | corrected wording. Close with one verdict on whether the recommendation is sound.

## Statement file schema

The engagement statements file is usually a list of files, each with a list of statements. A statement carries `dimensions`, and each dimension carries a `level` (`decisive` or `leans_accepted`) plus optional `fails` rule ids. Common dimensions are `true_finding`, `known`, and `scope`.

Count unique statements separately from level assignments. One statement can carry several dimensions, so summing decisive and leans levels across dimensions overcounts the corpus. Report the statement total and the assignment counts as separate numbers. A report that quotes assignment counts as statement counts overstates the corpus even when every individual assignment is correct.

## Delegation

Give the report audit its own parallel branch when other agents sweep the code. Write an independent verification note with file and line evidence before reading any delegated summary, then compare. A child summary is a lead, and an audit memo that merely repeats the report has no value.

## Pitfalls

- Do not treat internally consistent totals as proof that the recommended action is sound. A report can count correctly and still recommend a finding its own decisive statements dismiss.
- Do not turn a known-issue rebuttal into a novelty argument. The authoritative statement decides.
- Do not silently edit the report to fix a claim. Produce corrected wording in the memo and leave the source artifact intact.
- Do not report an absent artifact as a failed test. Absence means unverifiable, and the honest label is claimed, not reproduced.
