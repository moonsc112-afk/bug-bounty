#!/usr/bin/env python3
"""Score a scanner's JSON report: signal ratio, duplicates, evidence quality.

Reads a report from any tool that emits a JSON list of findings and answers the
three questions a tool verdict needs:

  1. How much of the output is bulk noise (header/misconfig posture)?
  2. How many findings are duplicates of the same bug?
  3. Do findings carry a raw request/response, or only an evidence string?

Usage:
  python score_scan_report.py reports/scan.json
  python score_scan_report.py "reports/*.json" --noise "Security Misconfiguration,Missing Header"
  python score_scan_report.py out.jsonl --jsonl
"""
import argparse
import collections
import glob
import json
import os
import sys

FINDING_KEYS = ("vulnerabilities", "findings", "results", "issues", "alerts", "data")
REQ_KEYS = ("request", "request_raw", "raw_request", "http_request", "request_headers")
RESP_KEYS = ("response", "response_raw", "raw_response", "http_response")


def load(path, jsonl):
    with open(path, encoding="utf-8", errors="replace") as f:
        if jsonl:
            return [json.loads(line) for line in f if line.strip()]
        return json.load(f)


def findings_of(doc):
    if isinstance(doc, list):
        return doc
    if not isinstance(doc, dict):
        return []
    for key in FINDING_KEYS:
        val = doc.get(key)
        if isinstance(val, list):
            return val
        if isinstance(val, dict):
            for k2 in FINDING_KEYS:
                if isinstance(val.get(k2), list):
                    return val[k2]
    return []


def main():
    ap = argparse.ArgumentParser(description="Score a scanner JSON/JSONL report")
    ap.add_argument("report", help="path or glob")
    ap.add_argument("--jsonl", action="store_true")
    ap.add_argument("--noise", default="Security Misconfiguration,Missing Header",
                    help="comma-separated type substrings counted as posture noise")
    ap.add_argument("--type-field", default="type")
    ap.add_argument("--severity-field", default="severity")
    ap.add_argument("--url-field", default="url")
    ap.add_argument("--param-field", default="parameter")
    ap.add_argument("--top", type=int, default=15)
    args = ap.parse_args()

    paths = sorted(glob.glob(args.report))
    if not paths:
        print(f"no report matched: {args.report}", file=sys.stderr)
        return 2
    path = paths[-1]
    if len(paths) > 1:
        print(f"# {len(paths)} reports matched, scoring newest: {path}")

    vs = findings_of(load(path, args.jsonl))
    if not vs:
        print("no findings list found (looked for: " + ", ".join(FINDING_KEYS) + ")", file=sys.stderr)
        return 2

    noise_needles = [n.strip().lower() for n in args.noise.split(",") if n.strip()]
    sev = collections.Counter(str(v.get(args.severity_field, "unknown")).lower() for v in vs)
    typ = collections.Counter(str(v.get(args.type_field, "unknown")) for v in vs)
    noise = [v for v in vs if any(n in str(v.get(args.type_field, "")).lower() for n in noise_needles)]
    signal = [v for v in vs if v not in noise]
    groups = collections.Counter(
        (str(v.get(args.type_field, "")), str(v.get(args.url_field, "")), str(v.get(args.param_field, "")))
        for v in signal
    )
    dup_groups = {k: n for k, n in groups.items() if n > 1}
    dup_extra = sum(n - 1 for n in dup_groups.values())
    same_endpoint = collections.Counter(
        (str(v.get(args.url_field, "")), str(v.get(args.param_field, ""))) for v in signal
    )
    overlap_extra = sum(n - 1 for n in same_endpoint.values() if n > 1)
    with_raw = sum(
        1 for v in vs
        if any(v.get(k) for k in REQ_KEYS) and any(v.get(k) for k in RESP_KEYS)
    )

    print(f"report: {path}")
    print(f"findings: {len(vs)}")
    print("by severity: " + ", ".join(f"{k}={n}" for k, n in sev.most_common()))
    print(f"noise: {len(noise)}/{len(vs)} ({(100 * len(noise) / len(vs)):.0f}%), signal: {len(signal)}")
    if signal:
        print(f"duplicate findings after noise filter: {dup_extra} extra in {len(dup_groups)} group(s)")
        for (t, u, p), n in sorted(dup_groups.items(), key=lambda kv: -kv[1])[:5]:
            print(f"  x{n}  {t}  {u}  param={p}")
        if overlap_extra:
            print(f"same url+param reported under different types: {overlap_extra} extra "
                  f"(one bug split across type labels)")
    print(f"findings with raw request AND response: {with_raw}/{len(vs)}")
    print("top types:")
    for t, n in typ.most_common(args.top):
        print(f"  {n:>4}  {t}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
