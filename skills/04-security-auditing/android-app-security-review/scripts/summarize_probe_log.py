#!/usr/bin/env python3
"""Summarize probe.log from webview_bridge_probe.py.

Usage:
    python summarize_probe_log.py probe.log
    python summarize_probe_log.py probe.log --json summary.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def load(path: Path) -> list[dict]:
    records = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return records


def summarize(records: list[dict]) -> dict:
    gets = [r for r in records if r.get("method") == "GET"]
    collects = [r for r in records if r.get("method") == "POST" and r.get("path") == "/collect"]

    bridges = {}
    discovered = []
    for record in collects:
        body = record.get("body") or {}
        if not isinstance(body, dict):
            continue
        if not discovered and isinstance(body.get("discovered"), list):
            discovered = body["discovered"]
        for name, entry in (body.get("bridges") or {}).items():
            if isinstance(entry, dict) and entry.get("type") in ("object", "function"):
                bridges[name] = entry

    return {
        "getCount": len(gets),
        "collectCount": len(collects),
        "urls": [g.get("path") for g in gets],
        "bridges": bridges,
        "discovered": discovered,
        "lastCollect": collects[-1] if collects else None,
    }


def render(summary: dict) -> str:
    lines = [
        "# Probe Summary",
        "",
        f"- GET requests: {summary['getCount']}",
        f"- POST /collect: {summary['collectCount']}",
        "",
        "## URLs",
        "",
    ]
    for url in summary["urls"]:
        lines.append(f"- `{url}`")
    if not summary["urls"]:
        lines.append("No GET requests. The URL did not load in the tested state.")
    lines.append("")

    lines.append("## Bridges")
    lines.append("")
    if not summary["bridges"]:
        lines.append("No bridge object or function detected in POST /collect.")
    else:
        lines.append("| Bridge | Type | Functions | Read-only candidates | Write candidates |")
        lines.append("|---|---|---:|---|---|")
        for name, entry in sorted(summary["bridges"].items()):
            funcs = entry.get("functions") or []
            read = ", ".join(entry.get("readOnlyCandidates") or [])
            write = ", ".join(entry.get("writeCandidates") or [])
            lines.append(f"| `{name}` | `{entry.get('type')}` | {len(funcs)} | `{read}` | `{write}` |")
    lines.append("")

    if summary["discovered"]:
        lines.append("## Discovered window names")
        lines.append("")
        for name in summary["discovered"]:
            lines.append(f"- `{name}`")
        lines.append("")

    last = summary.get("lastCollect")
    if last:
        body = last.get("body", {})
        lines.append("## Last collect")
        lines.append("")
        lines.append(f"- URL: `{body.get('url', '')}`")
        lines.append(f"- UA: `{body.get('ua', '')}`")
        lines.append("")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Summarize webview_bridge_probe probe.log")
    parser.add_argument("log", help="Path to probe.log")
    parser.add_argument("--json", help="Write JSON summary")
    args = parser.parse_args()

    path = Path(args.log)
    if not path.exists():
        raise SystemExit(f"Log not found: {path}")

    summary = summarize(load(path))
    print(render(summary))
    if args.json:
        Path(args.json).write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
