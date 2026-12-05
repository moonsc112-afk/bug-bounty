# BoringVault Merkle leaf reconstruction

Use when a `ManagerWithMerkleVerification` protects a BoringVault and a decoder review claims an address argument is not leaf-bound. Reconstruct the actual live leaf instead of arguing from the decoder source alone.

## Model

- `manageRoot[strategist]` is the root currently enforced by the manager.
- Leaf: `keccak256(abi.encodePacked(decoder, target, valueIsNonZero, selector, packedArgumentAddresses))`.
- `valueIsNonZero` is one byte: `0x01` when the value is non-zero, `0x00` otherwise. The actual value is not in the leaf.
- `selector` is the first four bytes of `targetData`.
- `packedArgumentAddresses` is the ABI-encoded `bytes` returned by calling the decoder with `targetData`.
- If `targetData` is a drone call, append `DroneLib.extractTargetFromInput(targetData)` before hashing, exactly as the manager does. Omitting this makes a valid drone leaf fail.
- Proofs use sorted-pair hashing: `keccak(min(h, sibling) ++ max(h, sibling))`.

## Procedure

1. Read the live root: `cast call <manager> "manageRoot(address)(bytes32)" <strategist> --rpc-url <rpc>`.
2. Read `ManageRootUpdated(address indexed strategist, bytes32 oldRoot, bytes32 newRoot)` logs and record the block that set the current root.
3. Pull recent `manageVaultWithMerkleVerification` transactions for the manager from the chain explorer. Cache the raw input; the API usually caps at the latest 50 transactions, so older roots may have no calldata.
4. Keep transactions from the strategist whose root is being checked and with a block at or after the root-set block.
5. Decode calldata with the manager signature:

   `manageVaultWithMerkleVerification(bytes32[][],address[],address[],bytes[],uint256[])`

   `cast calldata-decode "manageVaultWithMerkleVerification(bytes32[][],address[],address[],bytes[],uint256[])" "$CALLDATA"`

   Array order is `manageProofs`, `decodersAndSanitizers`, `targets`, `targetData`, `values`. Every array has one entry per action.
6. For each action, staticcall the decoder with its `targetData` and decode the returned `bytes`. On a BoringVault decoder the function selector on the decoder is the same as the target selector.
7. If the decoder call reverts, check for mutable decoder configuration before giving up. Example: `OneInchOwnedDecoderAndSanitizer` stores `oneInchExecutor` in slot 1; an executor change after the transaction makes old calldata revert with `InvalidExecutor`. Find the `OneInchExecutorSet` event before the transaction block and retry with a state override:

   ```python
   override = {decoder: {"stateDiff": {"0x" + "0" * 63 + "1": "0x" + "0" * 24 + old_executor[2:].lower()}}}
   eth_call({"to": decoder, "data": target_data}, "latest", override)
   ```
8. Rebuild the leaf, append the drone target when present, hash, and verify against the root with the proof. If it verifies, the leaf is authentic and the bound-address set is known.
9. Compare the bound addresses with the address arguments in `targetData`. A missing argument is only a candidate when an unprivileged caller can reach the path; strategist or manager execution is a trusted-role carve-out.

## Pitfalls

- A proof that fails against the current root may simply belong to an earlier root. Check the `ManageRootUpdated` block before calling the leaf invalid.
- Do not hash the actual `value`, the full `targetData`, or the proof. Only the one-byte non-zero flag and the four-byte selector enter the leaf.
- A decoder can return an empty address list by design (`ConvexFX.transferTokens`, `HyperLend.claim`). Empty packed data is still a valid leaf input, not automatically a bug.
- Explorer pagination is the usual reason a root cannot be reconstructed. Count three buckets separately: verified, unverified with calldata, no calldata in the window. Never fold the last bucket into a pass. After one full pagination pass, stop: a root with no manage transaction from that strategist is provisioned but unused, and an archive key will not create calldata.
- Use `eth_call` state overrides only for replay. They are not a claim that the live config is wrong.
- Verify one leaf with a deliberately wrong proof or wrong value flag as a negative control before trusting a batch run. A verifier that accepts everything is worse than no verifier.
