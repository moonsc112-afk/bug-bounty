#!/usr/bin/env python3
"""Read-only probe for a hosted MCP server over Streamable HTTP.

Usage:
  python mcp_http_probe.py https://mcp.example.com/v2/mcp
  python mcp_http_probe.py https://mcp.example.com/v2/mcp --call tool_name --args '{"url":"https://example.com"}'
  python mcp_http_probe.py https://mcp.example.com/v2/mcp --bearer-env VENDOR_API_KEY

Default behaviour is discovery only: initialize and paginate tools/list.
A tool call runs only when --call is supplied, so keep that opt-in and use a
harmless argument (a known public URL or a one-word query).

The bearer token is read from an environment variable, never from the command
line, and is never printed. Server responses are truncated for safe display.
"""

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

DEFAULT_PROTOCOL = "2025-06-18"


def parse_events(raw: bytes, content_type: str):
    text = raw.decode("utf-8", "replace")
    if "text/event-stream" in (content_type or ""):
        for chunk in text.split("\n\n"):
            data_lines = [line[5:].strip() for line in chunk.splitlines() if line.startswith("data:")]
            if not data_lines:
                continue
            try:
                yield json.loads("\n".join(data_lines))
            except json.JSONDecodeError:
                continue
        return
    try:
        yield json.loads(text)
    except json.JSONDecodeError:
        return


class Client:
    def __init__(self, url, bearer, protocol: str, timeout: int):
        self.url = url
        self.protocol = protocol
        self.timeout = timeout
        self.session = None
        self.next_id = 1
        self.headers = {
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "MCP-Protocol-Version": protocol,
            "User-Agent": "hermes-mcp-probe/1.0",
        }
        if bearer:
            self.headers["Authorization"] = f"Bearer {bearer}"

    def rpc(self, method: str, params=None, notify: bool = False):
        body = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            body["params"] = params
        request_id = None
        if not notify:
            request_id = self.next_id
            self.next_id += 1
            body["id"] = request_id
        headers = dict(self.headers)
        if self.session:
            headers["Mcp-Session-Id"] = self.session
        request = urllib.request.Request(
            self.url, data=json.dumps(body).encode(), headers=headers, method="POST"
        )
        try:
            response = urllib.request.urlopen(request, timeout=self.timeout)
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")[:1200]
            print(f"HTTP {exc.code} for {method}: {detail}", file=sys.stderr)
            raise
        self.session = response.headers.get("Mcp-Session-Id") or self.session
        events = list(parse_events(response.read(), response.headers.get("Content-Type")))
        for event in events:
            if isinstance(event, dict) and event.get("id") == request_id:
                return event
        return events[-1] if events else None


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe a hosted MCP server over Streamable HTTP.")
    parser.add_argument("url")
    parser.add_argument("--call", help="tool name to invoke after discovery")
    parser.add_argument("--args", default="{}", help="JSON object of tool arguments")
    parser.add_argument("--bearer-env", help="environment variable holding a bearer token")
    parser.add_argument("--protocol", default=DEFAULT_PROTOCOL)
    parser.add_argument("--timeout", type=int, default=90)
    parser.add_argument("--max-pages", type=int, default=10)
    args = parser.parse_args()

    bearer = os.environ.get(args.bearer_env) if args.bearer_env else None
    if args.bearer_env and not bearer:
        print(f"environment variable {args.bearer_env} is empty", file=sys.stderr)
        return 2

    client = Client(args.url, bearer, args.protocol, args.timeout)
    init = client.rpc(
        "initialize",
        {
            "protocolVersion": args.protocol,
            "capabilities": {},
            "clientInfo": {"name": "hermes-mcp-probe", "version": "1.0"},
        },
    )
    server = (init or {}).get("result", {}).get("serverInfo", {})
    print(f"server: {server.get('name')} {server.get('version')} protocol={args.protocol}")
    client.rpc("notifications/initialized", {}, notify=True)

    tools = []
    cursor = None
    for page in range(1, args.max_pages + 1):
        params = {"cursor": cursor} if cursor else {}
        result = (client.rpc("tools/list", params) or {}).get("result", {})
        batch = result.get("tools", [])
        tools.extend(batch)
        cursor = result.get("nextCursor")
        print(f"tools page {page}: {len(batch)} nextCursor={cursor!r}")
        if not cursor:
            break

    print(f"TOTAL TOOLS: {len(tools)}")
    for tool in tools:
        description = (tool.get("description") or "").replace("\n", " ")[:120]
        print(f"- {tool.get('name')}: {description}")

    if args.call:
        try:
            tool_args = json.loads(args.args)
        except json.JSONDecodeError as exc:
            print(f"--args is not valid JSON: {exc}", file=sys.stderr)
            return 2
        print(f"\nCALL {args.call} {json.dumps(tool_args)[:300]}")
        response = client.rpc("tools/call", {"name": args.call, "arguments": tool_args})
        result = (response or {}).get("result", {})
        print(f"isError: {result.get('isError')}")
        for item in result.get("content", [])[:3]:
            text = item.get("text", "")
            print(f"type={item.get('type')} chars={len(text)}")
            print(text[:1500])
        if not result.get("content"):
            print(json.dumps(response, indent=2)[:1500])
    return 0


if __name__ == "__main__":
    sys.exit(main())
