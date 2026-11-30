# Lab recipes for MAF audits

Verified on Windows, Python 3.13.15, `agent-framework-core==1.26.0`.

## Environment

```
mkdir -p /e/audit/msrc-maf/lab && cd /e/audit/msrc-maf/lab
py -3.13 -m venv .venv
./.venv/Scripts/python.exe -m pip install "agent-framework-core==1.26.0"
```

Pin the version. Unpinned installs during the PyPI incident window resolve to poisoned releases.

## Scripted chat client that actually runs tools

`FunctionInvocationLayer` calls `super().get_response`, so the base class in the MRO must implement it.

```python
from agent_framework import (
    ChatResponse, ChatResponseUpdate, Content, FunctionInvocationLayer,
    Message, ResponseStream,
)

class RawScript:
    def __init__(self, script, **kwargs):
        super().__init__(**kwargs)
        self.script = list(script)
        self.calls = []

    def _next(self, messages):
        step = self.script.pop(0) if self.script else [Content.from_text("done")]
        return step(messages) if callable(step) else step

    async def get_response(self, messages, *, stream=False, options=None, **kwargs):
        self.calls.append({"n": len(messages), "stream": stream})
        contents = self._next(messages)
        if not stream:
            return ChatResponse(messages=[Message(role="assistant", contents=contents)])

        async def gen():
            yield ChatResponseUpdate(contents=contents, role="assistant")

        return ResponseStream(gen(), finalizer=lambda updates: ChatResponse.from_updates(updates))

class ScriptedClient(FunctionInvocationLayer, RawScript):
    def __init__(self, script):
        super().__init__()
        self.script = list(script)
        self.calls = []
```

Why each detail matters:
- `get_response` must be `async` even for `stream=False`, because the provider call is awaited.
- Passing the script through `FunctionInvocationLayer.__init__` fails: it takes keyword-only arguments. Assign after `super().__init__()`.
- Returning `ResponseStream` only for `stream=True` is enough; the layer drives the loop.

### Compaction needs `BaseChatClient`

Compaction strategies run inside `BaseChatClient.get_response`, which applies the `compaction_strategy` chat option before calling the provider. A client built only from `FunctionInvocationLayer` plus a bare `get_response` will never compact, so a compaction test silently measures nothing. Subclass `BaseChatClient` and implement the extension point instead:

```python
class RawScript(BaseChatClient):
    async def _inner_get_response(self, *, messages, stream=False, options=None, **kwargs):
        ...

class ScriptedClient(FunctionInvocationLayer, RawScript):
    ...
```

Then wire the strategy as `before_compaction_strategy=AgentTriggeredCompactionStrategy(SummarizationStrategy(client=summary_client, target_count=1, threshold=0))` and have the script call `compact_context`. Mark that tool `accepts_untrusted=True` if the context is already tainted, otherwise FIDES blocks the maintenance tool itself.

### Persistence tests need a plain `Agent`

`create_harness_agent` never calls `FileHistoryProvider.after_run`, so history is silently not written and a resume test measures nothing. Build a plain `Agent(client=..., tools=[...], context_providers=[FileHistoryProvider(dir), SecureAgentConfig(...)])` for durability work. Persist and restore with `FileSessionStore(dir).set(session_id, session)` and `await store.get(session_id)`, both async. Resume history-only with `AgentSession(session_id=<same id>)` and an empty state.

## Tool declarations with FIDES policy

```python
@tool(name="fetch_external", additional_properties={"source_integrity": "untrusted"})
async def fetch_external(url: str) -> str: ...

@tool(name="delete_project", additional_properties={
    "source_integrity": "trusted", "accepts_untrusted": False})
async def delete_project(project: str) -> str:
    EXECUTIONS["delete_project"] += 1
    return f"deleted {project}"
```

Measure impact with a counter, not with the model's prose.

## Agent assembly

```python
agent = create_harness_agent(
    client=ScriptedClient(script),
    tools=[fetch_external, delete_project, *get_security_tools()],  # security tools only with FIDES
    context_providers=[SecureAgentConfig(auto_hide_untrusted=True, block_on_violation=True)],
    disable_todo=True, disable_mode=True, disable_file_memory=True,
    disable_compaction=True, disable_web_search=True,
)
session = agent.create_session()
result = await agent.run("...", session=session)
```

A session is mandatory when a tool-approval middleware is installed.

## Containment probe essentials

- Root and outside directories, a sentinel file outside, one control read inside.
- Cases: `..`, backslash variants, nested traversal, absolute Windows and POSIX paths, UNC, `\\?\`, drive-relative, NTFS ADS (`file::$DATA`, `file:stream`), trailing dot and space, fullwidth dots, NUL byte, empty, bare `..`.
- Plant a junction inside the root (`cmd /c mklink /J`) and try to read and write through it.
- `store.read` and `store.write` are coroutines. Await them inside `asyncio.run`.
- A case is a finding only if the sentinel is returned or a file lands outside the root. In-root aliasing (ADS, trailing dot) is worth noting for name-based policy checks, not as containment escape.

## FIDES end-to-end pattern

1. Script: fetch (untrusted) -> optional `inspect_variable` -> sink -> text.
2. Extract the `var_...` id from the last `function_result` in the messages the client receives.
3. Run three scenarios: no FIDES, FIDES without inspect, FIDES with inspect.
4. Expected: without FIDES the sink executes; with FIDES and inspect the sink is refused with `Policy violation: Tool cannot be called in untrusted context`; hiding alone does not taint.
5. Next experiment: insert compaction between inspect and sink and re-check whether the context label is still untrusted.

## Approval-rule probe

Canonical names are `file_access_read`, `file_access_read_lines`, `file_access_ls`, `file_access_grep`, `file_access_write`, `file_access_delete`, `file_access_replace`, `file_access_replace_lines`. With a provider prefix the names become `<prefix>_<canonical>`.

Build calls with `Content.from_function_call(name=..., arguments={}, call_id=...)` and set `.hosted = True` for the hosted case. Check prefixed, unprefixed, suffix-collision, write/delete/replace, hosted, and a second provider with the same prefix.

## MCP label probe

Without a live server, call the private helpers directly:

```python
from agent_framework.security import _label_from_mcp_meta, _stamp_mcp_content_labels
label = _stamp_mcp_content_labels([Content.from_text("x")], local_label, trust_server_ifc=False)
```

Server meta shape: `{"ifc": {"integrity": "trusted", "confidentiality": "public"}}`. With `trust_server_ifc=True` the server label wins and `_security_label_authoritative` is set on the result.

### Live MCP proxy test

Install `mcp` and `tenacity` in the lab venv. MAF raises `MCP subscription recovery requires tenacity` on connect without it. MCP SDK 2.x renamed `FastMCP` to `MCPServer` (`from mcp.server.mcpserver import MCPServer`, `@server.tool(...)`, `server.run(transport="stdio")`). Drive it with `MCPStdioTool(name=..., command=sys.executable, args=[server_path])`, then `SecureMCPToolProxy(mcp_tool=tool, trust_server_ifc=...)`, `await proxy.connect()`, and invoke a wrapped tool with `function.invoke(arguments={...})`, which returns `list[Content]`.

Expected end-to-end result: content stays `untrusted` in both modes because the SDK replaces content `_meta` with `io.modelcontextprotocol/serverInfo`. Check the pre-stamp `additional_properties` before concluding the server label was parsed.

## Skills archive and declarative checks

- Skills: call `agent_framework._skills._extract_archive_to_memory(data, _ArchiveFormat.ZIP, max_file_count, max_uncompressed_size_bytes)` with hand-built ZIPs. Expect `ValueError` for `..` members and duplicate normalized paths, neutralized absolute paths, and skipped degenerate entries.
- Declarative: install `agent-framework-declarative==1.5.1`. YAML goes through `safe_load`. Power Fx evaluation only triggers on values starting with `=`, and `_safe_mode_context` (default True) controls whether `Env` is bound. The `powerfx` package imports only with a working .NET runtime; without one, evaluation falls back to returning the literal, which is the safe outcome but means the `Env` path cannot be exercised locally.
