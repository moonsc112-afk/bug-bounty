#!/usr/bin/env python3
"""Scan Fluid Liquidity positions for interest-free mode.

Usage:
  python scan_liquidity_positions.py --network mainnet --rpc https://ethereum-rpc.publicnode.com

Parses deployments.md, builds protocol/token pairs for the given network,
queries LiquidityResolver.getUserSupply, and reports mode bit 0.
"""
import argparse
import json
import re
import urllib.request

RESOLVER = "0xca13a15de31235a37134b4717021c35a3cf25c60"
SELECTOR = "0xee9e836d"  # getUserSupply(address,address)
LIQUIDITY = "0x52aa899454998be5b000ad077a46bbe360f4e497"


def encode(address: str) -> str:
    return address.lower()[2:].rjust(64, "0")


def rpc_batch(rpc: str, calls: list[dict]) -> list[dict]:
    request = urllib.request.Request(
        rpc,
        data=json.dumps(calls).encode(),
        headers={"content-type": "application/json", "user-agent": "fluid-scan/1.0"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--deployments", required=True)
    parser.add_argument("--network", required=True)
    parser.add_argument("--rpc", required=True)
    args = parser.parse_args()

    text = open(args.deployments, encoding="utf-8", errors="ignore").read()
    sections = re.split(r"\n### ", text)
    pairs: set[tuple[str, str]] = set()
    for section in sections:
        match = re.search(r"\| " + re.escape(args.network) + r" \| (0x[0-9a-fA-F]{40})", section)
        if not match:
            continue
        if LIQUIDITY not in section.lower():
            continue
        protocol = match.group(1)
        tokens = set(
            re.findall(
                r'"(?:supplyToken[01]?|token[01]|borrowToken[01]?)"\s*:\s*"(0x[0-9a-fA-F]{40})"',
                section,
            )
        )
        for token in tokens:
            pairs.add((protocol, token))

    ordered = sorted(pairs)
    calls = [
        {
            "jsonrpc": "2.0",
            "id": index,
            "method": "eth_call",
            "params": [{"to": RESOLVER, "data": SELECTOR + encode(protocol) + encode(token)}, "latest"],
        }
        for index, (protocol, token) in enumerate(ordered)
    ]

    nonzero = []
    for start in range(0, len(calls), 50):
        for result in rpc_batch(args.rpc, calls[start : start + 50]):
            value = result.get("result")
            if isinstance(value, str) and value != "0x":
                packed = int(value, 16)
                if packed > 0:
                    nonzero.append((packed & 1, packed, ordered[result["id"]]))

    interest_free = [item for item in nonzero if item[0] == 0]
    print(json.dumps({
        "network": args.network,
        "pairs": len(ordered),
        "nonzero": len(nonzero),
        "interest_free": len(interest_free),
        "interest_free_positions": [
            {"protocol": protocol, "token": token, "packed": str(packed)}
            for _, packed, (protocol, token) in interest_free
        ],
    }, indent=2))


if __name__ == "__main__":
    main()
