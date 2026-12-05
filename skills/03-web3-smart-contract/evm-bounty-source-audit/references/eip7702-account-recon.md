# EIP-7702 / smart-account surface recon

Use when a program scopes a wallet product's "user account" or "card account" contracts but the page names no repository or address, or when you must confirm which implementation live accounts actually use. The goal is to decide whether the account layer is custom surface or a stock audited dependency before spending audit time.

## 1. Enumerate live accounts from EntryPoint

- EntryPoint v0.7 canonical: `0x0000000071727De22E5E9d8BAf0edAc6f37da032`. v0.6: `0x5FF137D4b0FDCD49DcA30c7CF57E578a026d2789`.
- `UserOperationEvent` topic0: `0x49628fd1471006c1482da88028e9ce4dbb080b815c9b0344d39e5a8e6ec1419f`. The sender is the last 40 hex of `topics[2]`.
- `eth_getLogs` on the EntryPoint for a recent window, then dedupe senders. Twenty to fifty unique senders are a representative sample.
- Public RPCs often cap the block range. A 200k-block request can return HTTP 413; 1k to 10k per call works. An empty chunk is not proof of no events until the range is known to be served.

## 2. Read the account code

- `eth_getCode` on each sender.
- Code starting `0xef0100` plus a 20-byte address is an EIP-7702 delegation: the EOA delegates execution to that implementation.
- `0x` is a plain EOA, not an account. Proxy bytecode is a classic ERC-4337 account.

## 3. Find activation and the authorization

- Binary search the first block where the account has code, using `eth_getCode` at historical blocks. This needs an archive-capable RPC.
- Read the block's type-4 transaction. Its `authorizationList` carries the delegate address and chain ID; the sender is usually a bundler calling `handleOps`.
- The authorization is signed by the account, but anyone can submit it. The delegate address is the implementation to audit.

## 4. Identify the implementation before reading it

- `accountId()` selector `0x9cfd7cff` on a live account returns the framework string, for example `kernel.advanced.v0.3.3`. `entrypoint()` selector `0xa65d69d4` confirms the EntryPoint.
- Compare the runtime code at the same address on other chains. Same length with a different hash usually means the same contract with chain-specific immutables; a verified source at that address on any explorer names the upstream repo. Check another chain's explorer before decompiling an unverified implementation.
- Do not trust a repo found by search as the live implementation. Confirm from the account's delegation target and code, not from a project page or an unrelated account contract.

## 5. Decode the userops

- `handleOps` selector `0x765e827f`; the op tuple is `(address,uint256,bytes,bytes,bytes32,uint256,bytes32,bytes,bytes)` (PackedUserOperation). Decode with `eth_abi`.
- `execute(bytes32,bytes)` selector `0xe9ae5c53`; `mode[0]` `0x00` is single, `0x01` is batch. Single encoding is `target(20) + value(32) + data`.
- Signature length is the access-control signal. A 65-byte signature is the root EOA ECDSA signature. A longer or prefixed signature means an installed validator or session key. Sample 100 or more userops before concluding "no session keys".
- Count call targets and selectors. If every call is a plain token transfer to merchant or treasury addresses, the account is a hot wallet and the custom surface is the app/API, not the contract.

## 6. Verdict rule

- Stock dependency: `accountId()` matches an upstream audited framework, the implementation is deployed at the same address on several chains, and the sampled userops carry root-EOA signatures with plain token calls. Record the account layer as a verified negative and pivot to the app/API.
- Custom surface: the implementation differs from upstream (different length or selector set), or a non-standard validator, executor, or hook module is installed. That module is the audit target; read its selectors, storage and auth before pricing it.

## Tooling pitfalls

- 4byte.directory can return HTTP 403. Use the OpenChain lookup API: `https://api.openchain.xyz/signature-database/v1/lookup?function=<0xsel,...>&filter=true`.
- evmole in the installed package exposes `evmole.contract_info(code, selectors=True, arguments=True, state_mutability=True)`, not `evmole.abi`. `info.functions` carries selector, arguments and state mutability; `info.metadata` and `info.proxy` are also available.
- `cast` rejects a 32-byte padded address with `invalid string length`. Truncate to the last 40 hex characters before any call.
- A public RPC that cannot serve historical state makes the activation binary search converge near head. Treat "no code" on an old block as an endpoint artifact until an archive read confirms it.
- An account address may answer `accountId()` while its root validator is zero. In 7702 Kernel-style accounts that can be normal: the EOA key is the root and validations are installed later. Do not call root-validator zero "uninitialized" without reading a userop signature and the installed validations.
