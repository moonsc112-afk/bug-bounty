# Static source falsification and artifact hygiene

Use these checks before a config-dependent lead reaches a fork, and before any generated ledger leaves the workspace.

## Kill config hypotheses from recorded deployment args

Read the repo's recorded deployment JSON for the paying chain and verify the constructor or initializer arguments. A zero interval, zero cap, disabled flag or sentinel address can make an otherwise plausible mechanism dead code on the recorded deployment. Cross-check that the project's unit tests use the same configuration, since fixtures often exercise a non-deployed branch.

Why: a growth cap, snapshot window or timelock that looks exploitable in source can be inactive in the deployed config, and a passing fork PoC then proves only the test fixture. Record the falsifying args as the closing artifact and park the lead if live config has not been read.

## Require resolvable citations in delegated ledgers

Tell read-only reviewers to cite full repo-relative paths. Shortened filenames such as an acronym instead of the real contract name break automated citation checks.

Why: citation verification walks a path list, and an abbreviation that is not a real basename silently fails the check even though the reviewer read the right file.

## Machine-check generated Indonesian artifacts

After writing any report, ledger or chat summary for this operator, scan the file for em-dash and for stray CJK or Korean tokens introduced by mixed-language output. Replace them before delivery.

Why: one non-Latin token in an otherwise Indonesian deliverable breaks the standing no-em-dash and language format rule even when the analysis is correct.

## Treat an unreadable audit text layer as a gap

When a PDF yields almost no extractable text, record its finding titles as an unread known-issue source instead of marking that class clean.

Why: an analyzer or reader that cannot see the PDF emits no artifact that could close the class, and a clean verdict overstates coverage.
