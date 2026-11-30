#!/usr/bin/env python3
"""Walk a mempool.space-compatible chain and audit protocol payout transactions.

Two modes:
  default   flag transactions with at least --min-payees distinct recipients
  --tally   group tag-prefixed operations and show recipient-count distribution

The tag is plain text pushed in an OP_RETURN, for example FIP-101:claim_reward.
Decode the push bytes before matching; do not search for a lowercase project name
and do not assume an ordinals envelope.

Examples:
  python scan_protocol_payouts.py --tag-prefix FIP-101 --blocks 300 --tally
  python scan_protocol_payouts.py --tag-prefix FIP-101 --sender bc1... --out hits.jsonl
  python scan_protocol_payouts.py --tag-prefix FIP-101 --from-height 100 --to-height 200

Stdlib only. Exits 0 with no hits: absence is a valid result, but validate the tag
against a known-positive transaction before believing it.
"""

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict

DEFAULT_BASE = "https://mempool.fractalbitcoin.io"
UA = {"User-Agent": "protocol-payout-scan/1.0", "Accept": "application/json"}


def get_text(url, timeout=45, retries=3):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", "ignore").strip()
        except (urllib.error.URLError, TimeoutError) as exc:
            last = exc
            time.sleep(0.5 * (attempt + 1))
    raise RuntimeError(f"GET {url} failed: {last}")


def get_json(url, timeout=45, retries=3):
    return json.loads(get_text(url, timeout, retries))


def push_payload_hex(asm):
    parts = []
    for token in (asm or "").split():
        token = token.lower()
        if token.startswith("op_"):
            continue
        if len(token) % 2 == 0 and all(c in "0123456789abcdef" for c in token):
            parts.append(token)
    return "".join(parts)


def decoded_tags(vout):
    stype = vout.get("scriptpubkey_type") or ""
    if "op_return" not in stype and stype != "nulldata":
        return []
    payload = push_payload_hex(vout.get("scriptpubkey_asm"))
    if not payload:
        return []
    try:
        return [bytes.fromhex(payload).decode("utf-8", "replace")]
    except ValueError:
        return []


def recipients_of(tx):
    inputs = {
        (v.get("prevout") or {}).get("scriptpubkey_address")
        for v in (tx.get("vin") or [])
    }
    inputs.discard(None)
    payees = {
        v.get("scriptpubkey_address")
        for v in (tx.get("vout") or [])
        if v.get("scriptpubkey_address")
    }
    payees -= inputs
    return sorted(payees), inputs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=DEFAULT_BASE)
    ap.add_argument("--tag-prefix", required=True, help="plain-text OP_RETURN tag, e.g. FIP-101")
    ap.add_argument("--blocks", type=int, default=300)
    ap.add_argument("--from-height", type=int)
    ap.add_argument("--to-height", type=int)
    ap.add_argument("--sender", help="also flag batched payments spending from this address")
    ap.add_argument("--min-payees", type=int, default=2)
    ap.add_argument("--tally", action="store_true", help="group operations instead of listing hits")
    ap.add_argument("--out", help="write JSON lines here")
    args = ap.parse_args()

    tip = int(get_json(f"{args.base}/api/blocks/tip/height"))
    start = args.from_height if args.from_height is not None else max(0, tip - args.blocks)
    end = args.to_height if args.to_height is not None else tip
    if end < start:
        ap.error("to-height must be >= from-height")

    ops = Counter()
    distribution = defaultdict(Counter)
    hits = []
    scanned_blocks = 0
    tagged_txs = 0

    print(f"scanning {start}..{end} on {args.base} tag={args.tag_prefix}", file=sys.stderr)
    for height in range(start, end + 1):
        try:
            block_hash = get_text(f"{args.base}/api/block-height/{height}")
            txs = get_json(f"{args.base}/api/block/{block_hash}/txs/0")
        except (RuntimeError, ValueError) as exc:
            print(f"skip height {height}: {exc}", file=sys.stderr)
            continue
        scanned_blocks += 1
        for tx in txs:
            tags = []
            for vout in tx.get("vout") or []:
                for decoded in decoded_tags(vout):
                    if decoded.startswith(args.tag_prefix):
                        tags.append(decoded)
            if not tags:
                continue
            tagged_txs += 1
            payees, inputs = recipients_of(tx)
            from_sender = bool(args.sender and args.sender in inputs)
            for tag in tags:
                op = ":".join(tag.split(":")[:2])
                ops[op] += 1
                distribution[op][len(payees)] += 1
            if len(payees) >= args.min_payees:
                hits.append({
                    "height": height,
                    "txid": tx["txid"],
                    "tags": tags,
                    "recipients": payees,
                    "recipient_count": len(payees),
                    "inputs": sorted(inputs)[:8],
                    "from_watched_sender": from_sender,
                })
        if height % 100 == 0:
            print(f"  ... {height} tagged={tagged_txs}", file=sys.stderr)

    print(f"\nblocks scanned : {scanned_blocks}")
    print(f"tagged txs     : {tagged_txs}")
    if args.tally:
        for op, count in ops.most_common():
            dist = dict(sorted(distribution[op].items()))
            print(f"  {op:36s} txs={count:6d} recipient_dist={dist}")
    print(f"multi-recipient hits: {len(hits)}")
    for hit in hits[:20]:
        print(f"  h={hit['height']} {hit['txid'][:16]} recipients={hit['recipient_count']} "
              f"tags={hit['tags'][:1]}")

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            for hit in hits:
                fh.write(json.dumps(hit) + "\n")
        print(f"written: {args.out}")


if __name__ == "__main__":
    main()
