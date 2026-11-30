# Signing paths: EIP-7702, ERC-4337, approvals

Use this when the wallet is an EVM account abstraction wallet, or when the target builds user operations rather than plain transactions. The checks are ordered by how often they decide whether funds can be redirected.

## EIP-7702 authorization tuple

The authorization is `(chain_id, address, nonce, y_parity, r, s)`, signed by the EOA. The delegatee address is the code pointer the EOA will execute.

Check each field at the point the client signs:

| Field | Safe behavior | Failure mode |
|---|---|---|
| `chain_id` | taken from the provider or config, never 0 | `0` is valid on every chain, so the delegation can be replayed on chains the user never intended |
| `nonce` | the authority's pending nonce, read immediately before signing | a stale nonce makes the auth invalid; a reused nonce lets an old authorization race the new one |
| `address` | a pinned implementation, cross-checked against the selected EntryPoint version | an arbitrary config value delegates the EOA to attacker code |
| signature | produced by the owner signer, never by a remote service | a remote service that supplies `y_parity/r/s` can substitute its own auth |

The userOp hash binds only the delegatee address for 7702 (the auth tuple itself is not in the hash in v0.8). That is expected, not a bug: the address is the field that decides which code runs. Verify the hash builder uses the auth address, not `factory` alone.

Do not report "authorization replay" without checking the chain id and nonce source. Competent SDKs populate both from the provider and reject chain id 0 before signing.

## ERC-4337 userOp signing

- Build the typed data from the local userOp, with the domain `{ name: 'ERC4337', version: '1', chainId, verifyingContract: entryPoint }`.
- For v0.8 and v0.9 the EIP-712 digest must equal the EntryPoint `userOpHash`. The `PackedUserOperation` fields are `sender`, `nonce`, `initCode`, `callData`, `accountGasLimits`, `preVerificationGas`, `gasFees`, `paymasterAndData`.
- v0.9 may strip a trailing paymaster signature from `paymasterAndData` before hashing. Confirm that the stripping matches the spec; a wrong strip changes the digest and the signature fails, while a missing strip can make the paymaster signature part of the user's commitment.
- A client that accepts an already-signed userOp should broadcast it, not re-sign it. Check that the accepted object is not treated as a plain transaction.

## Paymaster and bundler responses

Safe shape: the client builds the userOp, sends it for a stub, estimates gas, requests the final paymaster data, and merges only `paymaster`, `paymasterData`, `paymasterVerificationGasLimit` and `paymasterPostOpGasLimit` onto its own copy.

Unsafe shape: the response replaces the userOp object, or the client signs `response.userOperation` without comparing `sender`, `nonce` and `callData` to the local request. A malicious or compromised paymaster then changes the destination and the user signs it.

Also check:

- The final paymaster address equals the spender of the token approval. A mismatch means the approval went to one contract and the userOp to another.
- The approval amount is exact or bounded, not `MaxUint256`. Some SDKs estimate with a max approval, then replace it with `tokenCost * multiplier` in the final callData; verify the replacement happens before signing.
- Tokens that require an allowance reset (USDT-like) get `approve(0)` before the non-zero approval, and in the right call order.

## Quote cache and nonce lanes

A cached quote is a prebuilt, sometimes paymaster-signed userOp. It is safe only when:

- the cache key covers every field that changes the built op: `to`, `value`, `data`, sponsor mode, paymaster token and address, sponsorship policy, nonce key, delegation address;
- the entry is deleted on use and expires quickly;
- the on-chain nonce is re-read and compared before reuse.

Nonce lanes: a parallel mode returns a full uint256 nonce with a random 192-bit key shifted into the high bits. Check the shift and the range. A key passed to an RPC that encodes it as uint192 must not already be shifted.

## Plain transaction checks

- `approve` to an arbitrary spender is a caller feature, not a bug. The bug is an approval the caller did not intend: a default spender, a spender taken from a remote response, or a max approval hidden behind a helper.
- Fee ceilings apply to the operation that is signed. A max-fee check after signing, or only on the preview path, is not a check.
- A signed userOp or authorization that is never broadcast still exists in memory; report only if the code exposes it or logs it.

## Refuted patterns, do not re-derive

These look alarming and are usually correct in a well-built SDK:

- 7702 auth with a chain id from config, nonce from the pending nonce, and an explicit rejection of chain id 0.
- Paymaster flow that mutates a shallow copy and merges only paymaster and gas fields.
- Token approval computed as `tokenCost * multiplier` with a spender assertion and a zero reset.
- A quote cache keyed on the serialized tx plus paymaster config, deleted on use, with an on-chain nonce comparison.
- A lock that disposes the wallet service and deletes the session map entry, with a guard that throws when the wallet is absent.
- A wallet name sanitizer that allows only `[A-Za-z0-9_-]` and requires the sanitized value to equal the input.

State each refutation with the file and line that proves it, and move on.
