# Open-Kritt Workflow Format

## Envelope

Portable import file:

```json
{
  "kind": "open-kritt-workflow",
  "version": 2,
  "workflow": {
    "name": "evm-solana-entrypoint-flow-analysis",
    "description": "One sentence.",
    "extra": [],
    "levels": []
  }
}
```

The importer also accepts a bare workflow object with `name`, `description`, `levels`.

## Level shape

```json
{
  "depth": 0,
  "multiOutput": true,
  "consumesAll": false,
  "bindPrevious": false,
  "outputFormat": { "ep_label": "string" },
  "steps": [
    { "clientId": "step-1", "name": "Map entrypoints", "content": "Prompt with {{repo_full}}." }
  ]
}
```

Rules enforced by `backend/src/lib/validation.js`:

- Root depth is 0. Depths are contiguous integers.
- Root depth has exactly one step.
- The deepest depth is terminal. It may have siblings.
- No siblings before the terminal depth.
- `multiOutput` is required on the root and on every terminal depth.
- Output format keys are globally unique across depths.
- Built-in keys are reserved and cannot be reused.
- `consumesAll` is the portable spelling. The backend normalizes it.

## Key naming

| Depth | Prefix | Example |
|---|---|---|
| 0 | `ep_` | `ep_label`, `ep_handler`, `ep_file_path`, `ep_line`, `ep_actor`, `ep_input` |
| 1 | `fl_` | `fl_summary`, `fl_trace`, `fl_terminal_action`, `fl_file_path`, `fl_line` |
| 2 | none | terminal finding schema |

Terminal schema required by Open-Kritt:

```json
{
  "explanation": "string",
  "file_path": "string",
  "line": "number",
  "malicious_input_example": "string",
  "summary": "string",
  "trigger_flow": "array",
  "vulnerability_type": "string",
  "malicious_actor": "string",
  "exploitable": "boolean"
}
```

## Built-in variables

`repo_full`, `commit_sha`, `repo_scope`, `dependencies`, `configuration`, `workspace_root`, `workspace_layout`, `workspace_manifest_json`.

Downstream depths see every key emitted by earlier depths.

## Validate

Use the project's own validator:

```bash
node scripts/validate-workflow.mjs path/to/workflow.json
```

The script imports `repo/backend/src/lib/validation.js` and calls `validateWorkflow(body)`. It prints `{ok, name, maxDepth, levels}` or `{ok:false, errors}`.

If the repo is elsewhere, edit the `validationPath` constant in the script.

## Import

```bash
./kritt-headless import workflow ./workflows/name.workflow.json
```

Or use Import JSON on the Workflows page.

## No-finding behavior

Every terminal prompt must return an empty array when no supported finding exists. Do not return a prose stub. The engine stores findings; an empty array is the supported no-finding result.

## Sibling pattern

Copy the built-in Cosmos workflow pattern: four terminal siblings, same terminal schema, one prompt per bug class. The engine runs each sibling against each upstream flow.

## Prompt rules that matter

- Depth 0: production reachability only. Exclude tests, mocks, scripts, dead code.
- Depth 1: include every authorization check, or the visible absence, in the trace.
- Depth 2: name the exact guard that would stop the attack. If a guard exists, do not report.
- Depth 2: stay inside the assigned class. If the issue belongs to another sibling, return empty.
- `exploitable` is true only with a concrete attacker and call sequence.
