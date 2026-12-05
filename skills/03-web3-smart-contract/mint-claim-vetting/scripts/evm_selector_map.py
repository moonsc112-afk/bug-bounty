#!/usr/bin/env python3
"""Map an unverified EVM contract's interface.

Linear-sweeps PUSH4 selectors out of runtime bytecode, counts the danger
opcodes, and annotates each selector via 4byte.directory.

    python evm_selector_map.py 0xContract [--rpc URL] [--no-lookup]

No third-party deps; Python 3.9+.
"""
import argparse
import json
import sys
import time
import urllib.request

DANGER = {0xF4: "DELEGATECALL", 0xF2: "CALLCODE", 0xFF: "SELFDESTRUCT", 0xF5: "CREATE2"}


def rpc(url, method, params):
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=45) as resp:
        payload = json.load(resp)
    if "error" in payload:
        raise RuntimeError(payload["error"])
    return payload["result"]


def scan(code_hex):
    code = bytes.fromhex(code_hex[2:])
    selectors, ops = {}, {}
    i = 0
    while i < len(code):
        op = code[i]
        if 0x60 <= op <= 0x7F:  # PUSH1..PUSH32
            size = op - 0x5F
            if size == 4 and i + 5 <= len(code):
                sel = code[i + 1:i + 5].hex()
                selectors[sel] = selectors.get(sel, 0) + 1
            i += 1 + size
            continue
        ops[op] = ops.get(op, 0) + 1
        i += 1
    return selectors, ops


def lookup(selector):
    url = "https://www.4byte.directory/api/v1/signatures/?hex_signature=0x" + selector
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.load(resp)
    except Exception:
        return ""
    names = sorted({row["text_signature"] for row in data.get("results", [])})
    return " | ".join(names[:3])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("address")
    ap.add_argument("--rpc", default="https://ethereum-rpc.publicnode.com")
    ap.add_argument("--no-lookup", action="store_true")
    args = ap.parse_args()

    code = rpc(args.rpc, "eth_getCode", [args.address, "latest"])
    if not code or code in ("0x", "0x0"):
        print(f"no bytecode at {args.address}")
        return 1

    selectors, ops = scan(code)
    print(f"address      {args.address}")
    print(f"runtime      {len(code) // 2 - 1} bytes")
    print(f"selectors    {len(selectors)}")
    for opcode, name in DANGER.items():
        print(f"{name:12} {ops.get(opcode, 0)}")
    print("proxy-ish    " + str(ops.get(0xF4, 0) > 0).lower())
    print()

    for sel in sorted(selectors):
        label = "" if args.no_lookup else lookup(sel)
        print(f"0x{sel}  {label}".rstrip())
        if not args.no_lookup:
            time.sleep(0.15)
    return 0


if __name__ == "__main__":
    sys.exit(main())
