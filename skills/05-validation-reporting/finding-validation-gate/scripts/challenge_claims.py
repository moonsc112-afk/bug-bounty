#!/usr/bin/env python3
"""Adversarial claim challenger for the finding validation gate.

Reads a claims file, attacks every claim against its own evidence, and emits
one verdict per claim: survives, killed, or needs_evidence. Deterministic and
read-only. Network checks are opt-in flags.

Usage:
    python challenge_claims.py claims.json
    python challenge_claims.py claims.json --scope-file scope.txt --md
    python challenge_claims.py claims.json --check-urls --check-rpc --strict

Claims file shape (JSON):
{
  "engagement": "name",
  "claims": [
    {
      "id": "C1",
      "statement": "one sentence claim",
      "impact_class": "loss_of_funds|access_control|injection|info_disclosure|dos|other",
      "severity": "critical|high|medium|low|null",
      "asset": "program id, address or domain",
      "poc_command": "forge test --match-test X",
      "evidence": [
        {"type": "file", "ref": "E:/audit/x/test/Foo.t.sol", "sha256": "..."},
        {"type": "url", "ref": "https://..."},
        {"type": "rpc_account", "ref": "<base58 pubkey>"},
        {"type": "tx", "ref": "0x<64 hex>", "chain": "base",
         "expect_from": "0x...", "expect_to": "0x..."},
        {"type": "evm_contract", "ref": "0x<40 hex>", "chain": "ethereum"},
        {"type": "quote", "ref": "scope", "text": "..."}
      ],
      "challenger": {"attempted_kill": true, "reason": "...", "counter_evidence": "..."}
    }
  ]
}

Exit codes: 0 every claim survives, 1 any claim killed, 3 needs_evidence only
(no kills), 2 usage or input error. --strict returns 1 for anything that is not
a survive.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.request

LOSS_CLASSES = {"loss_of_funds", "access_control"}
HIGH_CLASSES = {"loss_of_funds", "access_control", "injection"}
SOLANA_RPC = "https://api.mainnet-beta.solana.com"
EVM_CHAINS = {
    "ethereum": "https://ethereum-rpc.publicnode.com",
    "base": "https://base-rpc.publicnode.com",
    "arbitrum": "https://arbitrum-one-rpc.publicnode.com",
    "optimism": "https://optimism-rpc.publicnode.com",
    "polygon": "https://polygon-bor-rpc.publicnode.com",
    "bsc": "https://bsc-rpc.publicnode.com",
}
TX_RE = re.compile(r"0x[0-9a-fA-F]{64}")
ADDR_RE = re.compile(r"0x[0-9a-fA-F]{40}")


def norm(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().lower()


def sha256_file(path: str) -> str | None:
    try:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return None


def http_alive(url: str, timeout: int = 20) -> bool:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return 200 <= r.status < 400
    except Exception:
        return False


def rpc_call(url: str, method: str, params: list, timeout: int = 20):
    """Single JSON-RPC POST. Raises on transport or JSON-RPC error."""
    body = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode()
    req = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": "application/json", "User-Agent": "python-urllib"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        payload = json.loads(r.read())
    if "error" in payload:
        raise ValueError(payload["error"])
    return payload.get("result")


def account_exists(pubkey: str, rpc: str = SOLANA_RPC, timeout: int = 20) -> bool | None:
    try:
        result = rpc_call(rpc, "getAccountInfo", [pubkey, {"encoding": "base64"}], timeout)
        return (result or {}).get("value") is not None
    except Exception:
        return None


def evm_tx(rpc: str, txhash: str, expect_from: str | None = None,
           expect_to: str | None = None, timeout: int = 25) -> dict:
    """Read a transaction and its receipt. Proves the tx exists and succeeded, nothing more."""
    if not TX_RE.fullmatch(txhash):
        return {"ok": False, "note": "ref is not a 32-byte tx hash", "unreachable": False}
    try:
        tx = rpc_call(rpc, "eth_getTransactionByHash", [txhash], timeout)
        if not tx:
            return {"ok": False, "note": "transaction not found on this chain", "unreachable": False}
        receipt = rpc_call(rpc, "eth_getTransactionReceipt", [txhash], timeout)
        if receipt is None:
            return {"ok": False, "note": "no receipt, transaction may be pending", "unreachable": False}
        status = receipt.get("status")
        status = int(status, 16) if isinstance(status, str) else status
        if status != 1:
            return {"ok": False, "note": f"cited transaction reverted (status {status})",
                    "unreachable": False}
        if expect_from and (tx.get("from") or "").lower() != expect_from.lower():
            return {"ok": False, "note": f"from is {tx.get('from')}, not {expect_from}",
                    "unreachable": False}
        if expect_to and (tx.get("to") or "").lower() != expect_to.lower():
            return {"ok": False, "note": f"to is {tx.get('to')}, not {expect_to}",
                    "unreachable": False}
        block = receipt.get("blockNumber")
        block_no = int(block, 16) if isinstance(block, str) else block
        return {"ok": True, "note": f"tx succeeded in block {block_no}", "unreachable": False}
    except Exception as exc:
        return {"ok": False, "note": f"rpc unreachable: {exc}", "unreachable": True}


def evm_contract(rpc: str, address: str, timeout: int = 25) -> dict:
    """Require deployed bytecode at an address; an EOA cannot back a contract claim."""
    if not ADDR_RE.fullmatch(address):
        return {"ok": False, "note": "ref is not a 20-byte address", "unreachable": False}
    try:
        code = rpc_call(rpc, "eth_getCode", [address, "latest"], timeout)
        if code in (None, "0x", "0x0"):
            return {"ok": False, "note": "no bytecode at this address (EOA or undeployed)",
                    "unreachable": False}
        return {"ok": True, "note": f"contract code present ({max(len(code) - 2, 0) // 2} bytes)",
                "unreachable": False}
    except Exception as exc:
        return {"ok": False, "note": f"rpc unreachable: {exc}", "unreachable": True}


EXCL_RE = re.compile(
    r"\bout of scope\b|\bnot\b[^.\n]{0,40}\bscope\b|\bexcluded\b|"
    r"\bnot eligible\b|\bnot part of the bounty\b|\bdikecualikan\b|\btidak termasuk\b",
    re.IGNORECASE,
)
INCL_RE = re.compile(
    r"\bin scope\b|\bin bounty scope\b|\bassets in scope\b|"
    r"\beligible for reward\b|\bin-scope\b",
    re.IGNORECASE,
)


def scope_lines(scope_text: str) -> list[tuple[str, str]]:
    """Tag every line include/exclude so a negation sentence cannot count as scope."""
    mode = "include"
    tagged = []
    for line in scope_text.splitlines():
        if EXCL_RE.search(line):
            mode = "exclude"
        elif INCL_RE.search(line):
            mode = "include"
        tagged.append((line, mode))
    return tagged


def asset_regex(asset: str) -> re.Pattern:
    """Whole-token match so a URL path (docs.raydium.io) is not the asset (raydium.io)."""
    esc = re.escape(asset.strip())
    return re.compile(rf"(?<![\w.-]){esc}(?![\w-])", re.IGNORECASE)


def in_scope(asset: str, scope_text: str, extra: list[str]) -> tuple[bool, str]:
    if not asset:
        return False, "no asset named"
    needle = asset.strip().lower()
    if any(needle == norm(e) or needle in norm(e) for e in extra):
        return True, "declared in scope_entries"
    if not scope_text:
        return False, "no scope text supplied"
    rx = asset_regex(asset)
    hits = [mode for line, mode in scope_lines(scope_text) if rx.search(line)]
    if not hits:
        return False, f"{asset} not found in supplied scope"
    if "include" in hits:
        return True, f"{asset} appears in an inclusion line"
    return False, f"{asset} appears only in exclusion text"


def challenge(claim: dict, ctx: dict) -> dict:
    checks: list[dict] = []
    doubts: list[str] = []

    def fail(name: str, note: str) -> None:
        checks.append({"check": name, "result": "fail", "note": note})

    def ok(name: str, note: str = "") -> None:
        checks.append({"check": name, "result": "pass", "note": note})

    cid = claim.get("id") or ""
    statement = norm(claim.get("statement"))
    impact = norm(claim.get("impact_class")) or "other"
    severity = norm(claim.get("severity")) if claim.get("severity") else ""
    asset = (claim.get("asset") or "").strip()
    poc = (claim.get("poc_command") or "").strip()
    evidence = claim.get("evidence") or []

    if not cid:
        fail("id_present", "claim has no id")
    elif cid in ctx["ids"]:
        fail("id_unique", f"duplicate id {cid}")
    else:
        ok("id_unique")
    ctx["ids"].add(cid)

    if not statement:
        fail("statement_present", "claim has no statement")
    elif statement in ctx["statements"]:
        fail("statement_unique", "same statement already claimed under another id")
    else:
        ok("statement_unique")
    ctx["statements"].add(statement)

    if not evidence:
        fail("evidence_present", "no evidence entries")
        checks.append({"check": "evidence_shape", "result": "fail", "note": "empty"})
    else:
        ok("evidence_present", f"{len(evidence)} entries")

    if not asset:
        fail("asset_present", "claim names no asset, cannot be checked against scope")
    elif ctx["scope_text"] is None:
        doubts.append("scope_unchecked: no scope file supplied")
    else:
        scoped, note = in_scope(asset, ctx["scope_text"], ctx["scope_entries"])
        if scoped:
            ok("scope", note)
        else:
            fail("scope", note)

    if impact in LOSS_CLASSES and not poc:
        fail("poc_command", f"{impact} claim has no runnable PoC command")
    elif not poc:
        doubts.append("poc_missing: no runnable PoC for a non-loss claim")
    else:
        ok("poc_command")

    for ev in evidence:
        etype = norm(ev.get("type"))
        ref = (ev.get("ref") or "").strip()
        if not ref:
            fail("evidence_ref", "evidence entry without ref")
            continue
        if etype == "file":
            digest = sha256_file(ref)
            if digest is None:
                fail("evidence_file", f"missing file {ref}")
                continue
            expected = (ev.get("sha256") or "").strip().lower()
            if expected and expected != digest:
                fail("evidence_hash", f"sha256 mismatch for {ref}")
            else:
                ok("evidence_file", ref)
        elif etype == "url":
            if ctx["check_urls"]:
                if http_alive(ref):
                    ok("evidence_url", ref)
                else:
                    fail("evidence_url", f"unreachable or dead: {ref}")
            else:
                ok("evidence_url", "not fetched (pass --check-urls)")
        elif etype == "rpc_account":
            if ctx["check_rpc"]:
                exists = account_exists(ref)
                if exists is True:
                    ok("evidence_rpc", ref)
                elif exists is False:
                    fail("evidence_rpc", f"account not found: {ref}")
                else:
                    fail("rpc_unverified", f"rpc unreachable for {ref}")
            else:
                ok("evidence_rpc", "not fetched (pass --check-rpc)")
        elif etype in {"tx", "evm_tx"}:
            if not TX_RE.fullmatch(ref):
                fail("evidence_tx", "ref is not a 32-byte tx hash")
            elif not ctx["check_rpc"]:
                ok("evidence_tx", "not fetched (pass --check-rpc)")
            else:
                rpc = ev.get("rpc") or EVM_CHAINS.get(norm(ev.get("chain") or "ethereum"))
                out = evm_tx(rpc, ref, ev.get("expect_from"), ev.get("expect_to"))
                if out["unreachable"]:
                    fail("tx_unverified", out["note"])
                elif out["ok"]:
                    ok("evidence_tx", out["note"])
                else:
                    fail("evidence_tx", out["note"])
        elif etype == "evm_contract":
            if not ADDR_RE.fullmatch(ref):
                fail("evidence_contract", "ref is not a 20-byte address")
            elif not ctx["check_rpc"]:
                ok("evidence_contract", "not fetched (pass --check-rpc)")
            else:
                rpc = ev.get("rpc") or EVM_CHAINS.get(norm(ev.get("chain") or "ethereum"))
                out = evm_contract(rpc, ref)
                if out["unreachable"]:
                    fail("contract_unverified", out["note"])
                elif out["ok"]:
                    ok("evidence_contract", out["note"])
                else:
                    fail("evidence_contract", out["note"])
        elif etype == "quote":
            text = (ev.get("text") or "").strip()
            if not text:
                fail("evidence_quote", "quote entry without text")
            elif ctx["scope_text"] and norm(text) not in norm(ctx["scope_text"]):
                fail("evidence_quote", "quoted text not found in the supplied source")
            else:
                ok("evidence_quote")
        else:
            doubts.append(f"evidence_type_unscored: {etype}")

    challenger = claim.get("challenger") or {}
    if challenger:
        attempted = bool(challenger.get("attempted_kill"))
        reason = (challenger.get("reason") or "").strip()
        counter = (challenger.get("counter_evidence") or "").strip()
        if attempted and not reason:
            fail("kill_reason", "challenger tried to kill without stating why")
        elif attempted and reason and not counter:
            fail("kill_evidence", "kill has a reason but no counter-evidence artifact")
        elif attempted and reason and counter:
            fail("challenger_kill", f"challenger killed it: {reason}")
        else:
            ok("challenger_pass", "survived the disproof attempt")

    if severity in {"critical", "high"} and impact not in HIGH_CLASSES:
        doubts.append(f"severity_class_mismatch: {severity} claimed for {impact}")
    if severity == "critical" and impact == "access_control":
        doubts.append("critical_needs_at_scale: check the program's top-level definition")

    killed = [c for c in checks if c["result"] == "fail" and c["check"] in {
        "id_present", "id_unique", "statement_present", "statement_unique",
        "evidence_file", "evidence_hash", "evidence_ref",
        "evidence_url", "evidence_rpc", "evidence_quote", "scope",
        "evidence_tx", "evidence_contract",
        "poc_command", "challenger_kill",
    }]
    pending = [c for c in checks if c["result"] == "fail" and c not in killed]

    if killed:
        verdict = "killed"
    elif pending:
        verdict = "needs_evidence"
    else:
        verdict = "survives"

    return {
        "id": cid, "verdict": verdict, "impact_class": impact,
        "severity": severity or None, "asset": asset,
        "failed_checks": [c for c in checks if c["result"] == "fail"],
        "doubts": doubts, "checks": checks,
    }


def run(path: str, scope_file: str | None, check_urls: bool, check_rpc: bool) -> dict:
    with open(path, encoding="utf-8") as fh:
        doc = json.load(fh)
    claims = doc.get("claims") or []
    if not isinstance(claims, list) or not claims:
        raise SystemExit("claims file has no claims")
    scope_text = None
    if scope_file:
        with open(scope_file, encoding="utf-8", errors="replace") as fh:
            scope_text = fh.read()
    ctx = {
        "ids": set(), "statements": set(), "scope_text": scope_text,
        "scope_entries": doc.get("scope_entries") or [],
        "check_urls": check_urls, "check_rpc": check_rpc,
    }
    results = [challenge(c, ctx) for c in claims]
    tally = {"survives": 0, "killed": 0, "needs_evidence": 0}
    for r in results:
        tally[r["verdict"]] += 1
    return {"engagement": doc.get("engagement"), "results": results, "tally": tally}


def render_md(report: dict) -> str:
    lines = [f"# Claim challenge: {report.get('engagement') or 'unnamed'}", ""]
    lines.append("| id | verdict | impact | asset | failed checks | doubts |")
    lines.append("|---|---|---|---|---|---|")
    for r in report["results"]:
        fails = "; ".join(f"{c['check']}: {c['note']}" for c in r["failed_checks"]) or "-"
        doubts = "; ".join(r["doubts"]) or "-"
        lines.append(f"| {r['id']} | **{r['verdict']}** | {r['impact_class']} | {r['asset'] or '-'} | {fails} | {doubts} |")
    t = report["tally"]
    lines.append("")
    lines.append(f"survives {t['survives']}, killed {t['killed']}, needs_evidence {t['needs_evidence']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Attack claims against their own evidence.")
    ap.add_argument("claims", help="claims JSON file")
    ap.add_argument("--scope-file", help="text file holding the program's scope")
    ap.add_argument("--check-urls", action="store_true", help="fetch url evidence (read-only)")
    ap.add_argument("--check-rpc", action="store_true",
                    help="verify RPC evidence read-only: Solana accounts, EVM tx, EVM contract code")
    ap.add_argument("--md", action="store_true", help="also print a markdown table")
    ap.add_argument("--out", help="write the JSON report here")
    ap.add_argument("--strict", action="store_true", help="fail on needs_evidence too")
    args = ap.parse_args(argv)

    try:
        report = run(args.claims, args.scope_file, args.check_urls, args.check_rpc)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.out:
        with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text + "\n")
    print(text)
    if args.md:
        print()
        print(render_md(report))

    t = report["tally"]
    if t["killed"]:
        return 1
    if t["needs_evidence"]:
        return 1 if args.strict else 3
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
