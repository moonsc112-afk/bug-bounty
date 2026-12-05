#!/usr/bin/env python3
"""dji_suback_probe.py

Safe MQTT topic-ACL probe for the DJI Romo class of bug.

What it does:
- Connects to a broker with YOUR OWN account credentials.
- Sends exactly one SUBSCRIBE for exactly one topic filter.
- Records the SUBACK return code (0x00/0x01/0x02 granted, 0x80 denied).
- Optionally watches for the first PUBLISH for N seconds, discards the body,
  and records only the byte count. Payload is never written anywhere.
- With --require-publish, a SUBACK grant without an observed PUBLISH becomes
  INCONCLUSIVE. Mosquitto 2.x grants SUBACK even when ACL blocks delivery, so
  delivery is the only reliable proof.
- Disconnects immediately. No enumeration, no publishing, no third-party data.

It is designed to produce the minimum evidence needed to show a missing topic
ACL: the broker granted a subscription to a namespace the account should not
own. That aligns with DSRC announcement-42 (minimum necessary, data no-landing).

Usage (field):
  python dji_suback_probe.py --host broker.example --port 8883 --tls \
      --client-id my-test-client --username my-account --topic 'dji/romo/<serial>/#' \
      --watch 6 --require-publish --out evidence.json --i-confirm-owned-account

Password is read from the MQTT_PASSWORD environment variable, never argv.

Usage (verify the harness without touching DJI):
  python dji_suback_probe.py --self-test
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import socket
import ssl
import struct
import sys
import threading
import time
from dataclasses import dataclass, asdict
from typing import Optional

GRANTED = {0x00, 0x01, 0x02}
DENIED = 0x80


# ---------- MQTT 3.1.1 minimal encoding ----------

def enc_varint(n: int) -> bytes:
    out = bytearray()
    while True:
        b = n % 128
        n //= 128
        if n:
            out.append(b | 0x80)
        else:
            out.append(b)
            return bytes(out)


def lenstr(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack("!H", len(b)) + b


def read_exact(sock: socket.socket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise EOFError("socket closed")
        buf.extend(chunk)
    return bytes(buf)


def read_varint_sock(sock: socket.socket) -> int:
    mult = 1
    val = 0
    while True:
        b = sock.recv(1)
        if not b:
            raise EOFError("socket closed")
        val += (b[0] & 0x7F) * mult
        if not (b[0] & 0x80):
            return val
        mult *= 128
        if mult > 128 ** 3:
            raise ValueError("malformed remaining length")


def read_packet(sock: socket.socket) -> tuple[int, bytes]:
    hdr = sock.recv(1)
    if not hdr:
        raise EOFError("socket closed")
    rl = read_varint_sock(sock)
    body = read_exact(sock, rl)
    return hdr[0], body


def build_connect(client_id: str, username: Optional[str], password: Optional[str], keepalive: int = 30) -> bytes:
    flags = 0x02  # clean session
    payload = lenstr(client_id)
    if username:
        flags |= 0x80
        payload += lenstr(username)
    if password:
        flags |= 0x40
        payload += lenstr(password)
    vh = lenstr("MQTT") + bytes([4, flags]) + struct.pack("!H", keepalive)
    body = vh + payload
    return b"\x10" + enc_varint(len(body)) + body


def build_subscribe(topic: str, packet_id: int = 1, qos: int = 0) -> bytes:
    body = struct.pack("!H", packet_id) + lenstr(topic) + bytes([qos])
    return b"\x82" + enc_varint(len(body)) + body


def build_disconnect() -> bytes:
    return b"\xe0\x00"


# ---------- redaction ----------

def mask_topic(topic: str) -> str:
    parts = topic.split("/")
    out = []
    for p in parts:
        if len(p) >= 5:
            out.append("<id>")
        elif p in ("#", "+"):
            out.append(p)
        else:
            out.append(p)
    return "/".join(out)


def sha256(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:16]


# ---------- probe ----------

@dataclass
class ProbeConfig:
    host: str
    port: int
    tls: bool
    insecure: bool
    client_id: str
    username: Optional[str]
    topic: str
    watch: float
    timeout: float
    out: Optional[str]
    require_publish: bool = False


def run_probe(cfg: ProbeConfig, password: Optional[str] = None) -> dict:
    result: dict = {
        "tool": "dji_suback_probe",
        "ts_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "broker_host": cfg.host,
        "broker_port": cfg.port,
        "tls": cfg.tls,
        "client_id_sha256_16": sha256(cfg.client_id),
        "username_sha256_16": sha256(cfg.username) if cfg.username else None,
        "topic_masked": mask_topic(cfg.topic),
        "topic_sha256_16": sha256(cfg.topic),
        "suback_return_codes": [],
        "verdict": "ERROR",
        "publish_packets_discarded": 0,
        "publish_bytes_discarded": 0,
        "delivery_observed": False,
        "payload_stored": False,
        "notes": [],
    }

    sock = None
    try:
        sock = socket.create_connection((cfg.host, cfg.port), timeout=cfg.timeout)
        if cfg.tls:
            ctx = ssl.create_default_context()
            if cfg.insecure:
                ctx.check_hostname = False
                ctx.verify_mode = ssl.CERT_NONE
                result["notes"].append("TLS verification disabled")
            sock = ctx.wrap_socket(sock, server_hostname=cfg.host)

        sock.settimeout(cfg.timeout)
        sock.sendall(build_connect(cfg.client_id, cfg.username, password))
        ptype, body = read_packet(sock)
        if ptype != 0x20 or len(body) < 2:
            raise RuntimeError(f"expected CONNACK, got type 0x{ptype:02x}")
        if body[1] != 0:
            raise RuntimeError(f"CONNACK refused, code {body[1]}")

        sock.sendall(build_subscribe(cfg.topic))
        deadline = time.time() + cfg.timeout
        got_suback = False
        while time.time() < deadline and not got_suback:
            ptype, body = read_packet(sock)
            if ptype == 0x90 and len(body) >= 3:
                codes = list(body[2:])
                result["suback_return_codes"] = codes
                got_suback = True
            elif ptype == 0xD0:
                continue
            elif ptype & 0xF0 == 0x30:
                # PUBLISH arrived before SUBACK; discard, never store.
                result["publish_packets_discarded"] += 1
                result["publish_bytes_discarded"] += len(body)
                continue
            else:
                result["notes"].append(f"ignored packet type 0x{ptype:02x}")

        if not got_suback:
            result["notes"].append("SUBACK timeout")
            result["verdict"] = "NO_SUBACK"
        elif any(c in GRANTED for c in result["suback_return_codes"]):
            result["verdict"] = "GRANTED"
        elif all(c == DENIED for c in result["suback_return_codes"]):
            result["verdict"] = "DENIED"
        else:
            result["verdict"] = "MIXED"

        # Optional watch: observe whether a PUBLISH is delivered, but discard it.
        if cfg.watch > 0 and result["verdict"] == "GRANTED":
            end = time.time() + cfg.watch
            while time.time() < end:
                try:
                    ptype, body = read_packet(sock)
                except (socket.timeout, TimeoutError):
                    break
                if ptype & 0xF0 == 0x30:
                    result["publish_packets_discarded"] += 1
                    result["publish_bytes_discarded"] += len(body)
                    # Stop after the first PUBLISH. Do not parse the payload.
                    break
                if ptype == 0xD0:
                    continue
                break

        try:
            sock.sendall(build_disconnect())
        except OSError:
            pass
    except Exception as exc:  # noqa: BLE001
        result["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass

    result["payload_stored"] = False
    result["delivery_observed"] = result["publish_packets_discarded"] > 0
    if result["verdict"] == "GRANTED" and cfg.require_publish and not result["delivery_observed"]:
        result["verdict"] = "INCONCLUSIVE"
        result["notes"].append("SUBACK granted but no PUBLISH observed; broker may filter silently")
    if cfg.out:
        with open(cfg.out, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
    return result


# ---------- mock broker for self-test (no DJI contact) ----------

class MockBroker(threading.Thread):
    def __init__(self, allow: bool, leak: bool = False):
        super().__init__(daemon=True)
        self.allow = allow
        self.leak = leak
        self.srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.srv.bind(("127.0.0.1", 0))
        self.srv.listen(1)
        self.port = self.srv.getsockname()[1]
        self.error: Optional[BaseException] = None

    def run(self) -> None:
        try:
            conn, _ = self.srv.accept()
            conn.settimeout(5)
            with conn:
                while True:
                    ptype, body = read_packet(conn)
                    if ptype == 0x10:
                        conn.sendall(b"\x20\x02\x00\x00")
                    elif ptype == 0x82:
                        pid = body[:2]
                        code = b"\x00" if self.allow else b"\x80"
                        payload = pid + code
                        conn.sendall(b"\x90" + enc_varint(len(payload)) + payload)
                        if self.leak:
                            topic = b"dji/romo/CANARY/state"
                            msg = b'{"canary":"SHOULD_NOT_BE_STORED"}'
                            pub = lenstr(topic.decode()) + msg
                            conn.sendall(b"\x30" + enc_varint(len(pub)) + pub)
                    elif ptype == 0xE0:
                        break
                    elif ptype == 0xC0:
                        conn.sendall(b"\xd0\x00")
        except BaseException as exc:  # noqa: BLE001
            self.error = exc
        finally:
            self.srv.close()


def self_test() -> int:
    tmp = os.path.join(os.environ.get("TMPDIR", "."), f"dji_probe_selftest_{os.getpid()}.json")
    cases = [
        ("allow", True, False, False, "GRANTED", False, False),
        ("deny", False, False, False, "DENIED", False, False),
        ("leak", True, True, True, "GRANTED", True, True),
        ("grant_no_delivery", True, False, True, "INCONCLUSIVE", False, False),
    ]
    ok = True
    for name, allow, leak, require_pub, expected, expect_publish, canary_check in cases:
        broker = MockBroker(allow=allow, leak=leak)
        broker.start()
        cfg = ProbeConfig(
            host="127.0.0.1", port=broker.port, tls=False, insecure=False,
            client_id=f"selftest-{name}", username="own-account",
            topic="dji/romo/OWN-SERIAL/state", watch=0.4, timeout=3.0, out=tmp,
            require_publish=require_pub,
        )
        res = run_probe(cfg, password="not-a-real-password")
        broker.join(timeout=3)
        passed = res["verdict"] == expected
        if expect_publish:
            passed = passed and res["publish_packets_discarded"] >= 1 and res["payload_stored"] is False
        if canary_check:
            blob = open(tmp, "r", encoding="utf-8").read()
            passed = passed and "SHOULD_NOT_BE_STORED" not in blob
        print(f"[{name}] verdict={res['verdict']} codes={res['suback_return_codes']} "
              f"discarded={res['publish_packets_discarded']} pass={passed}")
        ok = ok and passed
    try:
        os.remove(tmp)
    except OSError:
        pass
    print("SELFTEST PASS" if ok else "SELFTEST FAIL")
    return 0 if ok else 1


# ---------- CLI ----------

def main() -> int:
    ap = argparse.ArgumentParser(description="Safe MQTT topic-ACL probe (SUBACK pre-screen + delivery check)")
    ap.add_argument("--host")
    ap.add_argument("--port", type=int, default=8883)
    ap.add_argument("--tls", action="store_true")
    ap.add_argument("--insecure", action="store_true", help="skip TLS verification (lab only)")
    ap.add_argument("--client-id", default="suback-probe")
    ap.add_argument("--username", default=None)
    ap.add_argument("--topic", help="exactly one topic filter, e.g. dji/romo/<serial>/#")
    ap.add_argument("--watch", type=float, default=0.0, help="seconds to watch for a first PUBLISH, body discarded")
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--out", default=None)
    ap.add_argument("--require-publish", action="store_true",
                    help="treat SUBACK grant without an observed PUBLISH as INCONCLUSIVE")
    ap.add_argument("--i-confirm-owned-account", action="store_true",
                    help="confirm the account and device are yours")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    if not args.host or not args.topic:
        ap.error("--host and --topic are required")
    if not args.i_confirm_owned_account:
        ap.error("refusing to run without --i-confirm-owned-account")

    password = os.environ.get("MQTT_PASSWORD")
    cfg = ProbeConfig(
        host=args.host, port=args.port, tls=args.tls, insecure=args.insecure,
        client_id=args.client_id, username=args.username, topic=args.topic,
        watch=args.watch, timeout=args.timeout, out=args.out,
        require_publish=args.require_publish,
    )
    res = run_probe(cfg, password=password)
    printable = {k: v for k, v in res.items()}
    print(json.dumps(printable, indent=2))
    if res["verdict"] == "GRANTED":
        return 0
    if res["verdict"] == "DENIED":
        return 2
    if res["verdict"] == "INCONCLUSIVE":
        return 4
    return 3


if __name__ == "__main__":
    sys.exit(main())
