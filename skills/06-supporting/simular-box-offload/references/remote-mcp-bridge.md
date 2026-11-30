# Remote MCP bridge with Box-backed execution

Base HTTPS bridge mechanics (supergateway, cloudflared, browser-client limits) live in `hermes-agent` → `references/native-mcp.md`. This file covers the extension that adds a *cloud execution tool* to that bridge without exposing the host.

## Client surface decision

- **Local CLI client** (Gemini CLI, Claude Code, Codex): stdio works. Point it at `hermes mcp-serve` with `HERMES_HOME` in `env`, use the absolute `hermes.exe` path when the client sanitizes PATH, and set `"timeout": 30000` because `gemini mcp list` probes with a 5 s default while Hermes startup takes several seconds.
- **Browser/cloud client** (Gemini Apps Developer Mode): only a public `https://` Streamable HTTP endpoint works. No localhost, no stdio command, no custom headers or API key; OAuth fields are for real OAuth only.

## Why one unified stdio server

supergateway's `--config` serves each entry at its own `/<name>` path. A browser client accepts one URL, so two entries cannot be merged into one endpoint. Run a single stdio MCP server that:

1. spawns `hermes mcp-serve --tools-only` and caches its `tools/list`;
2. forwards `tools/call` for those names to the child;
3. implements `run_forge_test` locally through `scripts/boxmcp.py`;
4. advertises the union from its own `tools/list`.

Copy `templates/unified_mcp.py`, set `HERMES_EXE`, `HERMES_HOME` and `BOX_MCP_SCRIPTS`, then launch it with supergateway using an explicit `--tools` allowlist that includes both the forwarded names and `run_forge_test`.

```bash
npx -y supergateway --stdio '"<python.exe>" "<unified_mcp.py>"' \
  --outputTransport streamableHttp --port 8123 --host 127.0.0.1 \
  --streamableHttpPath /mcp-<random-secret> \
  --tools run_forge_test --tools web_search --tools web_extract \
  --tools vision_analyze --tools skill_view --tools skills_list \
  --tools text_to_speech --protocolVersion 2025-06-18
```

## run_forge_test contract

- Input `files`: map of `src/X.sol` or `test/X.sol` to full source text. Reject `..`, other directories, non-`.sol` paths, more than 20 files or more than ~200 KB total.
- `command`: allowlist only (`forge build`, `forge test`, `forge test -vv`, `forge test -vvv`). Optional `match_test` as a plain identifier, `fuzz_runs` 1-10000, `timeout_s` 30-600.
- Build one shell command: `mkdir -p` fresh dir, write each file with `printf '%s' '<base64>' | base64 -d > path`, write `foundry.toml` the same way, clone forge-std if absent, then `export PATH="$HOME/.foundry/bin:$PATH"; cd <dir> && <forge command> 2>&1; echo "EXIT:$?"`.
- Call `boxmcp.call("box_ensure")` first so a hibernated box wakes, then `boxmcp.call("shell", {...})`. Return the sandbox path, the command, and head+tail of output so counterexample dumps do not flood context.

Do not build the config with a `cat <<'EOF'` heredoc joined by `&&` to later commands: the join puts `&&` after the terminator and the heredoc never closes. Base64-write config files instead.

## Verification order

1. Local stdio harness against the unified server: `initialize`, `tools/list` (expect forwarded names plus `run_forge_test`), then one small `run_forge_test` with a trivial counter contract and test. Look for `[PASS]` and `EXIT:0`.
2. Restart supergateway on the chosen port. If the old gateway was launched as a background session, killing that session may not kill the child process: find the listener with `netstat -ano | grep :8123` and `taskkill /PID <pid> /F` before restarting.
3. Start the tunnel with `cloudflared tunnel --url http://127.0.0.1:8123 --no-autoupdate --protocol http2`. QUIC quick tunnels can fail registration with `context deadline exceeded`; http2 is the reliable fallback.
4. From the internet, POST `initialize` then `tools/list` with `Accept: application/json, text/event-stream` to the full public URL. Confirm the exact tool names. Then POST a `tools/call` for `run_forge_test` and confirm the forge output comes back.
5. Tell the user to Sync schema in the client's Tool schemas tab; the client caches tool definitions and will not show a new tool otherwise.

## Operating rules

- The tunnel URL plus random path is the credential. Never paste it into shared channels; anyone holding it can spend box credits.
- `mcp-serve --tools-only` keeps messaging, approvals, terminal, file and code-execution tools off the remote surface. Do not relax this for convenience.
- Box burns credit while awake. Hibernate after the session; `box_ensure` in the tool wakes it on the next call.
- The tool runs in the cloud box, not on the operator's Windows host. That separation is the reason to use this bridge rather than a local shell tool.
