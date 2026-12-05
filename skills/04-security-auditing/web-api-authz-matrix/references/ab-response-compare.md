# Two-account response comparison

Use when the matrix needs a fast, minimum-evidence read of whether account A can reach account B's object without storing either payload.

## Shape

- Two sessions, separate cookie jars, same request shape.
- Compare status, body length, body hash, and final URL. Never write the body to the compare log.
- Write three logs: `<base>-A.jsonl`, `<base>-B.jsonl`, `<base>-compare.jsonl`.
- The compare record holds only status, length, hash, verdict, and a redacted URL.

## Session setup

1. Use two browser profiles or two cookie jars. Log in A and B separately; do not swap profiles.
2. Capture the `Cookie` request header, not `document.cookie`: HttpOnly cookies are invisible to JS. DevTools > Network > Fetch/XHR > reload > select a request to the target > Request Headers > Cookie.
3. Save each cookie without shell history:

```bash
umask 077
mkdir -p ~/.sessions && chmod 700 ~/.sessions
read -r -s -p "Cookie A: " C; printf '%s' "$C" > ~/.sessions/A.cookie; unset C
chmod 600 ~/.sessions/A.cookie
```

4. Never paste cookies into chat, issues, screenshots, or git. Read them from an env var or a file inside the runner.
5. Verify each jar in the exact runner that will replay the request. A cookie from a GUI browser profile does not authenticate a separate CDP or proxy profile.

## Health check

- Do not use an SPA page route as the health check. Routes like `/account/profile` often return the same app shell with HTTP 200 whether the session is valid or not. A 200 there proves the web server is up, not that the cookie works.
- Find a JSON XHR that contains user data (profile, address, account status), copy its URL and method from DevTools, and compare that.
- If the JSON XHR answers `params missing` or `appId invalid`, it is alive but under-specified. Calibrate the required query value or app-id header from the SPA call site first; the `hunt-spa-api` skill has the calibration sequence.
- Expected baseline for two valid accounts: `BOTH_ALLOWED_DIFFERENT`. `A_ONLY` or `B_ONLY` means one cookie is invalid or belongs to the other account. `SAME_RESPONSE` means the endpoint is public, shared, or still a shell.

## Verdicts

| Verdict | Meaning |
|---|---|
| `SAME_RESPONSE` | Both 2xx with identical body hash. Not automatically a bug; public or shared objects do this |
| `BOTH_ALLOWED_DIFFERENT` | Both 2xx, different bodies |
| `A_ONLY` | Only A gets 2xx |
| `B_ONLY` | Only B gets 2xx. This is the IDOR candidate when A should also be allowed |
| `BOTH_DENIED` | Neither gets 2xx |
| `ERROR` | One leg failed before a status was read |

## Procedure

1. Log in A and B in separate cookie jars. Verify each jar authenticates in the exact runner you will use.
2. Make A request B's object id. Make B request its own object id as the positive control. Keep the object id and the marker visible in the evidence, not the body dump.
3. Compare the marker field, not just the status. A 200 with an empty envelope or a zeroed list is not access.
4. Repeat with A's own object id as the negative control. The expected result is A-only.
5. Record the verdict and the two raw requests, with cookies and tokens redacted.

## Redaction self-test

Before pointing the runner at a live target, prove it cannot leak:

1. Start a local mock server that sets a canary cookie, returns a canary token, JWT, email, and phone, and redirects with `?token=CANARY` in `Location`.
2. Run the comparator against the mock: one public path with the same body, one A-only path, one B-only path.
3. Assert the verdicts are `SAME_RESPONSE`, `A_ONLY`, and `B_ONLY`; the compare record has no `req_body` or `resp_body`; and no canary string appears in any of the three logs.
4. A leak in `Location` or `Referer` is easy to miss: those headers need URL-query redaction, not only sensitive-header masking. Test a 302 with `?token=CANARY` explicitly.

## Tooling

A working stdlib implementation is at `E:/audit/dji-poc/dji_http_harness.py`, with `run_compare.sh` for env or file cookie loading. Run `python dji_http_harness.py --self-test` before use; it covers the allowed, denied, leak, and no-delivery cases plus the three compare verdicts. For another target, pass `--allow-host`; the default allowlist is target-specific. `run_compare.sh` also accepts `METHOD`, `JSON_BODY`, and `FORM_BODY` so a POST comparison can use the same body on both legs.

The harness exposes `stop_on_denied`; set it false for the compare legs so the expected cross-tenant 403 is recorded instead of raised.

## Pitfalls

- A 403 on the cross-tenant leg is the expected result, not a stop signal. Abort on 429, not 403. A harness that raises on 403 cannot complete the comparison.
- `SAME_RESPONSE` on a public or shared object is a false positive. Confirm the object has an owner boundary before calling it IDOR.
- Reusing one cookie jar for both accounts collapses the comparison into one principal. Keep jars separate.
- A and B created in different tenants or workspaces mask horizontal bugs. Use the same program, same tenant, distinct users.
- A 200 carrying a JSON error envelope is not access. Parse `errors` before interpreting the body hash.
- When a bash helper passes a path to native Python on Windows, convert it with `cygpath -m`. A `/c/...` path becomes `E:\c\...` and the run fails.
