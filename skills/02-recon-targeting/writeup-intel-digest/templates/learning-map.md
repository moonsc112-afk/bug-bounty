# Learning map: what a link drop teaches

Use when the operator asks what can be learned from a shared post or repo, not
what it says (`skill apa yang bisa dipelajari`, "ada skill buat kita gak"). The
deliverable is a map from source mechanic to an artifact he can build, ordered by
value on his stack, not a reading list.

## Shape

1. One-line framing: how many learnable items there are, how many touch the
   paying stack, and which item is surprisingly the best one.
2. Verdict table, one row per skill:

| # | Skill | Source | Status | On-stack value | Effort |
|---|-------|--------|--------|----------------|--------|

Status is one of `baru`, `baru transferable`, `sudah dimiliki`, `setengah baru`.
Effort is an estimate in hours, labelled as an estimate.

3. One section per skill, in table order, each with exactly five parts:
   - Mechanic: what the source actually does, with file-level evidence (script
     name and byte size, the file that implements it, the exact command or
     payload). Never a paraphrase of a feature list.
   - On-stack adaptation: the concrete substitution that makes it apply to
     EVM/Solana, or an explicit "not transferable" with the reason.
   - Artifact: the file to build and where it lands.
   - Pass gate: the check that proves it works, stated so that it can fail.
   - Effort.
4. Supporting numbers: corpus size, overlap with the local library, staleness
   count. These turn relevance into a ratio the operator can act on.
5. Recommended order, one clause of rationale per step.
6. A short do-not-build list: items that duplicate an existing skill or belong
   to a stack he does not sell.

## Rules

- Every row needs a file you read, not a sentence you were told. If the evidence
  is a README claim, label it a claim in the row.
- A pattern already named in `references/bug-pattern-transfer.md`, or already in
  the local skill library, is `sudah dimiliki`. Say so and move on instead of
  proposing a second copy under a new name.
- Rank by whether it can change a paid outcome, not by how interesting it is. A
  generator script inside a stale repo can outrank the headline product. When no
  item touches a paid outcome, rank the harness and library-maintenance mechanics
  by the session time they save, and state plainly that on-stack value is zero.
  WHY: forcing a payout framing onto a zero-relevance drop invents value that is
  not there, while dropping the harness lesson throws away the only reusable part.
- Before proposing a scoring rubric, threshold table or scorecard borrowed from
  another domain, check which local skill owns that gate. This library declares
  single gate owners (for findings, `finding-validation-gate`), so the borrowed
  artifact lands as an anchors-and-automatic-fails appendix inside that gate,
  never as a second scoring file. WHY: a parallel scorecard splits the decision,
  and the operator then has two standards to reconcile on the same finding.
- Say which item is the best one even when it arrives from an off-stack domain.
  A game-dev or graphics repo can carry the strongest harness mechanic in the
  drop, and the framing line should admit that instead of ranking by topic.
- Close with the numbered menu, on-stack option first.
