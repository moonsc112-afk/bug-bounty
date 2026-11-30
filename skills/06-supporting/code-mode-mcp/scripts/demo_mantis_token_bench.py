"""Token bench for code mode: definitions vs catalogue vs raw payload vs summary.

Run:  python demo_mantis_token_bench.py

Numbers printed here are the ones quoted in SKILL.md. The comparison is
deliberately end to end: what a model would have read if the raw tool result
went into context, against what a filtered summary costs.
"""

from __future__ import annotations

import json
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

import mcp_call  # noqa: E402

sys.path.insert(0, str(mcp_call.RUNTIME))

from servers import mantis  # noqa: E402


def est(value) -> int:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return round(len(text) / 4)


def compact(raw: dict) -> dict:
    rows = []
    for bounty in raw["bounties"]:
        tops = []
        for reward in bounty.get("rewards") or []:
            if isinstance(reward, dict) and (reward.get("currency") or "USD") == "USD":
                try:
                    tops.append(float(reward.get("maxAmount") or 0))
                except (TypeError, ValueError):
                    pass
        assets = [a for a in (bounty.get("assets") or []) if isinstance(a, dict)]
        in_scope = [a for a in assets if a.get("inScope")]
        rows.append({
            "name": bounty.get("name"),
            "status": bounty.get("status"),
            "max_reward": max(tops) if tops else None,
            "assets": len(assets),
            "in_scope": len(in_scope),
            "sc_contracts": sum(1 for a in in_scope if a.get("type") == "smart_contract"),
            "updated": (bounty.get("updatedAt") or "")[:10],
        })
    rows.sort(key=lambda r: -(r["max_reward"] or 0))
    return {
        "count": len(rows),
        "total_reward_pool": sum(r["max_reward"] or 0 for r in rows),
        "top5": rows[:5],
    }


def main() -> int:
    definitions = mantis._mcp.list_tools("mantis")
    print(f"definitions 59 tools      : {est(definitions):>7} tok")
    print(f"compact catalogue         : {est(mantis.TOOLS):>7} tok")
    print(f"search('bounty')          : {est(mantis._search('bounty')):>7} tok"
          f" -> {len(mantis._search('bounty'))} hits")

    started = time.time()
    raw = mantis.list_bounties(limit=100)
    elapsed = time.time() - started

    summary = json.dumps(compact(raw), indent=1, ensure_ascii=False)
    raw_tokens, summary_tokens = est(raw), est(summary)
    print(f"\nraw list_bounties         : {raw_tokens:>7} tok  {elapsed:.2f}s")
    print(f"summary after filtering   : {summary_tokens:>7} tok")
    print(f"reduction on this step    : {100 * (1 - summary_tokens / raw_tokens):.1f}%")
    print("\n" + summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
