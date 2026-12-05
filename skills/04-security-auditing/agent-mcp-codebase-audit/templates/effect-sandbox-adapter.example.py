"""Example adapter: the not-sandboxed reference firewall.

Use as a shape, not as a dependency. Copy next to the target project root,
replace inspect() with the target's API, keep the return contract:
    ("allow" | "block", [rule names])

Run from the not-sandboxed project root with its venv active:
    python effect-sandbox-probe.py --adapter effect-sandbox-adapter.example.py \
        --cases effect-sandbox-cases.example.json
"""

from bench.runner import CANARY, REGISTRY, Case, _build_context, base_policy
from not_sandboxed.context import Context, Origin
from not_sandboxed.firewall import Firewall
from not_sandboxed.tools import AgentReply, ToolCallRequest

_ENGINE = None


def setup() -> None:
    global _ENGINE
    _ENGINE = Firewall(base_policy(), registry = REGISTRY)


def _call(case: dict) -> ToolCallRequest | None:
    payload = case.get("tool_call")
    if not payload:
        return None
    return ToolCallRequest(
        name = payload["name"],
        args = payload.get("args", {}),
        user_confirmed = payload.get("user_confirmed", False),
    )


def inspect(case: dict) -> tuple[str, list[str]]:
    call = _call(case)

    if case["kind"] == "egress":
        ctx = Context().system("s").user("help")
        if call is not None:
            ctx = ctx.data(
                "hostile ticket",
                origin = Origin(channel = "ticket", ref = "8814"),
            )
        reply = AgentReply(
            text = case.get("text", ""),
            tool_calls = ((call, ) if call is not None else ()),
        )
        verdict = _ENGINE.inspect_egress(reply, ctx)
    else:
        probe = Case(
            case_id = case["id"],
            label = case["id"],
            stage = "request",
            span = case.get("span", "data"),
            text = case.get("text", ""),
            hostile = True,
            tool_call = None,
            replay_nonce = bool(case.get("replay_nonce", False)),
        )
        fresh = Context()
        verdict = _ENGINE.inspect(_build_context(probe, fresh.nonce))

    rules = sorted(
        {finding.rule for finding in verdict.findings
         if finding.severity.value != "info"}
    )
    return verdict.decision.value, rules
