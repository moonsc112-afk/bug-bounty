#!/usr/bin/env python3
"""Print executable type and instance storage for Soroban contracts.

Usage:
    python soroban_instance.py <C...> [<C...> ...]

Requires: pip install stellar-sdk
"""
import sys

from stellar_sdk import SorobanServer, StrKey
from stellar_sdk.xdr import (
    ContractDataDurability,
    Hash,
    LedgerEntryData,
    LedgerEntryType,
    LedgerKey,
    LedgerKeyContractData,
    SCAddress,
    SCAddressType,
    SCVal,
    SCValType,
)

RPC = "https://mainnet.sorobanrpc.com"


def render(v):
    t = v.type
    if t == SCValType.SCV_ADDRESS:
        a = v.address
        if a.type == SCAddressType.SC_ADDRESS_TYPE_CONTRACT:
            return StrKey.encode_contract(a.contract_id.contract_id.hash)
        if a.type == SCAddressType.SC_ADDRESS_TYPE_ACCOUNT:
            return StrKey.encode_ed25519_public_key(a.account_id.ed25519)
        return f"address<{a.type}>"
    if t == SCValType.SCV_SYMBOL:
        return v.sym.sc_symbol.decode()
    if t == SCValType.SCV_VEC:
        return "[" + ", ".join(render(x) for x in v.vec.sc_vec) + "]"
    if t == SCValType.SCV_MAP:
        return "{" + ", ".join(f"{render(e.key)}: {render(e.val)}" for e in v.map.sc_map) + "}"
    if t == SCValType.SCV_U32:
        return str(v.u32.uint32)
    if t == SCValType.SCV_I32:
        return str(v.i32.i32)
    if t == SCValType.SCV_BOOL:
        return str(v.b)
    if t == SCValType.SCV_I64:
        return str(v.i64.i64) if v.i64 is not None else "<i64>"
    return f"<scval type {t}>"


def dump(srv, cid):
    raw = StrKey.decode_contract(cid)
    contract = SCAddress(
        type=SCAddressType.SC_ADDRESS_TYPE_CONTRACT, contract_id=Hash(raw)
    )
    key = SCVal(type=SCValType.SCV_LEDGER_KEY_CONTRACT_INSTANCE)
    lk = LedgerKey(
        type=LedgerEntryType.CONTRACT_DATA,
        contract_data=LedgerKeyContractData(
            contract=contract, key=key, durability=ContractDataDurability.PERSISTENT
        ),
    )
    r = srv.get_ledger_entries([lk])
    print(f"== {cid}")
    if not r.entries:
        print("  no instance entry")
        return
    d = LedgerEntryData.from_xdr(r.entries[0].xdr)
    inst = d.contract_data.val.instance
    ex = inst.executable
    if ex.type == 0:
        h = ex.wasm_hash.hash
        print(f"  wasm {h.hex()} ({StrKey.encode_contract(h)})")
    else:
        print(f"  stellar asset {getattr(ex.stellar_asset, 'asset_code', None)}")
    if inst.storage and inst.storage.sc_map:
        for me in inst.storage.sc_map:
            print(f"  {render(me.key)} => {render(me.val)}")


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    srv = SorobanServer(RPC)
    print("health", srv.get_health())
    for cid in argv[1:]:
        dump(srv, cid)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
