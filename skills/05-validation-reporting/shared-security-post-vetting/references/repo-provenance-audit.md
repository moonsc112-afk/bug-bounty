# Repo provenance and star velocity

Use when the promoted repo is weeks old, several repos share its name, its
claimed upstream 404s, or the post asserts "heating up this week". This is a
separate axis from `references/tool-verdict-audit.md` (does the scanner find
real bugs): provenance answers *which codebase you are about to run*.

## 1. Establish which repo is the project

- `gh api repos/<org>/<repo>`: a 404 means deleted or renamed, not private.
- Enumerate claimants:
  `gh api "search/repositories?q=<name>+in:name&sort=stars&per_page=15" --jq '.items[] | "\(.full_name) ★\(.stargazers_count) \(.created_at[0:10]) \(.description[0:90])"'`
- Read every description for claim language: "community continuation",
  "original repo developer", "source backup", "global edition", and the
  Chinese fork markers `二开` / `增强版` (second-dev / enhanced). Those words
  are the fork-family map, and the post names only one member.
- Count maintenance per claimant before choosing: `SKILL.md` files, test files,
  docs, release cadence. The claimant with the most stars is not always the one
  whose tree is being fixed.

## 2. Date the claim with git metadata

- Preserved history: commits dated BEFORE the repo's `created_at` (history was
  pushed after the repo was made).
- Re-uploaded tree: every commit dated at or after `created_at`, often minutes
  after it.
- Compare `gh api repos/<org>/<repo>/commits/<sha> --jq '.commit.author.date'`
  against `created_at` from the repo metadata before repeating "original
  developer". A same-day re-commit undercuts the claim while leaving the code
  identical.
- Content identity is a tree hash, not a story:
  `gh api repos/<a>/commits/<sha> --jq .commit.tree.sha` vs the other repo's tag.
  Equal hashes mean identical trees; unequal hashes mean diff them.

## 3. Diff the two candidates at equivalent refs

```bash
curl -sL "https://codeload.github.com/<a>/tar.gz/<sha>" -o a.tgz
curl -sL "https://codeload.github.com/<b>/tar.gz/<tag>" -o b.tgz
mkdir cmp && tar -xzf a.tgz -C cmp && tar -xzf b.tgz -C cmp
diff -rq cmp/<dirA> cmp/<dirB> | wc -l   # then read the list
diff -u cmp/<dirA>/<file> cmp/<dirB>/<file>
```

Ten differing files out of a few thousand is a one-line verdict: same codebase,
different branding plus a different update target. Read the differing files
before summarising; the update/install pair is where the risk sits.

## 4. Read the update source, not the README

- `grep -n "Repo\s*=" selfupdate/*.go` or the equivalent constant, and the
  installer's download URL. Whoever controls that name controls every future
  update of every installed copy.
- A hardcoded target pointing at a deleted org/repo is the highest-severity
  finding in a fork war: the freed name can be registered by anyone, and the
  next self-update pulls their release.
- Check whether the mechanism still exists in the current release:
  `gh api repos/<org>/<repo>/contents/selfupdate` (404) and
  `grep -ac selfupdate <binary>` (0). Removing it closes the vector, so report
  the closure instead of repeating an old issue thread.

## 5. Verify the artifact you would actually run

- `curl -sL .../releases/download/<tag>/SHA256SUMS`, download the asset,
  `sha256sum -c SHA256SUMS`. `FAILED open or read` for assets you did not
  download is not a mismatch; report only the lines you fetched.
- `unzip -l` and `find` the archive: a release that is one binary plus config
  plus skills has no business shipping DLLs, installers, or base64 blobs.
- Check for a signature. Unsigned `SHA256SUMS` hosted beside the binary only
  binds the two to each other: a takeover of the release account regenerates
  both. Say "matches the published checksum", not "verified safe".

## 6. Binary string scan (Go and Rust release binaries)

- Extract hosts, not IPs. CIDR tables from stdlib and bundled wordlists flood an
  address regex with route-table noise and sample-lab addresses, so the IP list
  is unreadable and answers nothing.

```bash
grep -aoE 'https?://[^ \t"]{4,120}' bin | sort -u > urls.txt
grep -aoE '^https?://[^/]+' urls.txt | sed 's#https\?://##' | sort | uniq -c | sort -rn | head -40
```

- Host histogram is the verdict: taxonomy and doc domains (mitre, owasp,
  w3.org), the configured LLM endpoint, and a search backend are normal.
  Analytics hosts (posthog, sentry, mixpanel, segment, google-analytics) are
  the finding.
- Check context before calling a keyword telemetry:
  `grep -aoE ".{50}telemetry.{50}" bin`. `amplitude` inside an SVG attribute
  table and a `*_CONTEXT_TELEMETRY` internal counter are not analytics.
- Find the opt-in switch and quote its default. An update check gated behind an
  env var that is off by default is the honest answer to "does it phone home".

## 7. Star velocity, measured

`https://api.star-history.com/svg?repos=<org>/<repo>&type=Date` returns an SVG
whose star curve is a single bezier path. Parse it, do not eyeball it:

- Curve: `<path fill="none" stroke="#rrggbb" d="M...">`; after the initial `M`,
  relative `c` segments with 6 numbers each. Accumulate deltas to sample points.
- Scale: tick paths `<path stroke="currentColor" d="M0 <y>h-1"/>` give the y
  coordinates, and the SVG's own text labels give the value per tick (5K, 10K,
  20K). Read both; never assume the step.
- Convert each sample's y to a star count, take the last three or four deltas,
  and divide by the interval implied by the date labels.
- Caveats: the chart clips at the top axis value and caches, so its last point
  can sit below the live `gh api` count; compare the two and label which is
  which. Requesting several repos in one call can be refused outright
  ("GitHub refused access to <repo>"); request one per call.
- Use it to answer the actual claim. "Heating up this week" is true when the
  last few samples carry thousands of stars each; a repo that grew steadily for
  a year is a different sentence even if its total is bigger.
- Fork/star ratio is a second, weaker signal. Above roughly 30 percent on a
  two-month-old repo is plausible for a clone-and-self-host tool and is also
  the shape of farmed engagement: state it as an observation.

## 8. Trial economics for a source-built stack

- Prefer the published binary or image for the first functional test. A
  `docker compose build` of a Go plus Next.js stack pulls base images per stage
  and runs `apt` inside each one; mirror throughput can stall it for tens of
  minutes while the release binary is a single download.
- Keep container lifecycle out of probe batches. A forced removal inside a
  chained command trips the destructive-command gate, the whole batch never
  runs, and the wait consumes the session.
- When the host cannot run it, name the limit that was hit (no engine, free
  disk, capped WSL memory) and price the offload instead of proposing the
  install blind.

## 9. Verdict shape

Four independent lines, because the post only ever asserts the first:

| Line | Evidence |
|---|---|
| Real | tree exists, release assets re-hashed, archive contents listed |
| Which codebase | claimant graph, commit dates vs `created_at`, tree diff |
| Maintained | commit spread over four weeks, releases, test files, open issues |
| Safe to run | checksum signed or not, runtime socket mount, `curl` piped to shell |
