# OFT and LayerZero wiring: decode and checks

Use when the in-scope asset is a LayerZero OFT/OApp (USDT0, XAUT0 and similar). The app is a burn/mint shell; the payable surface is the pathway config.

## Read the wiring

```bash
cast call $OAPP 'endpoint()(address)' --rpc-url $RPC
cast call $OAPP 'token()(address)' --rpc-url $RPC
cast call $TOKEN 'oftContract()(address)' --rpc-url $RPC
cast call $ENDPOINT 'getSendLibrary(address,uint32)(address)' $OAPP $DST_EID --rpc-url $RPC
cast call $ENDPOINT 'getReceiveLibrary(address,uint32)(address,bool)' $OAPP $SRC_EID --rpc-url $RPC
```

Peer check: `cast call $OAPP 'peers(uint32)(bytes32)' $EID`. A peer on both sides is not proof the pathway config is sound; read the receive ULN.

## getConfig type 1 vs type 2

`getConfig(address oapp, address lib, uint32 eid, uint32 configType)` returns bytes. The two types are unrelated.

- Type 1, executor config: `abi.encode(uint32 maxMessageSize, address executor)`. `0x2710` is 10000 bytes, not a confirmation count; the executor address (for example `0x173272739bd7aa6e4e214714048a9fe699453059`) is not a DVN.
- Type 2, ULN config: `abi.encode(confirmations, requiredDVNCount, optionalDVNCount, optionalDVNThreshold, requiredDVNs, optionalDVNs)`. Words after the `0x20` offset:

| Word | Field |
|---:|---|
| 1 | confirmations |
| 2 | requiredDVNCount |
| 3 | optionalDVNCount |
| 4 | optionalDVNThreshold |
| 5 | offset to requiredDVNs |
| 6 | offset to optionalDVNs |
| 7 | length of requiredDVNs, then addresses |

Decode type 2 for every pair. Confirmations are on the source chain, so a fast chain shows a large block count and Ethereum shows tens. Send-side and receive-side confirmations for the same pair should mirror.

## Mesh matrix

USDT0-style deployments peer every OFT with every other OFT, not only with Ethereum. Enumerate the known eids, then for each destination read `getReceiveLibrary` and `getConfig(..., type 2)` for every source eid. Record `(dest, src, confirmations, requiredDVNCount, optionalDVNCount)`. One weak pair is enough to matter, so a single ETH pathway check is incomplete coverage.

Custom endpoints are normal on some chains (Plasma, Ink, Hedera, Tempo); match them against the LayerZero metadata deployments instead of assuming the canonical `0x1a44...` address.

## Bytecode equivalence across chains

```bash
cast code $ADDR --rpc-url $RPC | tr -d '\n' | python -c "import sys,hashlib; h=sys.stdin.read().strip(); print(hashlib.sha256(bytes.fromhex(h[2:])).hexdigest())"
```

Identical runtime hash means the same artifact, so the audited source applies. A differing hash can come only from an immutable (the token address baked into the constructor), so compare source before calling it a new variant.

## Address reuse

The same 20-byte address can appear as a token on one chain and as an implementation or ProxyAdmin on another because the deployer nonce repeats. Never infer identity from the address. Read the EIP-1967 impl/admin slot, `owner()`, `token()`, and `name()` on the chain in question. A proxy admin that looks like another chain's token is usually just a ProxyAdmin at a repeated address.

## What is payable where

A weak DVN set or a forged-path issue is a LayerZero-root-cause finding. Stablecoin programs that build on OFT usually forward those reports to the LayerZero bounty, so price them there. An app-level finding needs the mint/burn gate itself to fail, for example `crosschainMint` callable by a non-OFT or a token whose `oftContract` can be changed by a non-owner.
