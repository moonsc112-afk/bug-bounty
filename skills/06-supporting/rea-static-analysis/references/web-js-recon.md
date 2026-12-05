# Web/JS recon with REA: CDP and static fallback

Use when a caller asks to check a web app with REA and a live CDP surface is unavailable, challenged, or not useful.

## Decision path

1. Prefer CDP capture when a page target is reachable: `list_browser_targets` then `inspect_web_page` / `analyze_web_bundle`. Verify `location.href` through CDP `Runtime.evaluate` before attaching; an advertised HTTP URL can still be `about:blank`, which REA rejects as `target_not_allowed`.
2. Put every origin whose scripts matter into `allowed_origins` at capture time, including third-party challenge or CDN origins, and set `include_script_sources: true`. URL-less scripts are excluded as `unattributed_origin` and cannot be recovered later without a new capture.
3. If the page is a bot challenge, report the gate as the observation and do not bypass it. Try a direct HTTP fetch with a browser User-Agent before asking for an authenticated session or a caller-supplied HAR.
4. If the direct fetch returns real HTML, do the static bundle pass below.

## Static bundle pass

- Fetch with `curl -sS -L --max-time 45 -A '<Chrome UA>' -o <scratch>/index.html <url>`; record HTTP status and byte count. Check for challenge markers such as `Just a moment` or `Performing security verification` versus app markers.
- Extract URLs from `<script src="...">` and `<link rel="modulepreload|preload" href="...">` with a regex; keep exact URLs in an inventory JSON. Download first-party `.js` assets into `<scratch>/assets/<basename>` with a browser UA and record sizes.
- Run `mcp__rea__analyze_javascript_application` with absolute `input_path`, `detail: "summary"`, and explicit `source_paths` of the small first-party chunks and workers. Do not include a multi-megabyte entry bundle in the first pass.
- Read `normalized_result.summary.statistics` (parsed files, AST nodes, findings, parse failures) and `coverage`. Export Evidence when detail is needed; parse `records[].normalized_result.graph.nodes` locally and count `kind` values such as `javascript-module`, `javascript-asset`, `endpoint`, `storage`, `unknown`. Each fact sits in `observations[].properties` with `evidence.location.value.source/line/column`.
- Cross-check every route string against the raw JS with `search_files` before reporting it. `property:path` route nodes are candidates only, and minified aliases such as a lone `e` in a WebSocket node are unresolved values, not URLs.
- A server-rendered Next.js app-router page can ship a client bundle whose only endpoint is `/api/auth/session`; that is not proof the app has no API. Read the RSC payload in the inline script for the rendered data, then fingerprint the backend's public metadata before deeper bundle work. A LiteLLM gateway, for example, exposes `/public/model_hub/info`, `/openapi.json`, and `/public/litellm_model_cost_map` without a key. The client bundle often carries the UI, not the business payload.
- Page retained facts with `inspect_analysis_view` using `source: {kind: "retained-evidence", evidence_id: <parent_evidence_id>}` and views `{kind: "web-page", collection: "accessibility"}`, `{kind: "web-bundle", collection: "endpoints"}` or `"inferences"`.

## Sizing and offload

- A complete semantic pass over several small JS files can export over 100 MB of Evidence; parse it once with `json.load` and print only counts and named facts. Never paste graph nodes into chat.
- A single minified bundle of several MB can exhaust the analyzer's 1024 MiB V8 heap and its member-mutation alias-state budget even with `semantic_analysis: "structure-only"`. Do not repeat an unchanged call. The refusal text names the binding limit: heap exhaustion needs a larger `--max-heap-mb`; `scheduled more than N alias states` needs `REA_JAVASCRIPT_MEMBER_MUTATION_ALIAS_STATES` raised in the same process. Each scheduled state keeps roughly 1-2 KiB of worker heap, so raise both together and recommend offload before another local retry.
- Working offload recipe for a large first-party bundle: start a fresh 8 GB sandbox (`sbx --cloud run -d --name <label> --cpus 4 --memory 8g shell`), extend its TTL, install Node from the official `.tar.gz` release (the shell kit has no `xz`), install REA with `npm install -g --prefix <dir> rea-agents@<pinned> --ignore-scripts`, and export the Node `bin` plus npm prefix `bin` in the SAME detached script that runs `rea.mjs`. `sbx --cloud cp` the JS file in and compare `sha256sum` on both sides before trusting a result. For a roughly 7 MB minified bundle, `REA_JAVASCRIPT_MEMBER_MUTATION_ALIAS_STATES=4194304` with `--max-heap-mb 6144` completed where 524288 and 1048576 were refused. Launch detached with `setsid nohup ... &` and a marker writing `RC=$?`; a dropped `sbx --cloud exec` stream is not a failed launch when `pgrep -af rea` and the marker show the job alive.
- Do not copy a 70-100 MB Evidence bundle back over `sbx --cloud cp` just to read it; that transfer can outlast the command timeout. Run a small Python extractor inside the sandbox that filters `records[].normalized_result.graph.nodes` to endpoint/storage facts with their `observations[].properties` and `evidence.location.value`, write a compact JSON, and copy that. Keep the full Evidence path as the verifiable handle and merge compact facts with the earlier small-chunk pass by value.
- `attach_limited` with zero network or console events means the capture began after navigation; it is not proof that the page made no calls. Arm REA before navigation or use a caller-supplied capture for live flow questions.

## Reporting

Use the class skill's standard shape: compact table, 3 to 5 findings with `source:line` or `script_key` plus `evidence_id`, explicit limits (unselected files, unknown aliases, static-not-runtime), evidence path, and 3 to 4 numbered options. Indonesian, casual register, no em-dash.
