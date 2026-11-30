#!/usr/bin/env python3
"""Extract High-severity candidates from a Code4rena findings report.md."""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

HEADING = re.compile(r"# High Risk Findings \((\d+)\)")
FINDING = re.compile(r"\n## \[\[H-(\d+)\]\s*(.+?)\]\((https?://[^\)]+)\)")
BLOB = re.compile(r"blob/([0-9a-f]{40})/([^\s\)#]+)(?:#L(\d+)(?:-L(\d+))?)?")
SOL = re.compile(r"`?(src/[A-Za-z0-9_./-]+\.sol)")
FUNC = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)\(\)")


def parse(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8", errors="ignore")
    heading = HEADING.search(text)
    if not heading:
        return []
    start = heading.end()
    nxt = re.search(r"\n# ", text[start:])
    section = text[start:start + (nxt.start() if nxt else len(text))]
    matches = list(FINDING.finditer(section))
    rows = []
    for idx, match in enumerate(matches):
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(section)
        body = section[match.end():end]
        links = BLOB.findall(body)
        files = sorted(set(SOL.findall(body)))
        funcs = sorted(set(FUNC.findall(body)))
        commit, file_path, line_start, line_end = (links[0] if links else (None, None, None, None))
        rows.append({
            "id": f"h{match.group(1)}",
            "title": match.group(2).strip(),
            "issue": match.group(3),
            "commit": commit,
            "file": file_path or (files[0] if files else None),
            "line_start": int(line_start) if line_start else None,
            "line_end": int(line_end) if line_end else None,
            "files": files,
            "functions": funcs,
        })
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("report", help="Path to the findings report.md")
    ap.add_argument("--json", action="store_true", help="Accepted for compatibility; output is always JSON")
    args = ap.parse_args()
    print(json.dumps(parse(Path(args.report)), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
