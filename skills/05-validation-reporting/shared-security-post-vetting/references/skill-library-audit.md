# Auditing a skill-library repo before adopting or porting it

A pack of N `SKILL.md` files is a content library, not an executable. Judge it on
four axes: does the count match the claim, does each file fit the loader, is the
content real, and what does adoption cost in the local library.

## 1. Counts line up

- `git ls-files '*SKILL.md' | wc -l` against the README badge and the generated
  manifest (`claude-skills.json`, `site/data/skills.json`). State which source
  you counted: a badge can lag a merged PR, and a manifest can list a file the
  tree does not carry.
- `gh api 'repos/<o>/<r>/pulls?state=open&per_page=100' --jq length`. Skill-adding
  PRs that never merged mean the pack is narrower than the post implies. Name the
  missing classes (CSRF, CORS, SAML) rather than only a number.
- `ls Skills | wc -l` for categories, then check the count is not inflated by
  splitting one topic into a dozen stubs (14 wireless skills under 1,000 words
  each reads as 14 skills and delivers one).

## 2. Each file loads

- Parse every frontmatter block and assert `name` equals the folder. Count
  descriptions over the harness cap: Claude caps `description` at 1,024
  characters, Hermes' router wants about 60. Over-cap descriptions truncate or
  reject at discovery, which is exactly the auto-load claim the post makes.
- Per-file word counts, not an average. A 44k to 63k word `SKILL.md` is a pasted
  course, and one load blows the context. Report the largest files and the total
  footprint (words x 1.35) so the reader can price a full load.
- Structure coverage: how many files carry trigger phrases, agent instructions,
  or a references section. A pack where nothing cites sources is a checklist
  conversion, and the verdict should say so.

## 3. Content is real

- Spot-check flags and CVEs against the upstream tool's own docs. `jwt_tool -X a`
  is the alg:none exploit, not algorithm confusion (that is `k`). One wrong flag
  costs the reader a failed run and trust in the sheet.
- Grep for corrupted prose: duplicated clauses, half-spliced sentences, empty
  TODO sections. Converted checklists carry them.
- Hidden characters: `unicodedata.category(ch) in ('Cf', 'Cc')` over every file.
  Zero-width or bidi characters in a pack that ships agent instructions are a
  finding, not a formatting quirk.
- Grep hits for override phrases inside code fences are example payloads, not
  directives to the agent. Read the surrounding section before calling a pack
  hostile.

## 4. Adoption cost

- Installer: read `install.sh` for network calls, rc-file writes and the target
  path. Copy-only is clean; the default target (for example
  `~/.claude/skills/<name>`) decides what the operator must later remove.
- CI: a workflow triggered by `issue_comment` with `contents: write` and
  `pull-requests: write` is a privilege path unless it checks
  `author_association`. A PR that adds that gate can be closed unmerged, so read
  the workflow file at HEAD, not the PR list.
- Overlap: map the pack's categories onto the local library before recommending
  it. Sixteen web skills that duplicate report-derived `hunt-*` files add index
  cost, not coverage; a blockchain bounty operator gains nothing from a pack with
  no contract surface.

## 5. Porting into Hermes

- Clone inside WSL. Windows Defender deletes payload files seconds after
  checkout (`git status` shows `D`), and it does the same to files you copy into
  a Windows skills tree, leaving dangling reference pointers.
- `platforms:` gates availability: `platforms: [linux]` on a Windows host makes
  `skill_view` return "not supported on this platform", so documentation-only
  skills must list `windows` and `macos`.
- Rewrite `description` to the Hermes router (about 60 characters) and keep the
  upstream trigger text in the body.
- Split course-length files: one reference per upstream `## Day`/`## Capstone`
  section plus an index table in `SKILL.md`.
- Verify a split by line containment, not word parity: every non-empty upstream
  line must appear somewhere in the port. Counts stay equal while a section is
  gone.
- Keep a `NOTICE` at the category root with the upstream licence text, the pinned
  commit, and the list of ported files; record deliberate omissions so the next
  sync does not restore them.
