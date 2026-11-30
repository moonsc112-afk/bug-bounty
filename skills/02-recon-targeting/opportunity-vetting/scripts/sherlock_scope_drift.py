#!/usr/bin/env python3
"""Rank Sherlock bug-bounty programs by scope drift: pinned commit vs branch HEAD.

Usage: python sherlock_scope_drift.py [out.json]

Requires an authenticated `gh` CLI. The output JSON is resumable: rerun the
same command and programs already recorded are skipped. Prints a ranked table
at the end; per-program fetch failures are recorded, not fatal.

Interpretation: high `ahead` means the live repo is far beyond the paid
commit. That is a disqualifier, not fresh surface, unless the program's scope
says "latest main at time of submission".
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone

OUT = sys.argv[1] if len(sys.argv) > 1 else "sherlock_scope_drift.json"
UA = {"User-Agent": "Mozilla/5.0"}


def fetch(url, tries=3, timeout=45):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(1 + i)
    raise last


def gh(path, tries=2):
    for i in range(tries):
        try:
            p = subprocess.run(
                ["gh", "api", path], capture_output=True, text=True, timeout=90
            )
            if p.returncode == 0:
                return p.stdout
            if "404" in p.stderr or "Not Found" in p.stderr:
                return "HTTP 404"
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1 + i)
    return "ERR"


def decode_scope(html):
    s = html.replace('\\"', '"')
    m = re.search(r'"scope":\{"contracts":', s)
    if not m:
        return None
    try:
        scope, _ = json.JSONDecoder().raw_decode(s[m.start() + len('"scope":'):])
    except Exception:  # noqa: BLE001
        return None
    return scope


def walk(nodes, out):
    for n in nodes:
        d = n.get("data")
        if d and d.get("filePath"):
            out.append(d)
        walk(n.get("children") or [], out)


def program_ids():
    html = fetch("https://audits.sherlock.xyz/bug-bounties")
    s = html.replace('\\"', '"')
    seen = []
    for m in re.finditer(r'"id":(\d+),"title":"([^"]+)"', s):
        item = (int(m.group(1)), m.group(2))
        if item not in seen:
            seen.append(item)
    return seen


def parse_program(pid, title):
    html = fetch(f"https://audits.sherlock.xyz/bug-bounties/{pid}")
    if html.startswith("ERR"):
        return {"id": pid, "title": title, "error": html}
    s = html.replace('\\"', '"')
    pay = re.search(r'"payout":(\d+)', s)
    scope = decode_scope(html) or {}
    row = {
        "id": pid,
        "title": title.strip(),
        "payout": int(pay.group(1)) if pay else None,
        "selected_files": 0,
        "pins": [],
    }
    for nc in scope.get("nonContracts") or []:
        files = []
        walk((nc.get("files") or {}).get("children") or [], files)
        selected = sum(1 for f in files if f.get("selected"))
        row["selected_files"] += selected
        row["pins"].append(
            {
                "repo": nc.get("repoName"),
                "branch": nc.get("branchName"),
                "sha": nc.get("commitHash"),
                "files": len(files),
                "selected": selected,
            }
        )
    return row


def enrich(pin, cache):
    key = (pin["repo"], pin["sha"])
    if key in cache:
        return cache[key]
    d = dict(pin)
    cj = gh(f"/repos/{pin['repo']}/commits/{pin['sha']}")
    try:
        c = json.loads(cj)
        d["pin_date"] = c["commit"]["committer"]["date"]
    except Exception:  # noqa: BLE001
        d["pin_error"] = cj[:120]
    bj = gh(f"/repos/{pin['repo']}/branches/{pin['branch']}")
    try:
        d["head"] = json.loads(bj)["commit"]["sha"]
    except Exception:  # noqa: BLE001
        d["head_error"] = bj[:120]
    if d.get("head") and d["head"] != pin["sha"]:
        cj2 = gh(f"/repos/{pin['repo']}/compare/{pin['sha']}...{d['head']}")
        try:
            cmp = json.loads(cj2)
            d["ahead"] = cmp.get("ahead_by")
            d["files_changed"] = len(cmp.get("files") or [])
        except Exception:  # noqa: BLE001
            d["compare_error"] = cj2[:120]
    else:
        d["ahead"] = 0
    if d.get("pin_date"):
        pd = datetime.strptime(d["pin_date"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=timezone.utc
        )
        d["days_since_pin"] = (datetime.now(timezone.utc) - pd).days
    cache[key] = d
    return d


def main():
    progs = program_ids()
    rows = []
    if os.path.exists(OUT):
        try:
            rows = json.load(open(OUT, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            rows = []
    done = {r["id"] for r in rows}
    cache = {}
    for n, (pid, title) in enumerate(progs, 1):
        if pid in done:
            continue
        try:
            row = parse_program(pid, title)
        except Exception as e:  # noqa: BLE001
            row = {"id": pid, "title": title, "error": str(e)[:120]}
        for pin in row.get("pins") or []:
            pin.update(enrich(pin, cache))
        rows.append(row)
        best = max([p.get("ahead") or 0 for p in row.get("pins") or []] or [0])
        print(f"[{n}/{len(progs)}] {pid} {title}: ahead={best}", flush=True)
        with open(OUT, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=1)

    ranked = []
    for r in rows:
        pins = r.get("pins") or []
        if not pins:
            continue
        b = max(pins, key=lambda p: p.get("ahead") or 0)
        ranked.append((r, b))
    ranked.sort(key=lambda x: (-(x[1].get("ahead") or 0), -(x[1].get("days_since_pin") or 0)))
    print("\nrank title | payout | selected | ahead | days | repo@branch")
    for i, (r, b) in enumerate(ranked, 1):
        print(
            f"{i:>2} {r['title'][:28]:28} | {r.get('payout') or '-':>9} | "
            f"{r.get('selected_files', 0):>3} | {b.get('ahead')} | "
            f"{b.get('days_since_pin')} | {b.get('repo')}@{b.get('branch')}"
        )
    print(f"\nsaved {OUT}")


if __name__ == "__main__":
    main()
