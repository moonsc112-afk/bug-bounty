# Recovering an interface from an unverified contract

For a mint/claim contract whose source is not verified. Work in this order; each
step is cheaper than the next.

## 0. Frontend bundle (best signal per minute)

The SPA has to call the contract, so its bundle carries the ABI and often the
human-readable form used by viem:

```
curl -s https://<site>/ | grep -oE '/assets/[^"'\'']+\.js'
# then download with urllib (curl truncates here), assert size, then:
grep -oE '.{2000}function claim\(.{1600}' bundle.js
grep -oE 'error [A-Za-z0-9_]+\(' bundle.js | sort -u
```

A hit like `Zt(["struct Claim { address wallet; bool ageCredit; ...}",
"function claim(Claim c, bytes signature) returns (uint256 firstId)",
"error InvalidSignature()", ...])` gives the exact struct, the entrypoint, the
events and every custom error. Custom errors are the contract's invariant list.

Grep the same bundle for the write path (`functionName:"claim"`, `prepare(`,
`onSubmitted`) to see whether any approval precedes it, and for
`personal_sign` / `signTypedData` to see whether the user is asked to sign
off-chain (a voucher claim is not).

## 1. Selector sweep (when the bundle is opaque)

`scripts/evm_selector_map.py <address> --rpc <url>` does this, or by hand:
walk the runtime bytecode, and for each `PUSH4` (opcode `0x63`) take the next 4
bytes. Skip the pushed payload so data constants are not misread as opcodes.

First-pass classification before looking anything up:

- `0x8da5cb5b` owner, `0xf2fde38b` transferOwnership, `0x715018a6` renounce
- `0x01ffc9a7` supportsInterface, `0x80ac58cd` ERC721, `0x2a55205a` royaltyInfo
- `0x84b0196e` eip712Domain, `0x6b0509b1` CLAIM_TYPEHASH, `0xd8ee36cb` claimSigner
- `0x67243482` airdrop, `0x56d3163d` setRenderer, `0x8f2fc60b` setRoyalty
- `0x82b42900` Unauthorized, `0x8baa579f` InvalidSignature, `0xab143c06` Reentrancy

Danger opcodes counted in the same pass: `0xf4` DELEGATECALL, `0xf2` CALLCODE,
`0xff` SELFDESTRUCT, `0xf5` CREATE2. All zero plus no proxy marker means the
logic is immutable.

## 2. 4byte lookup

`https://www.4byte.directory/api/v1/signatures/?hex_signature=0x<sel>` returns
candidate text signatures. Known limits: `0xffffffff` and short junk selectors
return nonsense (`test266151307()`), and a selector can map to several
signatures. Treat an unknown selector as unknown and say so; do not invent a
name. Rate: about one request per 150 ms is safe without a key.

## 3. Free explorer APIs (no key)

```
# Blockscout v2: creator, verification, name, creation tx
https://eth.blockscout.com/api/v2/addresses/<address>
# -> is_contract, is_verified, creator_address_hash, creation_transaction_hash

# Routescan, Etherscan-compatible, mainnet 1
https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api?module=contract&action=getsourcecode&address=<address>
https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api?module=account&action=txlist&address=<address>&sort=desc&offset=100
https://api.routescan.io/v2/network/mainnet/evm/1/etherscan/api?module=proxy&action=eth_getTransactionByHash&txhash=<tx>
```

`getsourcecode` returning `"Contract source code not verified"` is the
authoritative "closed source" answer. `txlist` with `to == ""` marks contract
creations by that deployer; reading the deployer's nonce and funding source ties
the contract to a wallet you can compare with the project's fee recipient.

RPC for state reads: any public endpoint (`https://ethereum-rpc.publicnode.com`).

## 4. Read the roles with cast

```
cast call $A "owner()(address)" --rpc-url $R
cast call $A "claimSigner()(address)" --rpc-url $R
cast call $A "maxSupply()(uint256)" --rpc-url $R
cast call $A "totalMinted()(uint256)" --rpc-url $R
cast call $A "isMintOpen()(bool)" --rpc-url $R
cast call $A "mintStart()(uint256)" --rpc-url $R
cast call $A "royaltyInfo(uint256,uint256)(address,uint256)" 1 10000 --rpc-url $R
cast call $A "tokenURI(uint256)(string)" 1 --rpc-url $R
cast code <role> --rpc-url $R   # 0x means EOA, not a multisig
cast call $A "claim((address,bool,bool,bool,uint64),bytes)(uint256)" \
  "(0x1111111111111111111111111111111111111111,true,false,false,1900000000)" 0x1234 \
  --from 0x2222222222222222222222222222222222222222 --rpc-url $R
```

That last call is the ABI-is-live proof: a revert carrying the contract's own
error (`MintClosed` before the phase, `InvalidSignature` once open) means the
recovered struct and selector match the deployed code. Do it before the mint
opens, when it costs nothing and cannot succeed by accident.

`cast code` returning `0x` proves the owner or signer is an EOA. That is a real
finding: single-key control of `setClaimSigner` and `airdrop`.

## 5. ERC721-C transfer restrictions

When the collection exposes `getTransferValidator()` / `validateTransfer`, the
validator is Limit Break's `CreatorTokenTransferValidator`:

```
cast call $VALIDATOR "getCollectionSecurityPolicy(address)(uint8,uint8,uint8,uint8)" $A --rpc-url $R
```

All zeros means no policy configured, so transfers are unrestricted today. A
nonzero `policyId` means allowlisted operators only, so resale outside the
project's chosen marketplaces can revert. The owner can change this later by
calling the validator directly, so phrase it as "sekarang belum dibatasi".

Blockscout often returns an empty ABI for the validator (it is proxied), so skip
ABI discovery and declare the return types yourself. The four-value signature
above is the correct arity; a shorter guess such as
`getTransferSecurityLevelOfCollection(address,bool)` reverts with no data, and a
mismatched arity fails in cast with `encode length mismatch` rather than on
chain. `getWhitelistedOperatorsForCollection(address)` also reverts when no list
is configured, which is consistent with an all-zero policy.

## 6. Judging the claim flow

- Voucher claim (`claim(Struct, bytes signature)`): the backend signs
  `(wallet, credits, expiry)`. The user sends one transaction; no approval, no
  off-chain signature from the user.
- Check the frontend validates the payload before sending: wallet match, chainId
  match, contract match, credit count equals quantity, expiry is an integer. That
  validation is the only thing standing between a stale API response and a
  reverting transaction.
- The one risk worth naming is the signer key: if `claimSigner` is an EOA and it
  leaks, an attacker can mint the remaining supply. It still cannot touch user
  wallets.
