# Verifying install-count and leaderboard claims (skills.sh)

Worked recipe for a post that quotes "N million installs" for agent skills. Every step is a
public read, no login.

## 1. What the number is

skills.sh (Vercel) ranks skills by anonymous telemetry from its CLI. The FAQ states: "The skills
leaderboard is powered by anonymous telemetry data from the skills CLI... only aggregate skill
installation metrics." The CLI doc adds that it sends "the skill name, skill files, and a
timestamp", on by default, with `DISABLE_TELEMETRY=1` as the opt-out.

Consequence to state in the digest: an install count measures `npx skills add` runs, not downloads,
reviews, retention or safety. A repo with tens of stars and a million installs is an anomaly to
name, not evidence of demand.

## 2. Recompute the combined total

1. Pull the live chart (`https://www.skills.sh`, or `/trending`, `/hot`) and match every card in
the screenshot to its live row. The printed rank must equal the live rank; if it does not, the
screenshot is older than the chart and every number has moved.
2. Sum the rows the post actually shows. Note the two different totals: cards as printed, and live.
3. Count distinct repos. A top-10 can hold 3 rows of one repo and 2 of another, so "combined"
   counts chart rows, not projects. State both numbers: rows sum and distinct-repo sum.
4. Check for renamed clones before trusting any row (see section 4).

Case studied (2026-12-02 post, 10 cards): cards summed to 19.7M, live chart the next day to 20.0M,
and 5 of the 10 rows belonged to 2 repos. The caption's "20M+ combined" is the rounded row sum.

## 3. Read the audit triad correctly

`https://www.skills.sh/audits` combines Gen Agent Trust Hub, Socket and Snyk and prints three
fields per skill: label, alert count, risk level. They disagree on single rows (`Safe` plus 0
alerts can still carry `High Risk`, as design-mobile-apps did). Quote both fields and never
translate `Safe` into "audited clean".

## 4. Renamed clones inflate chart rows

Compare the listing's tree against the likely upstream with the GitHub trees API and compare blob
SHAs, not file names.

| Item | Upstream | Listing |
|---|---|---|
| Repo | sleekdotdesign/agent-skills | designed-by-ai/skills |
| Blobs | 10 | 10, 9 with identical SHA |
| Only difference | `name: sleek-design-mobile-apps` | `name: design-mobile-apps` |
| Stars | 604 | 49 (account made 2026-09-04, 1 repo) |
| Installs | 13 | 1.8M |

So 9 percent of that chart's "20M" came from a renamed copy. The digest line is: not malware, but
the number is not adoption, and the trust surface is a 3-month-old account that can rewrite the
files at will.

## 5. How a screenshot dates itself

- Cards often print GitHub stars. Compare them to `api.github.com/repos/<owner>/<repo>`; a gap of a
  few hundred to a few thousand stars is one or two days on a fast-moving repo.
- Install counts only go up, so "card lower than live" is the normal direction. A card higher than
  live means a different registry snapshot or an edited image.
- If the card shows "first seen" or a sequence number (01/10...10/10), check the ranking order
  against the live chart as well.
- Record the comparison time in the digest. `N million` without a timestamp is not reproducible.

## 6. Report shape

One table row per item: rank, skill, repo, installs (card/live), stars, audit label plus risk, and a
one-word verdict. Then a separate line for the arithmetic correction and a separate line for
on-stack relevance. Never repeat the caption's total as your own.
