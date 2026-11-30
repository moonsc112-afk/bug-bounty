# Dedup over a local findings corpus

Use this only when dedup is automated over a local findings directory instead of a web search. The scoring index has to be cleaned or every candidate looks like a duplicate.

- Exclude dependency directories (`lib/`, `node_modules/`, `target/`, `out/`, `vendor/`) from the scan. Vendored READMEs and CHANGELOGs otherwise dominate the hit list with irrelevant token matches.
- Never score tokens from the program name. Every document in that program matches and is reported as a duplicate.
- Drop query tokens that appear in more than roughly 30% of scanned documents, and keep an English stopword list. Generic words such as `vault`, `loss`, `funds`, `until` otherwise turn every finding into a duplicate.
- Collapse byte-identical documents by content hash and keep a copy count. Worktrees and mirrored repos otherwise inflate the apparent evidence.
- Cap the evidence rows written back to the ledger so the status view stays readable; keep the full ranked hit list in a JSON report.
- Design network-backed sources as best-effort: record the source as unavailable and continue on local results rather than failing the stage.
- Test the gate with both a known duplicate AND a novel hypothesis. A positive-only test cannot reveal false positives.
- Seed any agent doing the dedup with a named impact hypothesis, not a generic "find bugs in this file" instruction. Generic exploration reproduces the same non-duplicate-free results everyone else gets.
