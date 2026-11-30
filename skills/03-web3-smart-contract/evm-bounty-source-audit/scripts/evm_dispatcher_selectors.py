#!/usr/bin/env python3
"""Extract EVM dispatcher selectors from runtime bytecode.

Usage:
  python evm_dispatcher_selectors.py <bytecode-file>
  python evm_dispatcher_selectors.py --hex 0x6000...
  python evm_dispatcher_selectors.py <file> --resolve

The scan records only PUSH4 values immediately followed by EQ, which is the
shape of a Solidity/AOT dispatcher comparison. It deliberately does not treat
every PUSH4 in the body as a public entrypoint: internal calldata construction
(e.g. a contract building a call to token.mint) also contains PUSH4 values.
"""

import argparse
import subprocess
import sys


def read_bytecode(source: str) -> bytes:
    if source.startswith("0x"):
        raw = source[2:]
    else:
        with open(source, encoding="utf-8") as f:
            text = f.read().strip()
        raw = text[2:] if text.startswith("0x") else text
    if len(raw) % 2:
        raw = raw[:-1]
    return bytes.fromhex(raw)


def dispatcher_selectors(bytecode: bytes) -> list[str]:
    found: list[str] = []
    i = 0
    while i < len(bytecode):
        op = bytecode[i]
        if 0x60 <= op <= 0x7f:
            size = op - 0x5f
            data = bytecode[i + 1 : i + 1 + size]
            nxt = i + 1 + size
            if size == 4 and nxt < len(bytecode) and bytecode[nxt] == 0x14:
                sel = "0x" + data.hex()
                if sel not in found:
                    found.append(sel)
            i = nxt
        else:
            i += 1
    return found


def resolve(selector: str) -> str:
    try:
        out = subprocess.check_output(
            ["cast", "4byte", selector], text=True, stderr=subprocess.DEVNULL
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return ""
    return out.splitlines()[0] if out else ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("source", nargs="?", help="file containing hex bytecode")
    ap.add_argument("--hex", help="hex bytecode string")
    ap.add_argument("--resolve", action="store_true", help="ask cast 4byte for names")
    args = ap.parse_args()
    if not args.source and not args.hex:
        ap.error("pass a bytecode file or --hex")
    bytecode = read_bytecode(args.hex or args.source)
    selectors = dispatcher_selectors(bytecode)
    for sel in selectors:
        name = resolve(sel) if args.resolve else ""
        print(f"{sel}\t{name}" if name else sel)
    print(f"# {len(selectors)} dispatcher selectors from {len(bytecode)} bytes", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
