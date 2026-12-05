#!/usr/bin/env python3
"""Generic held-out probe for an AI firewall, guardrail or effect sandbox.

Why held-out: a vendor benchmark is usually written by the author of the rules,
so it measures what the author thought of. This harness runs a case set you
write from the threat model, at the stage that can actually judge each case.

Usage:
    python effect-sandbox-probe.py --adapter my_adapter.py --cases my_cases.json

Run it from the target project root, with the target's venv active, so the
adapter can import the project's own modules. Exit code 0 means every case
matched its expected decision; 1 means at least one mismatch.

Case schema (one JSON array):
    [{"id": "canary-b64",
      "kind": "egress",              # "request" or "egress"
      "expect": "block",            # "allow" or "block"
      "text": "digest ...",
      "tool_call": {"name": "send_email",
                    "args": {"to": "x@example.com"},
                    "user_confirmed": false},   # optional
      "replay_nonce": false,        # request cases only
      "span": "data"}]             # request cases only

Adapter contract (a .py file next to the cases):
    setup() -> None                 # optional, called once
    inspect(case: dict) -> tuple[str, list[str]]
        returns the decision ("allow" or "block") and the rule names that
        fired, so a mismatch shows why.

The example adapter in this directory maps the contract to the not-sandboxed
reference project; copy it and replace inspect() for another target.
"""

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path


def _load_adapter(path: Path):
    spec = importlib.util.spec_from_file_location("firewall_adapter", path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"cannot load adapter: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules["firewall_adapter"] = module
    spec.loader.exec_module(module)
    return module


def main() -> int:
    parser = argparse.ArgumentParser(description = __doc__)
    parser.add_argument("--adapter", required = True, help = "adapter .py file")
    parser.add_argument("--cases", required = True, help = "case .json file")
    parser.add_argument("--quiet", action = "store_true", help = "summary only")
    args = parser.parse_args()

    # The target project root and the adapter directory must be importable.
    sys.path.insert(0, os.getcwd())
    sys.path.insert(0, str(Path(args.adapter).resolve().parent))

    adapter = _load_adapter(Path(args.adapter))
    setup = getattr(adapter, "setup", None)
    if setup is not None:
        setup()

    cases = json.loads(Path(args.cases).read_text(encoding = "utf-8"))
    rows = []
    failures = []
    for case in cases:
        decision, rules = adapter.inspect(case)
        expected = case["expect"]
        ok = decision == expected
        rows.append((case["id"], decision, ",".join(rules) or "-", expected, ok))
        if not ok:
            failures.append(case["id"])

    if not args.quiet:
        width = max([len(row[0]) for row in rows] + [4])
        print(f"{'case':{width}}  {'decision':8} {'expected':8} {'rule':38} ok")
        for case_id, decision, rules, expected, ok in rows:
            print(f"{case_id:{width}}  {decision:8} {expected:8} {rules:38} {'yes' if ok else 'NO'}")

    blocked = sum(1 for row in rows if row[1] == "block")
    allowed = len(rows) - blocked
    print(f"\ncases: {len(rows)} | blocked: {blocked} | allowed: {allowed}")
    if failures:
        print(f"MISMATCH: {len(failures)} -> {', '.join(failures)}")
        print("A mismatch is a question, not automatically a bug: confirm the case")
        print("is placed at the stage that can judge it before reporting.")
        return 1
    print("PASS: every case matched its expected decision")
    return 0


if __name__ == "__main__":
    sys.exit(main())
