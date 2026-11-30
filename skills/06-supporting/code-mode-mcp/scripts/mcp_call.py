"""Minimal MCP client so Hermes MCP tools can be called as plain Python.

Implements the two transports the configured servers use:

* stdio              -> newline-delimited JSON-RPC 2.0 over a child process pipe
* streamable HTTP    -> POST JSON-RPC, JSON or SSE response, mcp-session-id header

No third-party dependencies beyond PyYAML for reading config.yaml.

Usage inside execute_code:

    import sys
    sys.path.insert(0, r"C:/Users/TUF-GAMING/AppData/Local/hermes/skills/code-mode-mcp/scripts")
    import mcp_call

    mcp_call.servers()                      # configured + enabled
    mcp_call.list_tools("mantis")           # full definitions (costly, cached to disk)
    mcp_call.tools("mantis")                # name + one-line description only
    mcp_call.call("mantis", "list_bounties", {"limit": 20})

Sessions are cached per process, so a long execute_code kernel reuses one
connection instead of paying a handshake per call.
"""

from __future__ import annotations

import json
import os
import pathlib
import queue
import re
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque

PROTOCOL_VERSION = "2025-06-18"
DEFAULT_TIMEOUT = 60.0
CLIENT_INFO = {"name": "hermes-code-mode", "version": "1.0.0"}


# --------------------------------------------------------------------------
# locations and secrets
# --------------------------------------------------------------------------

def hermes_home() -> pathlib.Path:
    cands = []
    if os.environ.get("HERMES_HOME"):
        cands.append(pathlib.Path(os.environ["HERMES_HOME"]))
    cands.append(pathlib.Path.home() / ".hermes")
    if os.environ.get("LOCALAPPDATA"):
        cands.append(pathlib.Path(os.environ["LOCALAPPDATA"]) / "hermes")
    for c in cands:
        if (c / "config.yaml").exists():
            return c
    raise FileNotFoundError("config.yaml not found in any known Hermes home")


HOME = hermes_home()
RUNTIME = HOME / "code_mode"
CACHE = RUNTIME / "cache"
TOKENS = HOME / "mcp-tokens"

_dotenv: dict[str, str] | None = None


def _env_file() -> dict[str, str]:
    global _dotenv
    if _dotenv is None:
        _dotenv = {}
        path = HOME / ".env"
        if path.exists():
            for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                k, v = line.split("=", 1)
                _dotenv[k.strip()] = v.strip().strip('"').strip("'")
    return _dotenv


def secret(name: str) -> str | None:
    if name in os.environ:
        return os.environ[name]
    return _env_file().get(name)


def _expand(value):
    """Resolve ${VAR} placeholders. Missing variables are an error, not empty."""
    if not isinstance(value, str):
        return value
    out, i = [], 0
    while True:
        j = value.find("${", i)
        if j < 0:
            out.append(value[i:])
            break
        k = value.find("}", j)
        if k < 0:
            out.append(value[i:])
            break
        out.append(value[i:j])
        name = value[j + 2:k]
        val = secret(name)
        if val is None:
            raise KeyError(f"missing secret {name} (checked env and .env)")
        out.append(val)
        i = k + 1
    return "".join(out)


def _scalar(text: str):
    s = text.strip()
    if not s:
        return None
    if s[0] in "\"'":
        end = s.find(s[0], 1)
        return s[1:end] if end > 0 else s[1:]
    lowered = s.lower()
    if lowered in ("true", "yes"):
        return True
    if lowered in ("false", "no"):
        return False
    if lowered in ("null", "~", "none"):
        return None
    try:
        return int(s)
    except ValueError:
        pass
    try:
        return float(s)
    except ValueError:
        pass
    return s


def _node(lines: list[str], lo: int, hi: int, indent: int):
    """Parse one indented YAML node (mapping or sequence). Subset only."""
    first = next((ln for ln in lines[lo:hi] if ln.strip()), "")
    if first.lstrip().startswith("- "):
        items, i = [], lo
        while i < hi:
            line = lines[i]
            if not line.strip():
                i += 1
                continue
            ind = len(line) - len(line.lstrip())
            if ind < indent:
                break
            if ind == indent and line.lstrip().startswith("- "):
                items.append(_scalar(line.lstrip()[2:]))
            i += 1
        return items, i
    data: dict = {}
    i = lo
    while i < hi:
        line = lines[i]
        if not line.strip():
            i += 1
            continue
        ind = len(line) - len(line.lstrip())
        if ind < indent:
            break
        if ind > indent:
            i += 1
            continue
        key, _, value = line.strip().partition(":")
        key = key.strip()
        if value.strip():
            data[key] = _scalar(value)
            i += 1
            continue
        j, child = i + 1, None
        while j < hi:
            if lines[j].strip():
                ind2 = len(lines[j]) - len(lines[j].lstrip())
                if ind2 <= indent:
                    break
                child = ind2
                break
            j += 1
        if child is None:
            data[key] = None
            i += 1
        else:
            data[key], i = _node(lines, j, hi, child)
    return data, i


def _parse_servers_block(text: str) -> dict:
    """Fallback for interpreters without PyYAML: parse only `mcp_servers:`."""
    lines = text.splitlines()
    start = None
    for idx, line in enumerate(lines):
        if line.rstrip() == "mcp_servers:":
            start = idx + 1
            break
    if start is None:
        return {}
    block = []
    for line in lines[start:]:
        if not line.strip() or line.lstrip().startswith("#"):
            block.append("")
            continue
        if not line.startswith((" ", "\t")):
            break
        block.append(line.rstrip())
    first = next((ln for ln in block if ln.strip()), None)
    if first is None:
        return {}
    parsed, _ = _node(block, 0, len(block), len(first) - len(first.lstrip()))
    return parsed or {}


def _write_cache(servers_cfg: dict) -> None:
    try:
        RUNTIME.mkdir(parents=True, exist_ok=True)
        (RUNTIME / "config.cache.json").write_text(
            json.dumps({"source": str(HOME / "config.yaml"), "mcp_servers": servers_cfg}, indent=1),
            encoding="utf-8",
        )
    except OSError:
        pass


def config() -> dict:
    path = HOME / "config.yaml"
    cache = RUNTIME / "config.cache.json"
    text = path.read_text(encoding="utf-8")
    try:
        import yaml
    except ImportError:
        yaml = None
    if yaml is not None:
        data = yaml.safe_load(text) or {}
        found = data.get("mcp_servers") or {}
        _write_cache(found)
        return found
    if cache.exists() and cache.stat().st_mtime >= path.stat().st_mtime:
        return json.loads(cache.read_text(encoding="utf-8")).get("mcp_servers") or {}
    return _parse_servers_block(text)


def servers(enabled_only: bool = True) -> dict:
    cfg = config()
    if not enabled_only:
        return cfg
    return {k: v for k, v in cfg.items() if v.get("enabled", True)}


# --------------------------------------------------------------------------
# errors
# --------------------------------------------------------------------------

class McpError(RuntimeError):
    def __init__(self, message: str, *, server: str = "", tool: str = "", detail: str = "",
                 retryable: bool = True):
        self.server, self.tool, self.detail = server, tool, detail
        self.retryable = retryable
        super().__init__(f"[{server}{'/' + tool if tool else ''}] {message}")


# --------------------------------------------------------------------------
# stdio transport
# --------------------------------------------------------------------------

class _Stdio:
    def __init__(self, name: str, cfg: dict, timeout: float):
        self.name = name
        self.timeout = timeout
        cmd = [str(cfg["command"])] + [str(a) for a in cfg.get("args") or []]
        env = os.environ.copy()
        for k, v in (cfg.get("env") or {}).items():
            env[str(k)] = _expand(str(v))
        creationflags = 0
        if os.name == "nt":
            creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            self.proc = subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, env=env, bufsize=0,
                creationflags=creationflags,
            )
        except FileNotFoundError as exc:
            raise McpError(f"cannot start {cmd[0]}: {exc}", server=name) from exc
        self._q: queue.Queue = queue.Queue()
        self._err = deque(maxlen=120)
        self._id = 0
        threading.Thread(target=self._pump_out, daemon=True).start()
        threading.Thread(target=self._pump_err, daemon=True).start()

    def _pump_out(self):
        for raw in self.proc.stdout:
            line = raw.decode("utf-8", errors="replace").strip()
            if not line:
                continue
            try:
                self._q.put(json.loads(line))
            except json.JSONDecodeError:
                self._err.append("nonjson: " + line[:200])

    def _pump_err(self):
        for raw in self.proc.stderr:
            line = raw.decode("utf-8", errors="replace").rstrip()
            if line:
                self._err.append(line)

    def _send(self, payload: dict):
        data = json.dumps(payload, separators=(",", ":")).encode() + b"\n"
        try:
            self.proc.stdin.write(data)
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise McpError(f"pipe closed: {exc}", server=self.name, detail=self.tail()) from exc

    def notify(self, method: str, params: dict | None = None):
        self._send({"jsonrpc": "2.0", "method": method, "params": params or {}})

    def request(self, method: str, params: dict | None = None, timeout: float | None = None):
        self._id += 1
        rid = self._id
        self._send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}})
        deadline = time.time() + (timeout or self.timeout)
        while True:
            left = deadline - time.time()
            if left <= 0:
                raise McpError(f"timeout after {timeout or self.timeout:.0f}s on {method}",
                               server=self.name, detail=self.tail())
            try:
                msg = self._q.get(timeout=left)
            except queue.Empty:
                continue
            if msg.get("id") != rid:
                continue
            if "error" in msg:
                err = msg["error"] or {}
                raise McpError(f"{err.get('code')}: {err.get('message')}",
                               server=self.name, detail=self.tail())
            return msg.get("result") or {}

    def tail(self, n: int = 8) -> str:
        return "\n".join(list(self._err)[-n:])

    def alive(self) -> bool:
        return self.proc.poll() is None

    def close(self):
        try:
            if self.alive():
                self.proc.terminate()
        except OSError:
            pass


# --------------------------------------------------------------------------
# streamable HTTP transport
# --------------------------------------------------------------------------

class _Http:
    def __init__(self, name: str, cfg: dict, timeout: float):
        self.name = name
        self.url = cfg["url"]
        self.timeout = timeout
        self.session_id: str | None = None
        self.protocol: str | None = None
        self._id = 0
        self._oauth_refresh: str | None = None
        self.headers = {"Content-Type": "application/json",
                        "Accept": "application/json, text/event-stream",
                        "User-Agent": CLIENT_INFO["name"]}
        for k, v in (cfg.get("headers") or {}).items():
            self.headers[str(k)] = _expand(str(v))
        if cfg.get("auth") == "oauth":
            tok = self._oauth_token()
            if tok:
                self.headers["Authorization"] = f"Bearer {tok}"

    # -- oauth ---------------------------------------------------------
    def _token_file(self) -> pathlib.Path:
        return TOKENS / f"{self.name}.json"

    def _oauth_token(self) -> str | None:
        path = self._token_file()
        if self._oauth_refresh:
            return self._oauth_refresh
        if not path.exists():
            raise McpError(f"no token file {path}; run `hermes mcp login {self.name}`", server=self.name)
        tok = json.loads(path.read_text(encoding="utf-8"))
        expires_at = tok.get("expires_at")
        if expires_at and expires_at - 60 > time.time():
            return tok.get("access_token")
        fresh = self._refresh(tok)
        if fresh:
            self._oauth_refresh = fresh
            return fresh
        raise McpError("access token expired and refresh failed; run `hermes mcp login " + self.name + "`",
                       server=self.name)

    def _refresh(self, tok: dict) -> str | None:
        refresh_token = tok.get("refresh_token")
        client_path = TOKENS / f"{self.name}.client.json"
        meta_path = TOKENS / f"{self.name}.meta.json"
        if not refresh_token or not client_path.exists() or not meta_path.exists():
            return None
        client = json.loads(client_path.read_text(encoding="utf-8"))
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        data = urllib.parse.urlencode({
            "grant_type": "refresh_token",
            "refresh_token": refresh_token,
            "client_id": client.get("client_id", ""),
        }).encode()
        req = urllib.request.Request(meta["token_endpoint"], data=data, method="POST",
                                     headers={"Content-Type": "application/x-www-form-urlencoded",
                                              "Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = json.loads(resp.read().decode())
        except (urllib.error.HTTPError, urllib.error.URLError, json.JSONDecodeError):
            return None
        return body.get("access_token")

    # -- jsonrpc -------------------------------------------------------
    def _post(self, payload: dict):
        self._id = payload.get("id") or self._id
        data = json.dumps(payload).encode()
        headers = dict(self.headers)
        if self.session_id:
            headers["Mcp-Session-Id"] = self.session_id
        if self.protocol:
            headers["MCP-Protocol-Version"] = self.protocol
        req = urllib.request.Request(self.url, data=data, method="POST", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                sid = resp.headers.get("mcp-session-id")
                if sid:
                    self.session_id = sid
                ctype = (resp.headers.get("Content-Type") or "").lower()
                raw = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")[:400]
            hint = " (auth failed, run `hermes mcp login " + self.name + "`)" if exc.code in (401, 403) else ""
            raise McpError(f"HTTP {exc.code}{hint}: {body}", server=self.name) from exc
        except urllib.error.URLError as exc:
            raise McpError(f"connection failed: {exc.reason}", server=self.name) from exc
        if not raw.strip():
            return None
        if "text/event-stream" in ctype:
            for line in raw.splitlines():
                if line.startswith("data:"):
                    chunk = line[5:].strip()
                    if not chunk:
                        continue
                    try:
                        msg = json.loads(chunk)
                    except json.JSONDecodeError:
                        continue
                    if msg.get("id") == payload.get("id"):
                        return msg
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            raise McpError(f"non-JSON response: {raw[:200]}", server=self.name)

    def notify(self, method: str, params: dict | None = None):
        # Notifications are best effort: several servers answer a POST with a
        # closed socket (no body to read), and a missing notification must not
        # kill an otherwise healthy session.
        try:
            self._post({"jsonrpc": "2.0", "method": method, "params": params or {}})
        except McpError:
            pass

    def request(self, method: str, params: dict | None = None, timeout: float | None = None):
        self._id += 1
        rid = self._id
        msg = self._post({"jsonrpc": "2.0", "id": rid, "method": method, "params": params or {}})
        if msg is None:
            raise McpError(f"empty response on {method}", server=self.name)
        if "error" in msg:
            err = msg["error"] or {}
            raise McpError(f"{err.get('code')}: {err.get('message')}", server=self.name)
        return msg.get("result") or {}

    def alive(self) -> bool:
        return True

    def close(self):
        pass


# --------------------------------------------------------------------------
# sessions
# --------------------------------------------------------------------------

_clients: dict[str, object] = {}
_lock = threading.Lock()


def _connect(name: str):
    cfg = servers()
    if name not in cfg:
        raise McpError(f"unknown or disabled server; have: {', '.join(sorted(cfg))}", server=name)
    entry = cfg[name]
    timeout = float(entry.get("connect_timeout") or DEFAULT_TIMEOUT)
    transport = _Http(name, entry, timeout) if entry.get("url") else _Stdio(name, entry, timeout)
    transport.request("initialize", {
        "protocolVersion": PROTOCOL_VERSION,
        "capabilities": {"roots": {"listChanged": False}},
        "clientInfo": CLIENT_INFO,
    }, timeout=timeout)
    transport.notify("notifications/initialized")
    if isinstance(transport, _Http):
        transport.protocol = PROTOCOL_VERSION
    return transport


def session(name: str):
    with _lock:
        client = _clients.get(name)
        if client is not None and getattr(client, "alive", lambda: True)():
            return client
        client = _connect(name)
        _clients[name] = client
        return client


def reset(name: str | None = None):
    with _lock:
        keys = [name] if name else list(_clients)
        for key in keys:
            client = _clients.pop(key, None)
            if client is None:
                continue
            try:
                client.close()
            except Exception:  # noqa: BLE001 - closing must never raise
                pass


# --------------------------------------------------------------------------
# discovery
# --------------------------------------------------------------------------

def _sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", (text or "").strip())
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]


def boilerplate(toolset: list[dict], cutoff: float = 0.3) -> set[str]:
    """Sentences repeated across most descriptions, e.g. an injection warning.

    Mantis puts the same 130-character warning in all 59 descriptions. Keeping
    it once is information; keeping it 59 times is a tax.
    """
    counts: dict[str, int] = {}
    for tool in toolset:
        for sentence in set(_sentences(tool.get("description", ""))):
            counts[sentence] = counts.get(sentence, 0) + 1
    limit = max(2, int(len(toolset) * cutoff))
    return {s for s, c in counts.items() if c >= limit and len(s) > 40}


def clean_description(desc: str, drop: set[str] | None = None, limit: int = 150,
                      escape: bool = True) -> str:
    kept = [s for s in _sentences(desc) if not drop or s not in drop]
    text = " ".join(kept) or (desc or "")
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > limit:
        text = text[: limit - 1].rsplit(" ", 1)[0] + "..."
    if escape:
        text = text.replace("\\", "/").replace('"', "'")
    return text


def list_tools(name: str, refresh: bool = False) -> list[dict]:
    """Full tool definitions for a server, cached on disk."""
    CACHE.mkdir(parents=True, exist_ok=True)
    path = CACHE / f"{name}.tools.json"
    if path.exists() and not refresh:
        age = time.time() - path.stat().st_mtime
        if age < 7 * 86400:
            return json.loads(path.read_text(encoding="utf-8"))["tools"]
    client = session(name)
    tools, cursor = [], None
    while True:
        result = client.request("tools/list", {"cursor": cursor} if cursor else {},
                                timeout=getattr(client, "timeout", DEFAULT_TIMEOUT))
        tools.extend(result.get("tools") or [])
        cursor = result.get("nextCursor")
        if not cursor:
            break
    path.write_text(json.dumps({"fetched_at": int(time.time()), "tools": tools}), encoding="utf-8")
    return tools


def tools(name: str, refresh: bool = False) -> list[tuple[str, str]]:
    """Compact catalogue: (name, first line of description). Cheap to print."""
    toolset = list_tools(name, refresh=refresh)
    drop = boilerplate(toolset)
    return [(t["name"], clean_description(t.get("description", ""), drop, limit=160))
            for t in toolset]


def schema(name: str, tool: str) -> dict:
    for t in list_tools(name):
        if t["name"] == tool:
            return t.get("inputSchema") or {}
    raise McpError("tool not found", server=name, tool=tool)


# --------------------------------------------------------------------------
# calls
# --------------------------------------------------------------------------

def _call_once(name: str, tool: str, arguments: dict | None, timeout: float | None):
    client = session(name)
    result = client.request("tools/call", {"name": tool, "arguments": arguments or {}},
                            timeout=timeout or getattr(client, "timeout", DEFAULT_TIMEOUT))
    content = result.get("content") or []
    texts = [c.get("text", "") for c in content if c.get("type") == "text"]
    if result.get("isError"):
        detail = ("\n".join(texts) or "tool reported isError")[:800]
        raise McpError(f"tool error: {detail}", server=name, tool=tool, retryable=False)
    if "structuredContent" in result and result["structuredContent"] is not None:
        return result["structuredContent"]
    if len(texts) == 1:
        text = texts[0].strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return text
    if texts:
        return {"text": "\n".join(texts),
                "other": [c for c in content if c.get("type") != "text"]}
    return result


def call(name: str, tool: str, arguments: dict | None = None, timeout: float | None = None,
         retries: int = 1, omit_nulls: bool = True):
    """Call one MCP tool and return its payload, unwrapped when possible.

    None-valued arguments are dropped by default: a generated wrapper passes
    every declared parameter, and most servers reject an explicit null on an
    optional field (validation_error on e.g. `q: null`). Pass omit_nulls=False
    when a schema genuinely needs a JSON null.

    Transport failures are retried once with a fresh session; a tool that
    reports isError raises immediately, because retrying it just repeats the
    same failure.
    """
    args = arguments or {}
    if omit_nulls:
        args = {k: v for k, v in args.items() if v is not None}
    attempt = 0
    while True:
        try:
            return _call_once(name, tool, args, timeout)
        except McpError as exc:
            if not exc.retryable or attempt >= retries:
                raise
        except OSError:
            if attempt >= retries:
                raise
        attempt += 1
        reset(name)
        time.sleep(0.5 * attempt)


def call_many(name: str, tool: str, batch: list[dict], timeout: float | None = None) -> list:
    """Sequential fanout in one script, so the model never sees intermediate results."""
    out = []
    for args in batch:
        out.append(call(name, tool, args, timeout=timeout))
    return out


def measure(value, label: str = "") -> dict:
    """Rough context cost of a payload: chars and chars/4 token estimate."""
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return {"label": label, "chars": len(text), "tokens_est": round(len(text) / 4)}


# --------------------------------------------------------------------------
# CLI (for smoke tests and shell use)
# --------------------------------------------------------------------------

def _main(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    cmd = argv[0]
    if cmd == "servers":
        for name, entry in sorted(servers().items()):
            kind = "http" if entry.get("url") else "stdio"
            print(f"{name:18} {kind:6} {entry.get('url') or entry.get('command')}")
        return 0
    if cmd == "tools":
        name = argv[1]
        rows = tools(name, refresh="--refresh" in argv)
        for tool_name, desc in rows:
            print(f"{tool_name:34} {desc}")
        print(f"-- {len(rows)} tools")
        return 0
    if cmd == "call":
        name, tool = argv[1], argv[2]
        args = {}
        if "--json" in argv:
            args = json.loads(argv[argv.index("--json") + 1])
        elif len(argv) > 3:
            args = json.loads(argv[3])
        timeout = None
        if "--timeout" in argv:
            timeout = float(argv[argv.index("--timeout") + 1])
        print(json.dumps(call(name, tool, args, timeout=timeout), indent=1, ensure_ascii=False)[:20000])
        return 0
    print(f"unknown command {cmd}", flush=True)
    return 2


if __name__ == "__main__":
    import sys

    sys.exit(_main(sys.argv[1:]))
