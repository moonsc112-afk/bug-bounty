# Splitting an oversized SKILL.md

Trigger: `SKILL.md` approaches or exceeds the ~100k character cap, patch attempts are refused, or one skill has accumulated a whole register or incident log.

## Procedure

1. Snapshot: copy `SKILL.md` to `SKILL.md.bak-<date>` and record the LF-normalized length.
2. Parse the frontmatter (`^---\n.*?\n---\n`), then split the body at every `^## ` section. Keep section text verbatim.
3. Classify sections. Keep in `SKILL.md`: When to Use, hard rules, procedure pointers, and the index. Move per-target verdicts, incident notes and domain depth to `references/`, grouped by month or topic, not one file per section.
4. Write each reference with a one-line header and the sections unchanged. Rebuild `SKILL.md` as frontmatter, a one-paragraph purpose, the kept sections, an index table linking every moved entry to its file, and a References list.
5. Correct known-wrong or stale entries during the move by replacing the text, never by appending an UPDATE block. A split is the moment to fix the record.
6. Verify: every original section title appears exactly once across `SKILL.md` and the references; the new `SKILL.md` is below the cap; `skill_view(name)` loads and lists the new references; the backup exists.
7. Run the skill's own audit or validation script if it has one.

## Pitfalls

- Native Windows Python cannot open `/e/...`; pass `E:/...` paths.
- In git-bash, a heredoc that ends mid-quote can print a syntax error after the Python script has already run. Check the files on disk and the new size instead of trusting the exit code.
- Do not leave the moved body in place "for safety"; keep the backup file and remove it from `SKILL.md`.
- An index anchor generated from a renamed heading breaks silently. Use the actual heading text and a GitHub-style anchor, or link the file without an anchor.
- A skill with dozens of one-section references is the failure shape. Group by topic or month and extend an existing reference before adding another.
