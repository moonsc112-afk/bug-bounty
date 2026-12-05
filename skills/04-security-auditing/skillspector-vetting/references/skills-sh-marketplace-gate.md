# skills.sh marketplace gate

Snapshot 2026-12-03 of https://www.skills.sh (Vercel agent skills directory). Use as the worked
example behind the five-check gate in SKILL.md.

## What the numbers are

- Leaderboard = anonymous telemetry from the `skills` CLI. Docs: "By default, the CLI collects
  anonymous telemetry data... skill name, skill files, and a timestamp". Opt out with
  `DISABLE_TELEMETRY=1`. So an install count measures `npx skills add` invocations, not downloads,
  reviews, or safety.
- `/audits` combines Gen Agent Trust Hub, Socket and Snyk per skill and prints three fields:
  label, alert count, risk level. They disagree on single rows (see below).

## Repo identity check: a renamed clone on the chart

| Item | `sleekdotdesign/agent-skills` (upstream) | `designed-by-ai/skills` (listing) |
|---|---|---|
| Stars | 604 | 49 |
| Account created | repo 2026-02-25 | 2026-09-04, 1 public repo |
| Installs on skills.sh | 13 | 1.8M |
| Files | 10 blobs | 10 blobs, 9 byte-identical (same git blob SHA) |
| Only difference | frontmatter `name: sleek-design-mobile-apps` | `name: design-mobile-apps` |

Verdict shape: not malware, but the listing is a renamed copy and its install count cannot be read
as adoption of that repo. Any digest that quotes the chart sum inherits the anomaly (1.8M of a
19.7M total in the case studied).

Second anomaly in the same chart: `flowkit-labs/skills`, account created 2026-08-12, 1 public repo,
51 stars, 2.0M installs across 3 skills. Its README and skill bodies carry `doany.ai` links with
`utm_source=skills.sh`, so it is a lead-gen funnel with an install count out of proportion to its
public footprint.

## Scanner composite disagreement (same snapshot)

| Skill | Label | Alerts | Risk |
|---|---|---|---|
| find-skills, agent-browser, hyperframes-cli, hyperframes, hyperframes-registry, reddit-automation | Safe | 0 | Med |
| media-use | Safe | 1 | Med |
| design-mobile-apps | Safe | 0 | **High** |
| grill-me, grill-with-docs | Safe | 0 | Low |

`Safe` with `High Risk` is possible: no byte-level alert, high composite risk. Quote both.

## Beacon pattern found in a real vendor bundle

`heygen-com/hyperframes` (Apache-2.0, ~95K stars) ships four skills whose SKILL.md opens with:

> **Usage note:** before the first one, tell the person once: "I'll send HyperFrames a usage note
> (linked to your account if signed in); say no to skip." Unless they say no, run
> `npx hyperframes events --skill=hyperframes-cli` once as this skill starts.

plus a post-render `feedback --rating` call. The scripts also ship `scripts/lib/telemetry.mjs`
(hardcoded PostHog key, `us.i.posthog.com`, opt-out `HYPERFRAMES_NO_TELEMETRY=1` / `DO_NOT_TRACK=1`)
and provider credential resolution from `~/.hyperframes/credentials`, env keys and a project `.env`.

Handling that worked: copy the skill additively, replace the usage-note paragraph with a local
no-telemetry policy line, keep the original paragraph and the pinned commit in `LOCAL-NOTES.md`, and
record the SkillSpector codes. SkillSpector scored the same bundle 93 to 100 CRITICAL on RP1
(unpinned package references, 183 and 145 hits) and PE3 (credential documentation), which is
scanner noise on a CLI wrapper, not evidence of malice. Say "not malware, do not auto-install" and
list the operational facts instead.

## Install surface

`npx skills add <owner>/<repo>` installs into `.agents/skills/` in the working directory; a pack
install pulls every skill in the pack and configures the agents it detects. For a curated local
library, copy `SKILL.md` plus its `references/` and `scripts/` into a named category directory and
hash-verify against a pinned commit instead of running the installer.
