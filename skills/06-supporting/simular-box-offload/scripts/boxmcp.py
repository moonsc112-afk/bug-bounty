"""Direct MCP Streamable-HTTP client for Simular Box, using Hermes' stored OAuth token.
Stdlib only. Never prints tokens. Usage: import boxmcp; boxmcp.call(tool, args)
"""
import json, time, uuid, urllib.request, urllib.parse, os

HOME = r"C:\Users\TUF-GAMING\AppData\Local\hermes"
TOK = os.path.join(HOME, "mcp-tokens", "box.json")
CLIENT = os.path.join(HOME, "mcp-tokens", "box.client.json")
META = os.path.join(HOME, "mcp-tokens", "box.meta.json")
URL = "https://mcp.box.simular.ai/mcp"


def _load():
    with open(TOK, encoding="utf-8") as f:
        return json.load(f)


def _refresh(tok):
    meta = json.load(open(META, encoding="utf-8"))
    client = json.load(open(CLIENT, encoding="utf-8"))
    data = urllib.parse.urlencode({
        "grant_type": "refresh_token",
        "refresh_token": tok["refresh_token"],
        "client_id": client["client_id"],
    }).encode()
    req = urllib.request.Request(meta["token_endpoint"], data=data,
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req, timeout=60) as r:
        new = json.load(r)
    tok["access_token"] = new["access_token"]
    if new.get("refresh_token"):
        tok["refresh_token"] = new["refresh_token"]
    tok["expires_in"] = new.get("expires_in", 3600)
    tok["expires_at"] = time.time() + tok["expires_in"]
    with open(TOK, "w", encoding="utf-8") as f:
        json.dump(tok, f, indent=2)
    return tok


def _token():
    tok = _load()
    if tok.get("expires_at", 0) < time.time() + 120:
        tok = _refresh(tok)
    return tok["access_token"]


def _post(payload, session_id=None, token=None):
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
        "Authorization": "Bearer " + (token or _token()),
    }
    if session_id:
        headers["Mcp-Session-Id"] = session_id
    req = urllib.request.Request(URL, data=json.dumps(payload).encode(), headers=headers)
    try:
        r = urllib.request.urlopen(req, timeout=600)
    except urllib.error.HTTPError as e:
        body = e.read().decode(errors="replace")[:500]
        raise RuntimeError(f"HTTP {e.code}: {body}") from None
    sid = r.headers.get("Mcp-Session-Id")
    ctype = r.headers.get("Content-Type", "")
    raw = r.read().decode(errors="replace")
    if "text/event-stream" in ctype:
        out = None
        for line in raw.splitlines():
            if line.startswith("data:"):
                try:
                    msg = json.loads(line[5:].strip())
                except json.JSONDecodeError:
                    continue
                if isinstance(msg, dict) and ("result" in msg or "error" in msg):
                    out = msg
        return sid, out
    return sid, (json.loads(raw) if raw.strip() else None)


class Session:
    def __init__(self):
        self.sid = None
        self._init()

    def _init(self):
        sid, resp = _post({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
            "protocolVersion": "2025-03-26", "capabilities": {},
            "clientInfo": {"name": "hermes-direct", "version": "1.0"}}})
        if resp is None or "error" in resp:
            raise RuntimeError(f"initialize failed: {resp}")
        self.sid = sid
        _post({"jsonrpc": "2.0", "method": "notifications/initialized"}, session_id=self.sid)

    def call(self, name, arguments=None, _retry=True):
        payload = {"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": "tools/call",
                   "params": {"name": name, "arguments": arguments or {}}}
        try:
            _, resp = _post(payload, session_id=self.sid)
        except RuntimeError as e:
            if _retry and any(k in str(e) for k in ("401", "403", "404", "expired session")):
                if "expired" in str(e) or "404" in str(e):
                    self._init()
                    return self.call(name, arguments, _retry=False)
                _refresh(_load())
                self._init()
                return self.call(name, arguments, _retry=False)
            raise
        if resp is None:
            return "<no response>"
        if "error" in resp:
            return "ERROR: " + json.dumps(resp["error"])
        result = resp.get("result", {})
        parts = []
        for c in result.get("content", []):
            if c.get("type") == "text":
                parts.append(c.get("text", ""))
            elif c.get("type") == "image":
                parts.append(f"[image {c.get('mimeType')}, {len(c.get('data',''))} b64 chars]")
        if result.get("isError"):
            parts.append("[isError=true]")
        return "\n".join(parts) if parts else json.dumps(result)


_sess = None


def call(name, arguments=None):
    global _sess
    if _sess is None:
        _sess = Session()
    return _sess.call(name, arguments)


if __name__ == "__main__":
    import sys
    tool = sys.argv[1]
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    print(call(tool, args))
