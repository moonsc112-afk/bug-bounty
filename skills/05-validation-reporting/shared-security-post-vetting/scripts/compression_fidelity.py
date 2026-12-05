#!/usr/bin/env python3
"""Measure whether a command-output compressor preserves results.

Reports bytes, lines, estimated tokens, match coverage, truncated lines,
exit-code fidelity, and optional bypass equality. Exit 2 with --gate when a
result is lost.
"""
import argparse
import json
import os
import re
import subprocess
import sys


def pick_shell(explicit):
    if explicit:
        return explicit
    if os.name != "nt":
        return "bash"
    for cand in (r"C:/Program Files/Git/bin/bash.exe", r"C:/Program Files/Git/usr/bin/bash.exe"):
        if os.path.exists(cand):
            return cand
    return "bash"


def run_cmd(command, cwd, use_bash, timeout, shell):
    argv = [shell, "-c", command] if use_bash else command
    try:
        p = subprocess.run(argv, cwd=cwd, capture_output=True, text=True,
                           timeout=timeout, errors="replace")
        out = p.stdout or ""
        err = p.stderr or ""
        return {
            "exit": p.returncode,
            "stdout": out,
            "stderr": err,
            "bytes": len((out + err).encode("utf-8")),
            "lines": len(out.splitlines()),
        }
    except subprocess.TimeoutExpired:
        return {"exit": None, "stdout": "", "stderr": "timeout", "bytes": 0, "lines": 0}
    except FileNotFoundError as exc:
        return {"exit": None, "stdout": "", "stderr": str(exc), "bytes": 0, "lines": 0}


def match_keys(text, pattern):
    if not pattern:
        return None
    rx = re.compile(pattern, re.M)
    keys = set()
    for m in rx.finditer(text):
        keys.add(tuple(g if g is not None else "" for g in m.groups()) or (m.group(0),))
    return keys


def stats(res):
    return {
        "exit": res["exit"],
        "bytes": res["bytes"],
        "lines": res["lines"],
        "tokens_est": round(res["bytes"] / 4),
        "stderr_head": (res["stderr"] or "").strip()[:200],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--raw", required=True, help="baseline command")
    ap.add_argument("--compressed", required=True, help="command through the compressor")
    ap.add_argument("--bypass", default=None, help="compressor's raw-output escape hatch")
    ap.add_argument("--cwd", default=None)
    ap.add_argument("--pattern", default=None, help=r"regex whose groups are the result keys, e.g. ^(\./[^:]+):(\d+):")
    ap.add_argument("--marker", default="...", help="line suffix that flags truncation (empty disables)")
    ap.add_argument("--timeout", type=int, default=180)
    ap.add_argument("--bash", action="store_true", help="run through bash -c (default on Windows)")
    ap.add_argument("--shell", default=None, help="bash to use; on Windows defaults to Git Bash, not WSL bash")
    ap.add_argument("--json", default=None, help="write the full result to this file")
    ap.add_argument("--gate", action="store_true", help="exit 2 on lost results")
    args = ap.parse_args()

    use_bash = args.bash or os.name == "nt"
    args.shell_path = pick_shell(args.shell)
    print(f"shell      : {args.shell_path}")
    raw = run_cmd(args.raw, args.cwd, use_bash, args.timeout, args.shell_path)
    comp = run_cmd(args.compressed, args.cwd, use_bash, args.timeout, args.shell_path)
    bypass = run_cmd(args.bypass, args.cwd, use_bash, args.timeout, args.shell_path) if args.bypass else None

    raw_keys = match_keys(raw["stdout"], args.pattern)
    comp_keys = match_keys(comp["stdout"], args.pattern)
    coverage = None
    missing = []
    extra = []
    if raw_keys is not None and comp_keys is not None:
        coverage = round(len(raw_keys & comp_keys) / len(raw_keys), 4) if raw_keys else 1.0
        missing = sorted(raw_keys - comp_keys)[:20]
        extra = sorted(comp_keys - raw_keys)[:20]

    marker = args.marker or ""
    truncated = 0
    if marker:
        truncated = sum(1 for line in comp["stdout"].splitlines() if line.rstrip().endswith(marker))

    bypass_identical = None
    if bypass is not None:
        bypass_identical = bypass["stdout"] == raw["stdout"]

    savings = None
    if raw["bytes"]:
        savings = round(100 * (1 - comp["bytes"] / raw["bytes"]), 2)

    failures = []
    if coverage is not None and coverage < 1.0:
        failures.append(f"coverage {coverage:.0%}, {len(raw_keys) - len(raw_keys & comp_keys)} keys lost")
    if truncated:
        failures.append(f"{truncated} lines truncated by marker {marker!r}")
    if bypass is not None and not bypass_identical:
        failures.append("bypass output differs from raw")
    if raw["exit"] != comp["exit"]:
        failures.append(f"exit code changed {raw['exit']} -> {comp['exit']}")

    result = {
        "raw": stats(raw),
        "compressed": stats(comp),
        "bypass": stats(bypass) if bypass else None,
        "savings_pct": savings,
        "coverage": coverage,
        "keys_raw": len(raw_keys) if raw_keys is not None else None,
        "keys_compressed": len(comp_keys) if comp_keys is not None else None,
        "missing_sample": [list(k) for k in missing],
        "extra_sample": [list(k) for k in extra],
        "truncated_lines": truncated,
        "bypass_identical": bypass_identical,
        "failures": failures,
        "gate": "PASS" if not failures else "FAIL",
    }

    print(f"raw        : {raw['bytes']:>8} B {raw['lines']:>6} L exit={raw['exit']}")
    print(f"compressed : {comp['bytes']:>8} B {comp['lines']:>6} L exit={comp['exit']}  savings={savings}%")
    if bypass:
        print(f"bypass     : {bypass['bytes']:>8} B {bypass['lines']:>6} L identical={bypass_identical}")
    if coverage is not None:
        print(f"coverage   : {coverage:.2%} ({len(raw_keys & comp_keys)}/{len(raw_keys)} keys)")
    print(f"truncated  : {truncated} lines")
    print(f"gate       : {result['gate']}")
    if comp["exit"] not in (0, None):
        print(f"stderr     : {result['compressed']['stderr_head']}")
    for f in failures:
        print(f"  - {f}")

    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(result, fh, indent=2)
        print(f"json       : {args.json}")

    if args.gate and failures:
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
