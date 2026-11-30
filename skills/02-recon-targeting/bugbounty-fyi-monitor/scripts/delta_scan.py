#!/usr/bin/env python3
"""Inventory contract-facing programs from a bugbounty.fyi watchlist.

One JSON line per program: repos (pushed_at, audit paths), in-scope addresses,
EIP-1967 implementation slots, implementation verification dates, audit links.
Reruns skip slugs already in --out, so a long scan can be resumed.

Example:
  python delta_scan.py --watchlist watchlist.json --out delta_scan.jsonl \
      --min-reward 100000 --platforms Immunefi,Cantina,Sherlock,HackenProof
"""

import argparse
import json
import os
import re
import subprocess
import time
import urllib.request

import requests

SLOT = "0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120"}


def usd(s):
    m = re.search(r"\$([0-9.,]+)([kKmM]?)", s or "")
    if not m:
        return 0
    v = float(m.group(1).replace(",", ""))
    suf = m.group(2).lower()
    return v * (1e3 if suf == "k" else 1e6 if suf == "m" else 1)


def gh_headers():
    h = {"Accept": "application/vnd.github+json", "User-Agent": "delta-scan"}
    try:
        h["Authorization"] = "Bearer " + subprocess.check_output(
            ["gh", "auth", "token"], text=True, timeout=15
        ).strip()
    except Exception:
        pass
    return h


def fetch(url, timeout=30):
    for delay in (0, 3):
        try:
            r = requests.get(url, headers=HEADERS, timeout=timeout + delay)
            if r.status_code == 200:
                return r.text
        except Exception:
            pass
        time.sleep(delay)
    return ""


def repo_info(repo, gh):
    try:
        d = requests.get(f"https://api.github.com/repos/{repo}", headers=gh, timeout=25).json()
        if not isinstance(d, dict) or d.get("message"):
            return {"repo": repo, "error": True}
        branch = d.get("default_branch") or "main"
        out = {"repo": repo, "pushed_at": (d.get("pushed_at") or "")[:10]}
        t = requests.get(
            f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1", headers=gh, timeout=30
        ).json()
        paths = [x.get("path", "") for x in (t.get("tree") or [])]
        out["audit_paths"] = [p for p in paths if re.search(r"audit|security", p, re.I)][:6]
        return out
    except Exception:
        return {"repo": repo, "error": True}


def addr_info(addrs, rpc, explorer):
    if not addrs:
        return []
    payload = []
    for i, a in enumerate(addrs):
        payload.append({"jsonrpc": "2.0", "id": f"c{i}", "method": "eth_getCode", "params": [a, "latest"]})
        payload.append({"jsonrpc": "2.0", "id": f"s{i}", "method": "eth_getStorageAt", "params": [a, SLOT, "latest"]})
    try:
        by = {x["id"]: x.get("result") for x in requests.post(rpc, json=payload, timeout=40).json()}
    except Exception:
        return [{"addr": a, "error": True} for a in addrs]
    out = []
    for i, a in enumerate(addrs):
        slot = by.get(f"s{i}") or "0x0"
        impl = "0x" + slot[-40:] if slot not in ("0x0", "0x", None) else None
        rec = {"addr": a, "impl": impl}
        if impl:
            try:
                d = requests.get(f"{explorer}/api/v2/smart-contracts/{impl}", headers=HEADERS, timeout=25).json()
                rec["impl_name"] = d.get("name")
                rec["impl_verified"] = (d.get("verified_at") or "")[:10]
            except Exception:
                pass
        out.append(rec)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--watchlist", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-reward", type=int, default=0)
    ap.add_argument("--platforms", default="", help="comma separated; empty means all")
    ap.add_argument("--max-repos", type=int, default=4)
    ap.add_argument("--max-addrs", type=int, default=6)
    ap.add_argument("--rpc", default="https://ethereum-rpc.publicnode.com")
    ap.add_argument("--explorer", default="https://eth.blockscout.com")
    args = ap.parse_args()

    wl = json.load(open(args.watchlist, encoding="utf-8"))
    items = list(wl.values()) if isinstance(wl, dict) else wl
    platforms = {p.strip() for p in args.platforms.split(",") if p.strip()}
    targets = [
        x for x in items
        if (not platforms or x.get("platform") in platforms) and usd(x.get("reward")) >= args.min_reward
    ]
    targets.sort(key=lambda x: usd(x.get("reward")), reverse=True)

    done = set()
    if os.path.exists(args.out):
        for line in open(args.out, encoding="utf-8"):
            try:
                done.add(json.loads(line).get("slug"))
            except Exception:
                pass
    gh = gh_headers()
    print(f"{len(targets)} targets, {len(done)} already done", flush=True)

    for n, t in enumerate(targets, 1):
        slug = t.get("url_slug")
        if not slug or slug in done:
            continue
        html = fetch(f"https://bugbounty.fyi/programs/{slug}")
        repos, addrs, audit_links = [], [], []
        if html:
            repos = sorted(set(re.findall(
                r"https?://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+)", html
            )))[:args.max_repos]
            for a in re.findall(r"0x[a-fA-F0-9]{40}", html):
                if a not in addrs:
                    addrs.append(a)
            addrs = addrs[:args.max_addrs]
            audit_links = sorted(set(re.findall(
                r"https?://[^\"'<>\s]+audit[^\"'<>\s]*", html, re.I
            )))[:5]
        rec = {
            "slug": slug, "name": t.get("name"), "platform": t.get("platform"),
            "reward": t.get("reward"), "repos": [repo_info(r, gh) for r in repos],
            "addrs": addr_info(addrs, args.rpc, args.explorer), "audit_links": audit_links,
        }
        with open(args.out, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{n}/{len(targets)} {slug} repos={len(repos)} addrs={len(addrs)}", flush=True)


if __name__ == "__main__":
    main()
