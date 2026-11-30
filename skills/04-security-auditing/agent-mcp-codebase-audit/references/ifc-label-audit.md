# Auditing an information-flow-control or security-label layer

Use when the agent or framework ships a taint/label layer: content labelled
trusted or untrusted, confidentiality levels, a policy that blocks tool calls,
or a prompt-injection defence middleware. The question is never "does the label
exist" but "where does the label stop travelling".

## Read order

1. **Label type and defaults.** The constructor default decides how every
   unlabelled item is treated. A default of `trusted` means the layer is
   declaration-based: the guarantee holds only where code explicitly marks a
   source untrusted. Find every place that assumes the default.
2. **Join function.** Read the combine/join implementation and check it is a true
   join: untrusted if any input is untrusted, and the most restrictive
   confidentiality wins. A join that takes the last value, only checks the first
   label, or drops metadata is the whole bypass.
3. **Lenient parsers next to strict ones.** A strict parse path that raises on a
   malformed label is safe. A sibling `from_dict` that defaults a missing
   `integrity` to `trusted` is a footgun: grep its callers and check whether any
   host-facing deserialization routes through it. Inside the package it is often
   dead code; exposed as API it is a downgrade primitive.
4. **Result labeling tiers.** Typical order is: per-item embedded label, then a
   tool's declared source integrity, then the argument-label join, then the global
   default. A tool that fetches external data but declares nothing inherits the
   global default. Inventory every wrapper that sets the declaration (MCP, HTTP,
   file, shell) and every tool that does not.
5. **Visible versus hidden content.** Only model-visible content may taint the
   conversation, while hidden content still contributes confidentiality. Check
   the hide path for an exception granted to inspection or search tools: if the
   model can read the same bytes through another tool, the exception is a bypass.
6. **Trust sources from untrusted metadata.** Server-provided annotations,
   `_meta` labels, tool descriptions and skill manifests are attacker data. They
   may be allowed to restrict a local label, never to grant trust, unless a local
   opt-in flag promotes them. Read that flag, its default and its documentation.
7. **Seams where labels die.** Compaction or summarization, background and child
   agents, history providers, session save and restore, wire formats such as
   AG-UI or chat kit, workflow checkpoints. For each, ask whether the label is
   re-derived or replayed. A summary message written by an LLM is a new trusted
   message unless the code says otherwise, so a summarizer that ingests untrusted
   text launders it by design; check whether the docs already say so.

## Failure modes to test, in priority order

| Failure | Test |
|---|---|
| Taint lost across a seam | Inject untrusted text, force the seam (compact, delegate, save/restore, convert), then call a sink tool that must refuse untrusted context. |
| Default becomes trust | Register a tool with no security declaration and check the label its output receives. |
| Restriction-only violated | Present metadata claiming `trusted` from a remote server and confirm the result stays untrusted in default mode. |
| Container versus per-item | Return a plain string from a wrapper that only stamps lists, then check the fallback label downstream. |
| Hide path leaks | Read hidden content through a second tool (inspect, grep, variable reference) and check whether the context taints. |
| Lenient deserialization | Round-trip a label dict with missing or unknown fields through every public parser. |

## Probe-lab shape

- One venv, `pip install <pkg>==<version>` pinned, no network at run time.
- One file per claim, each printing `blocked` or `escaped` per case and writing
  JSON to `out/`; a `run_all.py` that shells out to each and writes a summary.
- Include a control case that must succeed, so a probe suite that blocks
everything is visibly broken rather than reassuring.
- Containment probes need a real sentinel file outside the root and a real
  attempt to write one outside, then an `os.path.exists` check on the outside
  path. Record the exception text; a `ValueError` naming the check is evidence
  the defence exists.
- For pure label logic, import the private helpers directly rather than standing
  up a transport. A live MCP server is only needed once the pure function
  behaves correctly.

## Framework API traps (Microsoft Agent Framework Python line)

Re-verify against the installed version; these cost real time when missed.

- Label types and helpers live in `agent_framework.security`, not at the package
  top level.
- `FileSystemAgentFileStore.read` and `.write` are coroutines even though the
  signatures look synchronous. Await them or every probe silently records a
  coroutine object.
- `FileAccessProvider` builds its tools inside `before_run`; there is no
  `get_tools()`. To exercise a tool, capture the `SessionContext` tools or use
  the store directly.
- Tool names are `file_access_read`, `file_access_read_lines`, `file_access_ls`,
  `file_access_grep`, plus the write, delete, replace and replace-lines tools.
  A configured prefix joins as `{prefix}_{name}`, so `ws_read` matches nothing.
- `create_harness_agent` requires a session: `agent.create_session()`, then
  `agent.run(prompt, session=session)`. Without it, `ToolApprovalMiddleware`
  raises.
- A scripted chat client needs the function-invocation streaming layer to drive
  tool calls. A plain `get_response` returning one `ChatResponse` yields exactly
  one model turn and no tool execution; use it as an assembly check (the tools
  offered in `options`), not as an end-to-end test.
- Docstrings in this package state designed-in limits (TOCTOU on Windows, tool
  name collisions in auto-approval rules, a trusted summarizer). Read them
  before writing anything up: they are known issues, not findings.

## Reporting stance

Separate three buckets in the deliverable: verified defences (with the probe
count), refuted leads (with the check that killed them), and untested
hypotheses (with the falsification test). Never promote a hypothesis into a
finding without a run that shows the impact, and never report a limitation the
package documents as a vulnerability. When the repo is unavailable, state the
version and artifact used as the evidence base.
