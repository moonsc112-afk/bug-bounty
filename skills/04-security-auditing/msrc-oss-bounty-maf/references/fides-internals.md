# FIDES internals map (MAF 1.26.0)

Source: `agent_framework/security.py`, 6,244 lines, from `agent_framework_core==1.26.0`.

## Model

- Two dimensions per content item: integrity (`trusted` / `untrusted`) and confidentiality (`public` / `private` / `user_identity`).
- Labels live in `Content.additional_properties["security_label"]`, plus a per-session `_SecurityScope.context_label` that accumulates the conversation's effective label.
- Join rule: integrity is untrusted if any input is untrusted; confidentiality takes the most restrictive. Server-supplied and argument-supplied labels may only restrict, never grant.

## Key symbols

| Symbol | Line | Behaviour |
|---|---|---|
| `ContentLabel.from_dict` | 443 | Defaults missing keys to `trusted` / `public`. Footgun if a host deserializes untrusted data through it. |
| `combine_labels` | 459 | Restrictive join, principal sets unioned for `user_identity`. |
| `_infer_label_from_role` | 963 | user and system trusted, tool untrusted, assistant trusted when it has no recorded sources. |
| `LabelTrackingFunctionMiddleware` | ~2100 | Labels tool results; `default_integrity` defaults to UNTRUSTED. |
| tiered fallback | 2825-2875 | 1: per-item embedded label, 2: declared `source_integrity`, 3: default or input-label join. |
| `_should_hide` | 2763 | Hides untrusted results only while the context is still trusted and the tool is not `inspect_variable`. |
| `_label_result` | 2905 | Hidden results contribute confidentiality but not integrity taint. |
| `PolicyEnforcementFunctionMiddleware` | 3552 | Blocks or requests approval when the context label conflicts with the tool policy. |
| `SecureAgentConfig` | 4292 | Registers label tracking, policy enforcement, security tools, audit log. |
| `inspect_variable` parser | 5433 | Re-stamps the inspected label so reading a hidden variable taints the context. |
| `_map_mcp_annotations_to_labels` | 5676 | Server ToolAnnotations are restriction-only; `openWorldHint` forces untrusted. |
| `_stamp_mcp_content_labels` | 5882 | Per-item stamping; `trust_server_ifc=True` makes server `_meta.ifc` authoritative. |
| `SecureMCPToolProxy` | 5965 | Wraps MCP tools with the local policy and optional server-IFC trust. |

## Tool policy keys (additional_properties)

- `source_integrity`: label of the tool's output.
- `confidentiality`: output confidentiality.
- `max_allowed_confidentiality`: sink cap.
- `accepts_untrusted`: bool, default false. A sink without it is blocked once the context is untrusted.
- Related: `principal` / principal metadata for user-identity labels.

## Documented design decisions (do not report as bugs)

- Hiding does not taint; only the model reading hidden content taints.
- Compaction with an LLM summarizer produces assistant content treated as trusted; documented in `_compaction.py` class docstring.
- `trust_server_ifc=True` gives a remote MCP server label authority, documented as opt-in.
- Auto-approval rules match by tool name only; the collision warning is in the provider docstrings.

## Open seams worth testing

1. Compaction between `inspect_variable` and a sink: does the untrusted context label survive the summary rewrite.
2. Background agents: does a child agent's taint propagate back to the parent scope.
3. AG-UI and chatkit message mapping: is `security_label` preserved on the wire.
4. `ContentLabel.from_dict` reached from host or integration code.
5. Declarative specs (`agent-framework-declarative`) loading tool policy from external configuration.
