#!/usr/bin/env python3
"""Guard-modifier scan for a Solidity source tree.

Usage:
    python guard_modifier_scan.py <src-root> [out.txt]

Section A: external/public mutating functions with no modifier at all.
Section B: value-verb functions with no role/pause guard (nonReentrant alone
does not gate callers).

Heuristic only. Body-level checks such as LibDiamond.enforceIsContractOwner()
or a manual require(msg.sender == ...) are invisible here; open every flag
before calling it an exposed entry point.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

FUNC_RE = re.compile(r"function\s+(\w+)\s*\(([^)]*)\)\s*([^{;]*)\{")
VIEW_RE = re.compile(r"\b(view|pure)\b")
GUARD_RE = re.compile(
    r"\b(?:only\w+|when\w+|nonReentrant|initializer|reinitializer\s*\(\s*\w+\s*\))"
)
VALUE_RE = re.compile(
    r"(transfer|mint|burn|stake|unstake|claim|withdraw|deposit|allocate|deallocate|"
    r"retire|swap|redeem|lock|unlock|collect|sweep|rescue|repay|borrow|upgrade|pause|"
    r"set\w*|update\w*)",
    re.I,
)


def scan(root: Path) -> list[tuple[str, str, list[str], str]]:
    rows: list[tuple[str, str, list[str], str]] = []
    for path in sorted(root.rglob("*.sol")):
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for match in FUNC_RE.finditer(text):
            name, _args, modifiers = match.groups()
            modifiers = " ".join(modifiers.split())
            if not re.search(r"\b(external|public)\b", modifiers):
                continue
            if VIEW_RE.search(modifiers):
                continue
            rows.append((str(path.relative_to(root)), name, GUARD_RE.findall(modifiers), modifiers))
    return rows


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    root = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    rows = scan(root)
    no_guard = [row for row in rows if not row[2]]
    value_unguarded = [
        row
        for row in rows
        if VALUE_RE.search(row[1])
        and not any(g.startswith(("only", "when")) for g in row[2])
    ]
    lines = [f"TOTAL external/public mutating functions: {len(rows)}", f"A. NO modifier at all: {len(no_guard)}"]
    lines += [f"  {path}:{name}  [{mods}]" for path, name, _guards, mods in no_guard]
    lines += ["", f"B. Value-verb functions with no role/pause guard: {len(value_unguarded)}"]
    lines += [
        f"  {path}:{name}  guards={guards}  [{mods}]"
        for path, name, guards, mods in value_unguarded
    ]
    report = "\n".join(lines)
    print(report)
    if out:
        out.write_text(report + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
