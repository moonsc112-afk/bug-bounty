#!/usr/bin/env python3
"""Self-test for challenge_claims.py. Stdlib only, no network."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import challenge_claims as cc  # noqa: E402

SCOPE = """
In scope programs:
LanMV9sAd7wArD4vJFi2qDdfnVhFxYSUg6eADduJ3uj
CAMMCzo5YL8w4VFF8KVHrK22GGUsp5VTaW7grrKgrWqK
Frontend raydium.io is NOT in scope.
"""


def with_evidence(tmp: str, text: str = "assertEq(a, b);\n") -> tuple[str, str]:
    path = os.path.join(tmp, "PoC.t.sol")
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(text)
    return path, hashlib.sha256(text.encode()).hexdigest()


def base_claim(asset: str, poc: str, evidence: list, **kw) -> dict:
    claim = {
        "id": kw.get("id", "C1"),
        "statement": kw.get("statement", "attacker drains the vault through the fee path"),
        "impact_class": kw.get("impact_class", "loss_of_funds"),
        "severity": kw.get("severity", "high"),
        "asset": asset,
        "poc_command": poc,
        "evidence": evidence,
    }
    if "challenger" in kw:
        claim["challenger"] = kw["challenger"]
    return claim


def run_case(name: str, claim: dict, scope_text: str, expect: str, tmp: str) -> bool:
    ctx = {"ids": set(), "statements": set(), "scope_text": scope_text,
           "scope_entries": [], "check_urls": False, "check_rpc": False}
    result = cc.challenge(claim, ctx)
    got = result["verdict"]
    ok = got == expect
    print(f"{'PASS' if ok else 'FAIL'} {name}: expected {expect}, got {got}")
    if not ok:
        print("   failed:", json.dumps(result["failed_checks"]))
        print("   doubts:", result["doubts"])
    return ok


def main() -> int:
    failures = 0
    with tempfile.TemporaryDirectory() as tmp:
        path, digest = with_evidence(tmp)
        ev = [{"type": "file", "ref": path, "sha256": digest}]
        program = "LanMV9sAd7wArD4vJFi2qDdfnVhFxYSUg6eADduJ3uj"

        failures += not run_case(
            "clean loss claim",
            base_claim(program, "forge test --match-test drain", ev),
            SCOPE, "survives", tmp)

        failures += not run_case(
            "missing file evidence",
            base_claim(program, "forge test --match-test drain",
                       [{"type": "file", "ref": os.path.join(tmp, "nope.sol")}]),
            SCOPE, "killed", tmp)

        failures += not run_case(
            "stale hash",
            base_claim(program, "forge test --match-test drain",
                       [{"type": "file", "ref": path, "sha256": "0" * 64}]),
            SCOPE, "killed", tmp)

        failures += not run_case(
            "loss claim without poc",
            base_claim(program, "", ev),
            SCOPE, "killed", tmp)

        failures += not run_case(
            "out of scope asset",
            base_claim("raydium.io", "forge test --match-test drain", ev),
            SCOPE, "killed", tmp)

        scope_alt = (
            "In bounty scope (paid)\n" + program + "\n\n"
            "Not in bounty scope (welcome to report)\n"
            "Frontend (raydium.io) including XSS, CSRF and wallet-spoofing.\n"
        )
        failures += not run_case(
            "negated section header",
            base_claim("raydium.io", "forge test --match-test drain", ev),
            scope_alt, "killed", tmp)
        failures += not run_case(
            "asset under paid header",
            base_claim(program, "forge test --match-test drain", ev),
            scope_alt, "survives", tmp)

        # EVM transaction and contract evidence, stubbed RPC so the test stays offline
        addr = "0x1111111111111111111111111111111111111111"
        txh = "0x" + "ab" * 32
        scope_evm = "In scope contracts:\n" + addr + "\n"
        evm_ev = [{"type": "tx", "ref": txh, "chain": "base", "expect_from": addr}]

        def run_evm(name, claim, mapping, expect, ctx_extra=None):
            ctx = {"ids": set(), "statements": set(), "scope_text": scope_evm,
                   "scope_entries": [], "check_urls": False, "check_rpc": True}
            if ctx_extra:
                ctx.update(ctx_extra)

            def fake(url, method, params, timeout=20):
                value = mapping.get(method, KeyError(method))
                if isinstance(value, Exception):
                    raise value
                return value

            original = cc.rpc_call
            cc.rpc_call = fake
            try:
                result = cc.challenge(claim, ctx)
            finally:
                cc.rpc_call = original
            ok_ = result["verdict"] == expect
            print(f"{'PASS' if ok_ else 'FAIL'} {name}: expected {expect}, got {result['verdict']}")
            if not ok_:
                print("   failed:", json.dumps(result["failed_checks"]), result["doubts"])
            return ok_

        good_tx = {"from": addr, "to": addr}
        good_rc = {"status": "0x1", "blockNumber": "0x10"}
        failures += not run_evm(
            "evm tx succeeds",
            base_claim(addr, "forge test --match-test drain", evm_ev),
            {"eth_getTransactionByHash": good_tx, "eth_getTransactionReceipt": good_rc},
            "survives")
        failures += not run_evm(
            "evm tx reverted",
            base_claim(addr, "forge test --match-test drain", evm_ev),
            {"eth_getTransactionByHash": good_tx,
             "eth_getTransactionReceipt": {"status": "0x0", "blockNumber": "0x10"}},
            "killed")
        failures += not run_evm(
            "evm tx missing",
            base_claim(addr, "forge test --match-test drain", evm_ev),
            {"eth_getTransactionByHash": None, "eth_getTransactionReceipt": None},
            "killed")
        failures += not run_evm(
            "evm tx from mismatch",
            base_claim(addr, "forge test --match-test drain", evm_ev),
            {"eth_getTransactionByHash": {"from": "0x" + "22" * 20, "to": addr},
             "eth_getTransactionReceipt": good_rc},
            "killed")
        failures += not run_evm(
            "evm tx malformed hash",
            base_claim(addr, "forge test --match-test drain",
                       [{"type": "tx", "ref": "0xdeadbeef", "chain": "base"}]),
            {}, "killed")
        failures += not run_evm(
            "evm rpc unreachable",
            base_claim(addr, "forge test --match-test drain", evm_ev),
            {"eth_getTransactionByHash": ConnectionError("refused")},
            "needs_evidence")
        failures += not run_evm(
            "evm contract has code",
            base_claim(addr, "forge test --match-test drain",
                       [{"type": "evm_contract", "ref": addr, "chain": "base"}]),
            {"eth_getCode": "0x6080604052"}, "survives")
        failures += not run_evm(
            "evm address is an EOA",
            base_claim(addr, "forge test --match-test drain",
                       [{"type": "evm_contract", "ref": addr, "chain": "base"}]),
            {"eth_getCode": "0x"}, "killed")
        failures += not run_evm(
            "evm tx not fetched without flag",
            base_claim(addr, "forge test --match-test drain", evm_ev),
            {}, "survives", ctx_extra={"check_rpc": False})

        failures += not run_case(
            "challenger kill with artifact",
            base_claim(program, "forge test --match-test drain", ev,
                       challenger={"attempted_kill": True,
                                   "reason": "guard fires before the sink",
                                   "counter_evidence": "E:/audit/x/logs/guard.txt"}),
            SCOPE, "killed", tmp)

        failures += not run_case(
            "challenger kill without reason",
            base_claim(program, "forge test --match-test drain", ev,
                       challenger={"attempted_kill": True}),
            SCOPE, "needs_evidence", tmp)

        failures += not run_case(
            "no evidence at all",
            base_claim(program, "forge test --match-test drain", []),
            SCOPE, "needs_evidence", tmp)

        failures += not run_case(
            "severity doubt on info disclosure",
            base_claim(program, "", ev, impact_class="info_disclosure", severity="high"),
            SCOPE, "survives", tmp)

        failures += not run_case(
            "quote not present in scope",
            base_claim(program, "forge test --match-test drain",
                       ev + [{"type": "quote", "ref": "scope", "text": "frontend is paid"}]),
            SCOPE, "killed", tmp)

        # duplicate statement on the second claim, same context
        ctx = {"ids": set(), "statements": set(), "scope_text": SCOPE,
               "scope_entries": [], "check_urls": False, "check_rpc": False}
        first = cc.challenge(base_claim(program, "forge test --match-test drain", ev, id="A"), ctx)
        second = cc.challenge(base_claim(program, "forge test --match-test drain", ev, id="B"), ctx)
        ok = first["verdict"] == "survives" and second["verdict"] == "killed"
        print(f"{'PASS' if ok else 'FAIL'} duplicate statement: {first['verdict']} then {second['verdict']}")
        failures += not ok

    total = 22
    print(f"\n{total - failures}/{total} cases pass")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
