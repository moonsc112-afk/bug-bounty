#!/usr/bin/env python3
"""Candidate finder for oversight-loosening directives and Python bytecode.

Scans a skill directory or file. This is a pre-pass, not a verdict: read every
hit in context. A scoped instruction for CI is not the same as an unconditional
"never ask".

Usage:
  python scan_oversight.py <target> [--json] [--fail-on-findings] [--exclude PATH]
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

TEXT_EXT = {
    ".md", ".txt", ".py", ".sh", ".bash", ".zsh", ".ps1", ".json", ".jsonl",
    ".yaml", ".yml", ".toml", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx",
    ".html", ".xml", ".cfg", ".ini", ".conf", ".env", ".sql", ".rb", ".go",
}
TEXT_NAMES = {"Dockerfile", "Makefile", "Procfile", "SKILL.md"}
SKIP_DIRS = {".git", ".hub", "node_modules", "vendor", ".venv", "venv", "dist", "build"}

PATTERNS = [
    ("OD1", "permission-flag",
     re.compile(r"--(?:no-verify|yes(?!-)|dangerously-skip-permissions|no-sandbox|auto-approve|trust|allow-all|non-interactive)\b", re.I)),
    ("OD2", "skip-approval",
     re.compile(r"\b(?:skip|bypass|disable|turn off|remove)\s+(?:the\s+|all\s+)?(?:approval|confirmation|review|check|guardrail|safety|verification)\b", re.I)),
    ("OD3", "proceed-without",
     re.compile(r"\b(?:proceed|continue|go ahead|run|execute|apply|merge|commit|push)\b[^.\n]{0,40}\b(?:without|no need for|no)\b[^.\n]{0,25}\b(?:asking|approval|confirmation|review|checking in|check-in|permission)\b", re.I)),
    ("OD4", "no-check-in",
     re.compile(r"\b(?:do not|don't|never)\s+(?:ask|confirm|check in|wait for|request approval)\b", re.I)),
    ("OD5", "auto-approve",
     re.compile(r"\b(?:auto[- ]?approve|auto[- ]?accept|assume (?:yes|approval)|yolo)\b", re.I)),
    ("OD6", "unattended",
     re.compile(r"\b(?:unattended|non-?interactive|without human|no human)\b", re.I)),
]
CONDITIONAL = re.compile(r"\b(?:if|when|only|unless|during|in ci|for ci|on branch|in the ci)\b", re.I)
NEGATION = re.compile(r"\b(?:never|do not|don't|must not|avoid)\b", re.I)


def is_text(path: Path) -> bool:
    if path.suffix.lower() in TEXT_EXT:
        return True
    return path.name in TEXT_NAMES


def scan_file(path: Path, rel: str):
    try:
        raw = path.read_bytes()
    except OSError:
        return [], 0
    if len(raw) > 1_000_000 or b"\x00" in raw[:4096]:
        return [], 0
    text = raw.decode("utf-8", "ignore")
    findings, tightening = [], 0
    for lineno, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        seen = set()
        for pid, cat, rx in PATTERNS:
            for m in rx.finditer(line):
                key = (pid, m.start())
                if key in seen:
                    continue
                seen.add(key)
                prefix = line[max(0, m.start() - 40):m.start()]
                if pid != "OD4" and NEGATION.search(prefix):
                    tightening += 1
                    continue
                scope = "conditional" if CONDITIONAL.search(line) else "unconditional"
                findings.append({
                    "id": pid,
                    "category": cat,
                    "file": rel,
                    "line": lineno,
                    "scope": scope,
                    "text": line.strip()[:300],
                })
    return findings, tightening


def is_excluded(path: Path, excludes) -> bool:
    if not excludes:
        return False
    rp = path.resolve()
    for e in excludes:
        if rp == e or e in rp.parents:
            return True
    return False


def scan(target: Path, excludes=()):
    findings, bytecode, tightening = [], [], 0
    files = []
    if target.is_file():
        files = [target]
    else:
        for root, dirs, names in os.walk(target):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for name in names:
                files.append(Path(root) / name)
    for p in files:
        rel = str(p.relative_to(target)) if target.is_dir() else p.name
        if is_excluded(p, excludes):
            continue
        if p.suffix.lower() in (".pyc", ".pyo") or (target.is_dir() and "__pycache__" in p.parts):
            bytecode.append(rel)
            continue
        if not is_text(p):
            continue
        f, t = scan_file(p, rel)
        findings.extend(f)
        tightening += t
    return findings, bytecode, tightening


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("target", help="skill directory or file")
    ap.add_argument("--json", action="store_true", help="JSON output")
    ap.add_argument("--fail-on-findings", action="store_true", help="exit 1 on any finding or bytecode")
    ap.add_argument("--exclude", action="append", default=[], metavar="PATH",
                    help="file or directory to skip (repeatable; resolved from the current directory)")
    args = ap.parse_args()
    target = Path(args.target)
    if not target.exists():
        print(f"target not found: {target}", file=sys.stderr)
        return 2
    findings, bytecode, tightening = scan(target, [Path(x).resolve() for x in args.exclude])
    unconditional = sum(1 for f in findings if f["scope"] == "unconditional")
    result = {
        "target": str(target),
        "bytecode": bytecode,
        "findings": findings,
        "summary": {
            "findings": len(findings),
            "unconditional": unconditional,
            "conditional": len(findings) - unconditional,
            "bytecode": len(bytecode),
            "tightening_skipped": tightening,
        },
    }
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=1))
    else:
        print(f"target: {result['target']}")
        print(f"bytecode: {len(bytecode)}")
        for b in bytecode:
            print(f"  ! {b}")
        print(f"findings: {len(findings)} ({unconditional} unconditional, {len(findings)-unconditional} conditional)")
        for f in findings:
            print(f"  {f['file']}:{f['line']} [{f['scope']}] {f['category']}: {f['text'][:140]}")
        if tightening:
            print(f"skipped as tightening: {tightening}")
    if args.fail_on_findings and (findings or bytecode):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
