# Stellar / Soroban: read the deployed contract

Verified with `stellar-sdk` 17.0.1 against `https://mainnet.sorobanrpc.com`. `pip install stellar-sdk` first.

## Procedure

1. Health check: `SorobanServer(RPC).get_health()`. A healthy answer gives the latest ledger; a wrong network looks healthy too, so confirm the contract exists.
2. Decode the Strkey id: `StrKey.decode_contract(cid)` returns the 32 raw bytes. Do not look for `decode_soroban_contract_id`; it does not exist in SDK 17.
3. Build the instance key:

```python
contract = SCAddress(type=SCAddressType.SC_ADDRESS_TYPE_CONTRACT, contract_id=Hash(raw))
lk = LedgerKey(
    type=LedgerEntryType.CONTRACT_DATA,
    contract_data=LedgerKeyContractData(
        contract=contract,
        key=SCVal(type=SCValType.SCV_LEDGER_KEY_CONTRACT_INSTANCE),
        durability=ContractDataDurability.PERSISTENT,
    ),
)
r = srv.get_ledger_entries([lk])
```

4. Decode the entry: `r.entries` is a list of objects with `.xdr`. The xdr is a **LedgerEntryData**, not a LedgerEntry. `LedgerEntry.from_xdr` fails with an AccountEntry parse error; use `LedgerEntryData.from_xdr(entry.xdr)`.
5. Read the instance: `d.contract_data.val.instance`. `instance.executable` has type 0 = WASM (`.wasm_hash.hash`) or type 1 = Stellar asset (`.stellar_asset`).
6. Read the wiring from `instance.storage.sc_map`. Keys are `SCVal` vectors of a symbol (for example `[\"Owner\"]`); values can be contract or account addresses, u32/bool, or a nested map of TTL settings. The useful keys seen on a stablecoin deployment: `Owner`, `Token`, `Endpoint`, `Admin`, `SacToken`, plus `Threshold` and `ExecutorRequired` on a OneSig owner.
7. For a SAC token, the instance storage `Admin` is the contract that can administer it. Confirm the admin is a contract, not an EOA, and that it matches the manager contract in scope.

`scripts/soroban_instance.py` performs steps 2 to 6 for a list of ids.

## Read the ABI from the WASM

The export section gives function names only; the `contractspecv0` custom section carries the signatures.

1. Fetch the code entry: `LedgerKey(type=LedgerEntryType.CONTRACT_CODE, contract_code=LedgerKeyContractCode(hash=Hash(wasm_hash)))`, decode with `LedgerEntryData.from_xdr`, read `contract_code.code`.
2. Parse the WASM sections (uleb id/size) and take the custom section named `contractspecv0`. Its payload is a stream of `SCSpecEntry`.
3. Decode with `Unpacker(payload)` and `SCSpecEntry.unpack(un, 100)` until the stream ends. `entry.kind == 0` is a function: `entry.function_v0` has `name`, `inputs`, `outputs`; `to_json_dict()` prints the signature. Kinds 1 to 4 are UDT struct/union/enum/error definitions.

## Simulate a view call

A `G...` source account is required; a random keypair fails. Get one from public Horizon, not from the contract:

```python
# GET https://horizon.stellar.org/transactions?limit=1&order=desc
# -> _embedded.records[0].source_account
# GET https://horizon.stellar.org/accounts/<id> -> sequence
tb = TransactionBuilder(Account(src, seq), Network.PUBLIC_NETWORK_PASSPHRASE, 100)
tb.append_invoke_contract_function_op(contract_id, "peer", [u32(30101)])
tx = tb.set_timeout(30).build()
r = srv.simulate_transaction(tx)
SCVal.from_xdr(r.results[0].xdr)
```

- `Network.PUBLIC` does not exist in SDK 17; use `PUBLIC_NETWORK_PASSPHRASE`.
- Encode `u32` as `SCVal(type=SCValType.SCV_U32, u32=Uint32(n))`.
- A unit enum (a UDT enum with no payload) is **not** `SCV_U32`. Encode it as `SCV_VEC([SCV_SYMBOL("Inbound")])`; `SCV_U32(0)` makes the host return `HostError: Error(WasmVm, InvalidAction)`.
- `Option::None` comes back as `SCV_VOID` (type 1); `Some` comes back as the value. An `Option<RateLimitConfig>` of `None` means no rate limit is configured, and the capacity view then returns `i128::MAX`.
- `BytesN<32>` comes back as `SCV_BYTES`; hex it with `.bytes.sc_bytes.hex()`.

## OneSig owner signers

On the OneSig owner contract, `total_signers()`, `threshold()`, `executor_required()`, `onesig_id()` and `get_signers()` are all views. `get_signers()` returns `vec<bytes_n<20>>`; compare the 20-byte entries with the EVM Safe's signer addresses to prove one control set.

## Pitfalls

- Enum member names: `LedgerEntryType.CONTRACT_DATA`, `SCAddressType.SC_ADDRESS_TYPE_CONTRACT`, `ContractDataDurability.PERSISTENT`, `SCValType.SCV_LEDGER_KEY_CONTRACT_INSTANCE`. The `LEDGER_ENTRY_TYPE_...` spelling does not exist in SDK 17.
- `get_ledger_entries` returns a response object, not a dict. Use `.entries`, not `["entries"]`.
- `instance.storage` can be None; guard before iterating.
- A missing field on an SCVal union (for example `v.i64` when the type is something else) raises an AttributeError. Switch on `v.type` before touching a field.
- Simulating needs an existing `G...` account; obtain one from Horizon as above. Without one, stop at instance verification and say so.
- OneSig owner contracts store `Threshold` and `ExecutorRequired` in the instance, but the signer list lives in separate contract data. Enumerating it needs a view call or the OneSig API; do not guess the signer count.

## What counts as done

- Existence and executable type verified from ledger state.
- Wiring (endpoint, owner, token, admin) read from instance storage and cross-checked against the scope entry.
- Logic paths (mint, burn, peer config, rate limit) tested only if a view call or state-object read was actually executed. Otherwise label the lane wiring-verified and name the unblock.
