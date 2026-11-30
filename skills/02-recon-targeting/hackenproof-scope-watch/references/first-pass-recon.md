# HackenProof first-pass recon

Use this after a scope baseline when the operator wants the programs dug into, not merely watched.

## Extract the rules first

From the same `data['programs-<slug>']` dict used for scopes, read `programRules`, `focusArea`, `disclosureGuidelines`, `eligibilityAndCoordinateDisclosure`, and `sla`. Strip HTML tags and collapse whitespace before reading. Record explicitly:

- reward table and any formula tied to funds at risk;
- KYC requirement, submission fee, minimum reputation gate (null means no gate);
- whether AI-generated reports without a runnable PoC are rejected;
- disclosure and simultaneous-submission restrictions.

A reward formula tied to funds at risk needs an impact simulation, not just a code path. Do not rank such a target by reward ceiling alone.

## Clone the pinned refs sparse

Scope URLs are `blob` or `tree` links that carry the exact tag or branch. Clone that ref, not the default branch.

```
git clone --depth 1 --filter=blob:none --no-checkout --branch '<tag-or-branch>' <url> <dir>
git -C <dir> sparse-checkout init --cone
git -C <dir> sparse-checkout set <path-from-scope-url>
git -C <dir> checkout -q
git -C <dir> rev-parse HEAD
git -C <dir> describe --tags 2>/dev/null || true
```

An annotated tag can warn that it is not a commit. `rev-parse HEAD` still resolves the peeled commit; verify it and keep the hash in the report. Sparse checkout keeps large monorepos to a few megabytes.

## First-pass report shape

1. Scope map table: program, unique scope count, pinned commit, reward, rep gate, KYC, fee.
2. Rules summary, including the PoC gate.
3. One section per program: files read, core flow with function names, concrete file and line references.
4. Hypotheses labelled as hypotheses, each with the exact code path that would confirm or kill it.
5. A killed-hypotheses table: one row per theory closed, naming the file:line, constant or struct that closed it, so a later pass does not re-open it without new code.
6. An explicit statement that no finding is confirmed and no PoC exists yet.
7. PoC next steps, with a cloud offload recommendation when toolchain or proof execution is heavy.

## Pitfalls

- Duplicate scope rows on a program page are common. Deduplicate by target URL before claiming an asset count.
- Do not promote a static analyzer warning from third-party code or an intended proxy delegatecall into a candidate finding.
- Ending at a watch or snapshot invites the follow-up question asking why the code was not examined. Deliver the first pass in the same turn that sets up monitoring when the operator asks to dig.
- Do not re-open a hypothesis an earlier pass killed without new code. Check the constant return (`should_allocate_aliases` is a build-time TRUE, not a hint), the struct a guard actually reads, and the hint implementation before writing another theory on the same path. WHY: a negative result is only useful if the next pass can trust it, and without the closing file:line the same hour is spent twice on code that was already cleared.
