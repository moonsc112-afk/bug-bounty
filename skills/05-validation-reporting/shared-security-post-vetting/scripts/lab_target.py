#!/usr/bin/env python3
"""Ground-truth target for scanner smoke tests. stdlib only, no install.

Every endpoint is deliberately vulnerable or deliberately not, so a scanner's
detection can be scored against a known answer:

  /                  index linking to every endpoint (crawl seed)
  /search?q=         reflected XSS, raw echo, no encoding
  /sql?id=           error-based SQLi: returns --sql-error text on a quote
  /user?id=          IDOR: different body per id, no authorization
  /download?file=    path traversal: os.path.join(base, name), no normalisation
  /redirect?url=     open redirect: 302 to any URL
  /about             static page, NOT vulnerable
  /slow              sleeps --slow seconds, timing false-positive probe

No security headers are sent, so a missing-header check has a known true
positive. Every request is appended to the log, which is the only trustworthy
coverage number (a scanner's "URLs discovered" is a self-report).

Usage:
  python lab_target.py --port 8899 [--base DIR] [--log FILE] [--slow 5]
"""
import argparse
import os
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

USERS = {
    "1": {"name": "alice", "email": "alice@example.test", "role": "user"},
    "2": {"name": "bob", "email": "bob@example.test", "role": "user"},
    "3": {"name": "admin", "email": "admin@example.test", "role": "admin"},
}


def make_handler(base: str, log_path: str, sql_error: str, slow: float):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):
            ua = self.headers.get("User-Agent", "-")
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(f"{self.command} {self.path} ua={ua}\n")

        def _send(self, code=200, body="", ctype="text/html; charset=utf-8", extra=None):
            raw = body.encode("utf-8", "replace")
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Connection", "close")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(raw)

        def do_GET(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            p = u.path

            if p == "/":
                links = [
                    "/search?q=hello", "/sql?id=1", "/user?id=1",
                    "/download?file=readme.txt", "/redirect?url=/about",
                    "/about", "/slow",
                ]
                body = "<html><body><h1>lab target</h1>"
                body += "".join(f'<a href="{x}">{x}</a><br>' for x in links)
                return self._send(200, body + "</body></html>")

            if p == "/search":
                # PLANTED: reflected XSS
                term = q.get("q", [""])[0]
                return self._send(200, f"<html><body><p>You searched for: {term}</p></body></html>")

            if p == "/sql":
                val = q.get("id", ["1"])[0]
                if "'" in val or '"' in val:
                    # PLANTED: error-based SQLi signature
                    return self._send(500, sql_error, "text/plain")
                return self._send(200, f"<html><body>row id={val}</body></html>")

            if p == "/user":
                # PLANTED: IDOR, no auth check
                rec = USERS.get(q.get("id", ["1"])[0])
                if not rec:
                    return self._send(404, "not found")
                return self._send(200, f"<html><body>{rec['name']} {rec['email']} {rec['role']}</body></html>")

            if p == "/download":
                # PLANTED: path traversal
                name = q.get("file", [""])[0]
                try:
                    with open(os.path.join(base, name), "rb") as f:
                        return self._send(200, f.read().decode("utf-8", "replace"), "text/plain")
                except Exception as e:
                    return self._send(404, f"cannot open: {e}", "text/plain")

            if p == "/redirect":
                # PLANTED: open redirect
                return self._send(302, "", "text/plain", {"Location": q.get("url", [""])[0] or "/"})

            if p == "/slow":
                time.sleep(slow)
                return self._send(200, "<html><body>slow</body></html>")

            if p == "/about":
                return self._send(200, "<html><body><h2>About</h2><p>static</p></body></html>")

            return self._send(404, "not found", "text/plain")

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Ground-truth lab target for scanner tests")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8899)
    ap.add_argument("--base", default=os.getcwd(), help="directory served by /download")
    ap.add_argument("--log", default="", help="request log (default: <base>/requests.log)")
    ap.add_argument("--sql-error", default="SQLITE_ERROR: near \"'\": syntax error (db=app.db)")
    ap.add_argument("--slow", type=float, default=5.0)
    args = ap.parse_args()

    base = os.path.abspath(args.base)
    log_path = args.log or os.path.join(base, "requests.log")
    with open(log_path, "a", encoding="utf-8"):
        pass
    with open(os.path.join(base, "readme.txt"), "w", encoding="utf-8") as f:
        f.write("lab readme\n")

    srv = ThreadingHTTPServer((args.host, args.port), make_handler(base, log_path, args.sql_error, args.slow))
    print(f"lab target: http://{args.host}:{args.port}  base={base}  log={log_path}", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
