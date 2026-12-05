# JavaScript application evidence graph

Use when `analyze_javascript_application` returns a summary you need to expand, or when the inline result spills and you must parse the exported bundle.

## Export and parse

- `mcp__rea__export_evidence_bundle` with an absolute scratch path when `detail: "complete"` exceeds the stdio budget. `get_evidence_bundle` with filters requires `detail: "summary"`; a filtered complete request is rejected.
- The saved file can carry a trailing `<mcp-result-metadata>` block. Parse the first JSON value with `json.JSONDecoder().raw_decode(text)` instead of `json.loads(text)`.
- The bundle has `records[]`. Each record's `normalized_result` is the analysis payload.

## What to read

- `normalized_result.graph.nodes`: high-level facts. Node kinds include `ipc-channel`, `ipc-handler`, `context-bridge-api`; `observations[].properties` carries channel names and exposed members.
- `normalized_result.semantic_graph.nodes`: file, line and column in `evidence.location.value`.
- `relations`: edges between node ids. Build a node-id map before walking them; do not assume relation order.
- `coverage` and `limitations`: what REA could not resolve. Record those limits in the report instead of treating a missing node as absence.

## Electron surface checklist

- `contextBridge.exposeInMainWorld`: exposed member names and the functions behind them.
- `ipcRenderer.invoke/send/on`: literal channel names.
- `ipcMain.handle/on`: handlers, sender validation and URL predicates.
- `webPreferences`: `nodeIntegration`, `contextIsolation`, `sandbox`, `webSecurity`, preload path.
- Custom protocol handlers and their CSP/sandbox parameters.

## Obfuscation notes

- Decode simple boolean tricks by hand: `!![]` is true, `![]` is false.
- Vendor or minified chunks can emit `ipc-channel` or `context-bridge-api` reconstruction artifacts. Grep the literal name in the raw source before trusting it.
- Static absence is not runtime absence: dynamic channel registration and conditional loaders are not evaluated. Phrase the result as what REA observed.
