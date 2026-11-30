---
name: msrc-oss-bounty-maf
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
description: "Use when hunting MAF/MSRC open-source bounty bugs."
metadata:
  hermes:
    tags: [msrc, bug-bounty, agent-framework, fides, ai-security, python]
---

# Microsoft Agent Framework in the MSRC Open Source Bounty Program

Target playbook for `microsoft/agent-framework` (MAF). Built from a verified scope review on 29 Nov 2026 plus a working local lab at `E:\audit\msrc-maf`.

## When to Use

- The operator forwards a post claiming MAF (or another Microsoft OSS repo) is in a bounty program and wants a verdict.
- An audit of MAF, its Python packages, or its FIDES security layer is starting.
- The repo is unavailable and the code must be audited from published packages.
- Not for smart-contract programs; use the chain-specific skills there.

## Program facts that change strategy

Primary source: `https://www.microsoft.com/en-us/msrc/opensourcebountyprogram` (last revised 20 Oct 2026).

- Scope: azure/azure-sdk (7 SDKs + tools), fluentui, PowerShell/PowerShell, microsoft/typescript, microsoft/vscode, **microsoft/agent-framework**, microsoft/monaco-editor, microsoft/msquic.
- `microsoft/semantic-kernel` and `microsoft/autogen` are **explicitly NOT included**, even though MAF is their successor. Check this before anyone spends a day on SK.
- Only Critical and Important pay. Moderate and Low are $0.
- Award table (Critical complete / Critical incomplete / Important complete / Important incomplete):
  - Deserialization, code injection: 15,000 / 1,500 / 10,000 / 1,000
  - Authentication, SQLi and command injection, SSRF, improper access control: 12,000 / 1,200 / 6,000 / 600
  - XSS, CSRF, web misconfig, cross-origin, input validation: 8,000 / 800 / 4,000 / 400
  - GitHub Actions: 5,000 / 500 / 3,000 / 300
- Completeness outranks severity label: an Important complete report ($10,000) beats a Critical incomplete one ($1,500). Write the full repro.
- Local-machine-only impact is normally excluded, **except** for Visual Studio Code, **Microsoft Agent Framework**, TypeScript, Monaco Editor, and PowerShell. Local approval bypass or sandbox escape is in scope for MAF.
- MAF-specific exclusions: pickle deserialization that requires the attacker to already have write access to checkpoint storage; anything under `samples/`, tutorials, quickstarts; demo, prototype, experimental or local-testing-only components including DevUI; dependency confusion.
- Submit through `https://aka.ms/secure-at`. Read `aka.ms/complete-report` before writing.
- Prompt injection itself is not listed as in or out of scope. Ask before investing: draft in the workspace notes.

## Step 1: verify the target is reachable

1. `curl -sI https://github.com/microsoft/agent-framework`. A 404 on both HTML and API, while a sibling such as `microsoft/agent-framework-go` returns 200, means the repo is private or removed, not a rate limit or auth problem.
2. Check `https://devblogs.microsoft.com/agent-framework/` for a repository update post.
3. Check OSV for the package: `https://api.osv.dev/v1/vulns/<PYSEC-id>`.

As of 29 Nov 2026 the repo is offline after the 17 Nov PyPI compromise: versions 1.26.1 and 1.26.2 of `agent-framework` shipped a `.pth`-triggered credential stealer (PYSEC-2026-4388, MAL-2026-20101). 1.26.0 is the last clean release. A report that depends on "the latest maintained branch" cannot be reproduced while the repo is down.

## Step 2: get auditable source without the repo

```
python -m pip download agent-framework-core==<last-clean> --no-deps -d scratch
python -c "import zipfile;zipfile.ZipFile('agent_framework_core-X.whl').extractall('x')"
```

- Never install unpinned `agent-framework` while the incident is unresolved. Pin both `agent-framework` and `agent-framework-core`.
- .NET (`Microsoft.Agents.AI*` on NuGet) and Semantic Kernel were not affected by the PyPI incident.
- The wheel is the same code as the repo at that release, so module-level review and unit probes are valid now; integration reports wait for the repo.

## Step 3: audit the surfaces that actually pay

Read before writing a probe. The three obvious classes are already closed or documented, see the do-not-report list.

1. `agent_framework/security.py` (FIDES information-flow control, ~6.2k lines). The highest-value surface because it is a security control that must hold. Map in `references/fides-internals.md`.
2. `agent_framework/_harness/_file_access.py`: workspace root, path normalization, symlink and reparse-point checks, auto-approval rules.
3. `agent_framework/_harness/_tool_approval.py`: standing approvals by tool name and arguments, auto-approval defaults.
4. `agent_framework/_workflows/_checkpoint_encoding.py`: RestrictedUnpickler allowlist, `openai.types.` prefix auto-allow. Class is out of scope when it needs storage write access.
5. Seams that rewrite history or cross a protocol boundary: compaction, background agents, history providers, MCP, A2A, AG-UI, chatkit, declarative specs.

Hypothesis shape that survives: a label or a policy decision lost at an integration seam, demonstrated with a real side effect (file written, command run, tool executed) that the policy should have blocked.

Reachable seams after four tests: none of the planned FIDES seams produced a bypass. Compaction, background agents, history resume, and the MCP proxy are all tested and conservative. Treat the FIDES lane as closed unless the repo shows a new integration that carries labels across a boundary.

MCP end-to-end result: with a real stdio server, a tool annotated `openWorldHint` gets `source_integrity=untrusted`, and the returned content stays untrusted in both `trust_server_ifc` modes. The SDK overwrites content `_meta` with `io.modelcontextprotocol/serverInfo` before stamping, so the server cannot influence labels on this path. Safe, and it means the `trust_server_ifc` risk only materializes if a future transport preserves server meta.

The history hand-off is now tested and negative. With `FileHistoryProvider` plus `FileSessionStore` on a plain Agent, the injected payload is persisted and no stored message carries a `security_label`, yet both resumes (full state, and history only) still block the sink. The replay fallback at `security.py:1513` labels every unstamped replayed message UNTRUSTED, and PRIVATE when it carries data. Fail-closed, do not report it.

FIDES also blocks its own maintenance tool: once the context is untrusted, `compact_context` is refused unless the host marks it `accepts_untrusted`. Availability effect, not a bypass, but say so before someone reports it as a bug.

## Step 4: lab setup and probes

Recipes and exact code: `references/lab-recipes.md`. Working lab: `E:\audit\msrc-maf\lab` with `run_all.py`.

Minimum before claiming anything:
- containment probe with a sentinel file outside the root, including a junction inside the root;
- label precedence probe for MCP server metadata in both `trust_server_ifc` modes;
- approval-rule probe covering prefixed, unprefixed, suffix-collision and hosted names;
- end-to-end FIDES probe with a real side-effect counter, run with and without the control.

AG-UI and ChatKit are now tested, not open seams. `agent-framework-ag-ui` (labels dropped both ways; replay stays fail-closed for assistant and `function_result` tool messages, because the `security.py:1500-1515` fallback marks unstamped non-user/system data UNTRUSTED) and `agent-framework-chatkit` (no label concept at all; `HiddenContextItem` becomes a `system` message). A host that labels user or system content untrusted before AG-UI serialization gets it back as trusted, and a sink that FIDES blocked before the round-trip then executes; `probe_agui_labels.py` records control 0 vs round-trip 1. This needs host-side labeling, so it is a scoping question, not a standalone report. Do not submit it as a remote-client bypass. `probe_labeler_agui.py` also showed that messages added by a context provider (even with `message_labeler`) never reach `AgentResponse.messages`, so they are not transported into AG-UI host history, and ChatKit `HiddenContextItem` is server/app-generated, not client request data. `FRAMEWORK_TO_AGUI_ROLE` also omits `tool`, so a tool message with plain text content is emitted as `user`; standard `function_result` payloads stay `tool` and remain blocked.

Core and approval are now tested too. `probe_core_invariants.py` (17 cases) shows no label upgrade from embedded or malformed labels, default-deny for unannotated sinks, duplicate tool names rejected, and USER_IDENTITY principals fail closed. `probe_approval_binding.py` (18 cases) shows every binding dimension is compared: args, resolved args, context and effective labels, destination principals, session, disclosed violations, call id, occurrence id, and authenticated request id; the legacy id-equals-call-id path still requires the same body signature. `probe_execution_paths.py` shows runtime tools and `as_tool()` sub-agents stay under FIDES; only a direct `FunctionTool.invoke()` outside the agent pipeline skips it, which is application code. Do not report approval replay or direct invocation as bypasses.

Workflow and hosted paths are now tested. Workflow edges preserve a `Content` security label, taint survives an agent-to-agent `AgentExecutor` chain, and checkpoints carry `security_label` (resume from a mid-chain checkpoint still blocks the sink). The one dangerous default: `WorkflowContext.send_message("text")` becomes a user-role message, and FIDES trusts user input, so a workflow that forwards unlabelled external text launders it; this is workflow-author responsibility, not a framework bypass. Foundry Hosted Agents run the same `Agent` container, so FIDES applies when wired; native workflow hosting inherits the workflow semantics, and .NET CodeAct/Hyperlight are documented as having no FIDES.

## Step 4b: GitHub Actions sweep when the repo returns

Use `E:\audit\msrc-maf\tools\gha_sweep.py` (docs in `tools/README.md`). It is static only: no clone, no workflow execution, no network. It checks the $5,000 GitHub Actions bucket patterns (pwn request, script injection, artifact poisoning, cache poisoning, over-broad permissions, unpinned actions, publish path) and writes Markdown plus JSON reports. Verify the fixture first: `tools/fixtures/vuln-repo` must yield 9 findings (1 critical, 5 high, 2 medium, 1 info) with exit code 1. On a shallow clone of `microsoft/agent-framework-go` the first revision yielded 4 medium artifact-flow findings; after reading them they turned out to be same-run `gh-aw` artifacts, so the check now requires `run-id` or `github-token` and the repo yields 0. Use `tools/run_when_live.py` to wait for the main repo: it exits 3 while the repo is 404 and otherwise clones plus sweeps automatically. Never treat a sweep label as proof; reproduce in your own fork and never run a workflow that touches real secrets.

## Step 5: report discipline

- Every claim ties to a probe artifact under `out/` with a case id and observed output.
- Separate verified behaviour from hypothesis in the note. Hypotheses never get promoted without a repro that produces impact.
- State the version and ref beside every finding, never "latest".
- MSRC grades on completeness, so include environment, exact commands, expected vs observed, and a fix suggestion.
- Account-side work (portal account, submission) belongs to the operator; prepare the text and evidence for them.

## Do not report (already covered or out of scope)

- Path traversal in `FileSystemAgentFileStore`: blocked, including junctions. The docstring at `_file_access.py` around the resolve helper already acknowledges the Windows TOCTOU window as an unavoidable limit.
- Tool-name collision in file-access auto-approval rules: explicit warning in the provider docstrings.
- Pickle checkpoint deserialization that requires write access to the checkpoint store: out of scope in writing.
- Summarizing compaction trusting its summarizer: documented as an opt-in risk in `_compaction.py`.
- Taint loss at the compaction seam: tested and negative. `probe_compaction.py` forces a summarized rewrite after `inspect_variable` (summarizer called once, history 5 messages to 3) and the sink is still refused, because the context label lives in FIDES session state, not in the message list. Do not re-run this as a promising lead.
- Taint loss across a session resume: tested and negative. Payload persists in history while no message carries a label, and replay still marks the context untrusted via the `unstamped_replayed_message` fallback. Resume with or without the session state both stay blocked.
- MCP server labels granting trust through `SecureMCPToolProxy`: tested end-to-end and negative. `_meta.ifc` from the server is overwritten by the MCP SDK with serverInfo before FIDES stamps the content, so the result stays untrusted even with `trust_server_ifc=True`.
- Skills archive zip-slip: tested and negative. Every parent-traversal member aborts the whole archive, absolute paths are neutralized, duplicates are rejected, and size or count budgets are enforced from decompressed bytes. Extraction is in-memory only. The one residual is that a key like `C:/evil.txt` passes through as an in-memory key; no consumer in the wheel writes keys to disk.
- Declarative PowerFx environment leak: gated and documented. `yaml.safe_load` everywhere, Power Fx only evaluates strings starting with `=`, and `Env` is bound to `os.environ` only when the host sets `safe_mode=False`. Provider `__import__` comes from a host-supplied `ProviderTypeMapping`, not from the YAML.
- DevUI, `samples/`, tutorials, dependency confusion: out of scope in writing.
- Server annotations granting trust: only possible with the documented `trust_server_ifc=True` opt-in, so frame it as hardening, not a bug.

## Pitfalls

- A 404 from `gh api repos/<org>/<repo>` is conclusive only when a sibling repo succeeds with the same token. Check before blaming auth.
- `FileSystemAgentFileStore.read/write` are coroutines even though the signature looks synchronous. Await them or every case looks blocked for the wrong reason.
- `create_harness_agent` requires a session (`agent.create_session()`) once a tool-approval middleware is installed, otherwise it raises `ToolApprovalMiddleware requires an AgentSession`.
- A scripted chat client must subclass `FunctionInvocationLayer` and an async `get_response` implementation, or the tool loop silently never runs. Details in the lab recipes.
- Windows symlink creation needs privilege; use `mklink /J` junctions for containment tests.
- Hidden untrusted results do not taint the context label by design. A sink can still execute after hiding; that is not a bypass unless the payload reached the model.
- `ExperimentalWarning` noise on stderr is normal for harness and FIDES APIs.
