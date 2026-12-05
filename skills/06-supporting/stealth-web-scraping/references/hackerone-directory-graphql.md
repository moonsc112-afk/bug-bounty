# HackerOne directory GraphQL and scope CSV

Recipe for the site whose `opportunities/all` page is a JS shell that returns the site's own error screen to a rendered fetch and 403s a browser POST. All the directory data comes from one GraphQL POST.

## Working request

```
POST https://hackerone.com/graphql
Content-Type: application/json
Origin: https://hackerone.com
Referer: https://hackerone.com/opportunities/all
```

Body shape: `{"operationName":"DirectoryQuery","variables":{"limit":100,"where":{...},"order":{...}},"query":"query DirectoryQuery(...) {...}"}`. Use `curl_cffi` with Chrome impersonation; a plain requests client gets challenged.

## Fields that matter

On `Team`: `handle`, `name`, `state`, `launched_at`, `resolved_report_count`, `structured_scopes` (with `eligible_for_submission`, `asset_type`, `created_at`), and the min/avg bounty fields. Order by `launched_at` descending to surface newest programs; `resolved_report_count` is the duplicate-pressure proxy.

`FiltersTeamFilterInput` includes `offers_bounties`, `state`, `submission_state`, `structured_scopes`, `launched_at`, plus `_or` / `_and` / `_not`. The order input takes only `{"_direction": "DESC"}` per predicate.

## Introspection

`__schema` is blocked (`Field '__schema' doesn't exist on type 'Query'`). `__type(name:"FiltersTeamFilterInput")` and `__type(name:"Team")` still answer and give exact field names, which beats guessing variable shapes from error strings.

## Scope CSV

`https://hackerone.com/teams/<handle>/assets/download_csv.csv`, columns `eligible_for_submission`, `created_at`, `asset_type`. Use it to tell a genuinely new program from a relaunched private one: a program whose oldest asset is years old is a private-to-public move, not fresh surface, so it carries normal duplicate risk regardless of its `launched_at`.

## Monitor shape

Keep a baseline JSON of per-team `{launched_at, resolved_report_count, scopes}` and print only diffs; empty output means nothing changed, which is what a silent cron wants. Pin the absolute interpreter path in the cron wrapper: the script runner's PATH can resolve to a different python that lacks `curl_cffi`.
