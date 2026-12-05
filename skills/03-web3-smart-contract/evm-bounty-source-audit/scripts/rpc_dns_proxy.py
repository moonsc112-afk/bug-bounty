#!/usr/bin/env python3
"""HTTP -> HTTPS JSON-RPC proxy that pins an upstream IP and preserves SNI/Host.

Why: on some hosts the local resolver returns a poisoned or blocked address for a chain
RPC hostname, while the real edge answers normally. `curl --resolve` works, but `cast` and
`forge` have no equivalent flag, so every fork test fails with connection refused and looks
like a dead chain. This proxy listens on localhost and forwards each POST to the real edge
IP with the correct TLS SNI and Host header.

Usage:
    python rpc_dns_proxy.py --listen 8546 --host rpc.example.com --ip 203.0.113.10
    ROBINHOOD_RPC_URL=http://127.0.0.1:8546 forge test

Get the real IP with DoH when local DNS lies:
    curl -s -H 'accept: application/dns-json' \
      'https://cloudflare-dns.com/dns-query?name=<rpc-host>&type=A'

Only stdlib is used, so it runs on any Python 3.11+ without installs. Health check: GET /
"""
import argparse
import http.client
import socket
import ssl
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class SNIConnection(http.client.HTTPSConnection):
    """HTTPS connection to an IP literal that still sends the hostname as SNI."""

    def __init__(self, ip, server_hostname, **kwargs):
        self._sni = server_hostname
        super().__init__(ip, 443, **kwargs)

    def connect(self):
        sock = socket.create_connection((self.host, self.port), self.timeout)
        self.sock = self._context.wrap_socket(sock, server_hostname=self._sni)


def make_handler(upstream_host: str, upstream_ip: str):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, fmt, *args):  # keep forge output clean
            pass

        def _relay(self):
            length = int(self.headers.get("Content-Length") or 0)
            body = self.rfile.read(length) if length else b""
            conn = SNIConnection(
                upstream_ip,
                upstream_host,
                timeout=90,
                context=ssl.create_default_context(),
            )
            try:
                conn.putrequest("POST", "/", skip_host=True, skip_accept_encoding=True)
                conn.putheader("Host", upstream_host)
                conn.putheader("Content-Type", self.headers.get("Content-Type", "application/json"))
                conn.putheader("Content-Length", str(len(body)))
                conn.putheader("User-Agent", "rpc-dns-proxy/1.0")
                conn.endheaders()
                conn.send(body)
                resp = conn.getresponse()
                data = resp.read()
                self.send_response(resp.status)
                self.send_header("Content-Type", resp.getheader("Content-Type", "application/json"))
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            finally:
                conn.close()

        def do_POST(self):
            try:
                self._relay()
            except Exception as exc:  # surface upstream failures as JSON-RPC errors
                payload = (
                    '{"jsonrpc":"2.0","id":null,"error":{"code":-32000,"message":%r}}'
                    % str(exc)
                ).encode()
                self.send_response(502)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

        def do_GET(self):
            payload = b'{"ok":true}'
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    return Handler


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--listen", type=int, default=8546, help="localhost port to listen on")
    ap.add_argument("--host", required=True, help="upstream hostname, used for SNI and Host")
    ap.add_argument("--ip", required=True, help="real upstream edge IP to dial")
    args = ap.parse_args()

    server = ThreadingHTTPServer(("127.0.0.1", args.listen), make_handler(args.host, args.ip))
    print(f"proxy http://127.0.0.1:{args.listen} -> https://{args.host} ({args.ip})", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
