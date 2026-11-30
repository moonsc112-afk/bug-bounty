"""Template: unified stdio MCP bridge = forwarded Hermes tools + Box run_forge_test.

Copy to a runnable path, set the environment variables below, then launch it through
supergateway as Streamable HTTP. See references/remote-mcp-bridge.md.
"""

from __future__ import annotations

import base64
import json
import os
import queue
import re
import subprocess
import sys
import threading
import uuid

# EDIT THESE for the host/profile (or set the environment variables).
HERMES_EXE = os.environ.get("HERMES_EXE", "hermes")
HERMES_HOME = os.environ.get("HERMES_HOME", os.path.join(os.path.expanduser("~"), ".hermes"))
BOX_SCRIPTS = os.environ.get("BOX_MCP_SCRIPTS", "")
CHILD_LOG = os.environ.get("BRIDGE_CHILD_LOG", os.path.join(os.environ.get("TMPDIR", "/tmp"), "unified_mcp_child.log"))

if not BOX_SCRIPTS:
    raise SystemExit("Set BOX_MCP_SCRIPTS to the simular-box-offload/scripts directory")
sys.path.insert(0, BOX_SCRIPTS)
import boxmcp  # noqa: E402

PATH_RE = re.compile(r"^(src|test)/[A-Za-z0-9_][A-Za-z0-9_/.-]*\.sol$")
TEST_RE = re.compile(r"^[A-Za-z0-9_]+$")
COMMANDS = {
    "forge build": [],
    "forge test": [],
    "forge test -vv": ["-vv"],
    "forge test -vvv": ["-vvv"],
}
MAX_BYTES = 200_000


class HermesChild:
    def __init__(self):
        env = dict(os.environ)
        env["HERMES_HOME"] = HERMES_HOME
        self.log = open(CHILD_LOG, "ab", buffering=0)
        self.proc = subprocess.Popen(
            [HERMES_EXE, "mcp-serve", "--tools-only"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=self.log,
            env=env, bufsize=1, universal_newlines=True,
        )
        self.lock = threading.Lock()
        self.next_id = 1000
        self.inbox = queue.Queue()
        threading.Thread(target=self._reader, daemon=True).start()
        self.request("initialize", {
            "protocolVersion": "2025-06-18",
            "capabilities": {},
            "clientInfo": {"name": "unified-bridge", "version": "1.0"},
        })
        self.notify("notifications/initialized", {})
        resp = self.request("tools/list", {})
        self.tools = resp.get("result", {}).get("tools", [])
        if not self.tools:
            raise RuntimeError("Hermes child exposed no tools: " + json.dumps(resp)[:500])

    def _reader(self):
        for line in self.proc.stdout:
            try:
                self.inbox.put(json.loads(line))
            except json.JSONDecodeError:
                continue

    def _write(self, payload):
        with self.lock:
            self.proc.stdin.write(json.dumps(payload) + "\n")
            self.proc.stdin.flush()

    def notify(self, method, params):
        self._write({"jsonrpc": "2.0", "method": method, "params": params})

    def request(self, method, params):
        with self.lock:
            mid = self.next_id
            self.next_id += 1
            self.proc.stdin.write(json.dumps({
                "jsonrpc": "2.0", "id": mid, "method": method, "params": params,
            }) + "\n")
            self.proc.stdin.flush()
        while True:
            msg = self.inbox.get(timeout=120)
            if msg.get("id") == mid:
                return msg


CHILD = None


def sandbox_tool():
    return {
        "name": "run_forge_test",
        "description": "Run an allowlisted Foundry build or test in an isolated cloud box. Supply full Solidity sources under src/ and test/. forge-std is installed automatically.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "files": {"type": "object", "additionalProperties": {"type": "string"},
                           "description": "Map of 'src/X.sol' or 'test/X.sol' to full source text."},
                "command": {"type": "string", "enum": list(COMMANDS), "default": "forge test"},
                "match_test": {"type": "string"},
                "fuzz_runs": {"type": "integer", "minimum": 1, "maximum": 10000},
                "timeout_s": {"type": "integer", "minimum": 30, "maximum": 600, "default": 300},
            },
            "required": ["files"],
        },
    }


def _err(text):
    return {"content": [{"type": "text", "text": text}], "isError": True}


def _ok(text):
    return {"content": [{"type": "text", "text": text}]}


def run_forge(args):
    files = args.get("files")
    if not isinstance(files, dict) or not (1 <= len(files) <= 20):
        return _err("files must be an object with 1 to 20 Solidity files")
    command = args.get("command", "forge test")
    if command not in COMMANDS:
        return _err("command must be one of: " + ", ".join(COMMANDS))
    total = 0
    for path, content in files.items():
        if not isinstance(path, str) or not isinstance(content, str):
            return _err("each file needs string path and content")
        if not PATH_RE.fullmatch(path) or ".." in path:
            return _err(f"invalid path {path!r}: use src/X.sol or test/X.sol")
        total += len(content.encode("utf-8"))
    if total > MAX_BYTES:
        return _err(f"total source size {total} exceeds {MAX_BYTES} bytes")

    extra = list(COMMANDS[command])
    match = args.get("match_test")
    if match:
        if not isinstance(match, str) or not TEST_RE.fullmatch(match):
            return _err("match_test must be a plain identifier")
        extra += ["--match-test", match]
    fuzz = args.get("fuzz_runs")
    if fuzz is not None:
        if not isinstance(fuzz, int) or not (1 <= fuzz <= 10000):
            return _err("fuzz_runs must be 1-10000")
        extra += ["--fuzz-runs", str(fuzz)]
    timeout = args.get("timeout_s", 300)
    if not isinstance(timeout, int) or not (30 <= timeout <= 600):
        return _err("timeout_s must be 30-600")

    d = "/workspace/gemini-" + uuid.uuid4().hex[:10]
    cmds = [f"mkdir -p {d}/src {d}/test {d}/lib"]
    for path, content in files.items():
        b64 = base64.b64encode(content.encode("utf-8")).decode("ascii")
        cmds.append(f"printf '%s' '{b64}' | base64 -d > {d}/{path}")
    toml_b64 = base64.b64encode(b"[profile.default]\nsrc = 'src'\ntest = 'test'\nlibs = ['lib']\n").decode("ascii")
    cmds.append(f"printf '%s' '{toml_b64}' | base64 -d > {d}/foundry.toml")
    cmds.append(f"if [ ! -d {d}/lib/forge-std ]; then git clone -q --depth 1 https://github.com/foundry-rs/forge-std {d}/lib/forge-std; fi")
    tail = " ".join([command] + extra)
    cmds.append(f'export PATH="$HOME/.foundry/bin:$PATH"; cd {d} && {tail} 2>&1; echo "EXIT:$?"')
    try:
        boxmcp.call("box_ensure")
        out = boxmcp.call("shell", {"command": " && ".join(cmds), "timeout_s": timeout})
    except Exception as exc:
        return _err("box call failed: " + repr(exc))
    text = str(out)
    if len(text) > 14000:
        text = text[:7000] + "\n...[truncated]...\n" + text[-7000:]
    return _ok(f"sandbox: {d}\ncommand: {tail}\n\n{text}")


def respond(mid, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": mid}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    sys.stdout.write(json.dumps(msg) + "\n")
    sys.stdout.flush()


def main():
    global CHILD
    CHILD = HermesChild()
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except json.JSONDecodeError:
            continue
        if "id" not in req:
            continue
        mid, method, params = req["id"], req.get("method"), req.get("params") or {}
        if method == "initialize":
            respond(mid, {
                "protocolVersion": "2025-06-18",
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "hermes-safe-plus-sandbox", "version": "1.0"},
                "instructions": "Hermes web tools plus a cloud-sandbox forge runner. No host messaging, file or terminal tools.",
            })
        elif method == "ping":
            respond(mid, {})
        elif method == "tools/list":
            respond(mid, {"tools": CHILD.tools + [sandbox_tool()]})
        elif method == "tools/call":
            if params.get("name") == "run_forge_test":
                respond(mid, run_forge(params.get("arguments") or {}))
            else:
                resp = CHILD.request("tools/call", params)
                if "error" in resp:
                    respond(mid, error=resp["error"])
                else:
                    respond(mid, resp.get("result"))
        else:
            respond(mid, error={"code": -32601, "message": "method not found"})


if __name__ == "__main__":
    main()
