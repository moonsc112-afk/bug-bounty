# craft-anything as a fast triage front-end

Use when a native or app target is new and the question is "what is this" or
"which functions matter", before paying REA/Ghidra startup cost. craft-anything
is a separate product with its own CLI and MCP server, not an REA provider.

## Division of labour

| Question | Use |
|---|---|
| Format, architecture, toolchain, imports, mitigations | craft-anything `triage` and `core-overview-show` |
| Which functions, strings or app-graph nodes exist | craft-anything `native-functions-list`, `native-strings-find`, `app-graph-build` |
| What does this function do, first pass | craft-anything `native-function-pseudocode` |
| Typed pseudo-C, xrefs, call graph, value flow, evidence coverage | REA `analyze_function` or `procedure_pseudo_code` with Ghidra |
| Hard function, custom script, data types | Ghidra directly |
| Clone or rebuild an app or website | craft-anything `rebuild` (not an audit tool) |
| Solana SBF or eBPF ELF | craft-anything SBF disassembler or `llvm-objdump`; REA rejects the format |

## Verified command forms (0.6.1, Windows)

```bash
craft-anything-cli triage C:/path/target.exe
craft-anything-cli --deep core-overview-show C:/path/target.exe
craft-anything-cli --deep native-functions-list C:/path/target.exe --limit 5000
craft-anything-cli --deep native-function-pseudocode C:/path/target.exe --function 0x140001140
craft-anything-cli --deep native-strings-find C:/path/target.exe --pattern "text"
craft-anything-cli commands
craft-anything-cli mcp --deep
```

`--deep` is required for any tool that reads inside the target; without it the
run stays in Clean room and refuses those tools. Opening the target is done by
the command itself, so there is no separate `open` step in the CLI.

## Settings and flags that matter

- Point the engine at an existing Ghidra and JDK; the environment variables are
  not enough:

```bash
craft-anything-cli settings-set --key engines.ghidra.install_dir --value '"E:/path/ghidra_12.2_PUBLIC"'
craft-anything-cli settings-set --key engines.ghidra.java_home --value '"E:/path/jdk-25"'
craft-anything-cli engines-list
```

- `mcp --deep` starts the MCP server in Deep mode. `mcp --all-tools` exposes
  every toolset at handshake; without it the server lists Essentials only.
- `enable_toolset <id>` is per connection. A client that ignores MCP
  `listChanged` will not see the new tools mid-session; drive the CLI directly
  in that case. The server flag and the client cache behaviour are in
  `hermes-agent`, `references/native-mcp.md`.

## What the output is, and is not

- The built-in lifter is register-level. On the same CRT init function, Ghidra
  produced typed C with a `for` loop and named CRT calls, while craft-anything
  produced 111 lines with raw registers, gotos and inline asm, labelled
  `partly unstructured`. Both agreed on the entry-point call order. Use it for
  orientation, not to prove logic.
- Function counts are provider inventories, not ground truth. On one stripped
  PE, craft-anything reported 103 local functions and Ghidra 198 procedures,
  because Ghidra's inventory includes imports and thunks. Never compare counts
  across providers without naming the definition.
- There is no symbolic-execution engine, no syscall tracer and no memory-state
  capture. `pcap` support reads capture files; it does not sniff. Clean room is
  a policy, not an OS sandbox.
- The MCP server is early alpha; read `docs/STATUS.md` before trusting a
  feature that was not exercised in the current session.
