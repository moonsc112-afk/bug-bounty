# Mantis submission via MCP

Mantis exposes each program as MCP tools. The platform rules (one vulnerability per report, duplicates judged by root cause, coded PoC required for every severity) come from the program description, not from the tool schema.

## Before the draft

- `get_bounty(bountyIdOrSlug, org_slug)`: read `status`, `assets[]`, `rewards[]`, `knownIssues[]`, `inScopeRules`, `outOfScopeRules`, and the description. The `assets[]` array is the only source of `assetId` values. `identifier` is the address or, for `type: other`, a prose exclusion. A listed asset can still have `inScope: false`.
- Map the finding to the one asset the PoC exercises, and name the family in the asset description when the same code is deployed across siblings.
- Severity comes from the program's own table. Quote its criteria and pick honestly; Mantis rewards are fixed per tier, not CVSS-derived.
- Check the known-issues list and the prior-audit list before drafting. A listed root cause is terminal.
- Write a "Why this is not out of scope" section that quotes the two exclusions most likely to be used against the finding and answers them. Programs publish an invalid-issue list (user input validation, design decisions, view functions, oracle stale-check recommendations, and similar), and a triager reaches for it first.

## Fields

| field | limit / shape |
|---|---|
| `title` | 200 chars |
| `description` | 20,000 chars, GitHub markdown; raw HTML renders as text |
| `severity` | critical, high, medium, low, informational |
| `assets` | 1 to 30 of `{assetId, description <= 4,000}` |
| `pocText` | 16,000 chars, markdown |
| `pocLinks`, `attachmentLinks` | HTTP(S) URLs only, max 20 each |
| `bountyId` | from `get_bounty` |

Keep the runnable PoC source in `pocText`, not only the log block. Generate one payload file that concatenates the description and the PoC so the operator reviews a single artifact.

## Approval boundary

- Show the exact title, severity, asset, description and PoC before submitting. The default is that the operator submits from their account.
- Submit through MCP only when the operator explicitly says so. `submit_report` is the call.
- After submission, verify with `get_submission`: status, severity, asset snapshot with `inScope: true`, and non-empty description and pocText that match what was sent. Record the submission id.

## Follow-ups versus notes

- `add_submission_note` is a PRIVATE TEAM note. The hunter never sees it, and the report's `updatedAt` does not change. Never use it to send evidence or a correction.
- `add_submission_followup` is hunter-visible and appends to the thread. Use it for new evidence on the same root cause (a second scenario, stronger numbers), never for a second vulnerability. Set `acting_as: "hunter"`.
- Keep follow-ups factual: quote exact logs, state that the root cause is unchanged, and make no demands or threats.

## Monitoring

A continuity cron job that calls `get_submission` and `list_messages` daily and reports only status or message changes keeps the operator informed without daily noise. The job must only read.
