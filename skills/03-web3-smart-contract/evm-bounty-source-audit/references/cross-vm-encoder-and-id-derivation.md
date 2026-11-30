# Cross-VM encoder and id-derivation checks

Load when a target derives token ids or virtual addresses from `(chainId, currency)`,
or hand-rolls transaction bytes for another VM (Bitcoin, TON, Hedera, XRP, Tron,
Lighter, Atlas, Gateway). These checks separate a primitive observation from a
payable finding.

## 1. Packed id and alias collisions

`keccak256(abi.encodePacked(chainId, currency))` with a dynamic string and
dynamic bytes is ambiguous: `("1", 0x30 || account)` and `("10", account)`
hash the same. A primitive collision is not a finding. Build the live registry
set first.

- Chain ids: the supported-chains API plus every deployment/inventory file.
- Currency length per VM family. Typical: EVM 20, Solana/Sui/TON 32, Bitcoin
  native sentinel 20, Lighter 16, Hedera 4, XRP 20, Tron 20 or 21. Read each
  builder's own length check, do not assume.
- Enumerate prefix pairs `(A, B)` where `B = A + s`. A collision needs
  `len(currA) - len(currB) = len(s)`, and the suffix bytes must be a valid
  prefix of `currA` (for an EVM address any 20-byte value is syntactically
  valid; for a mint any 32 bytes is a valid pubkey).
- Keep only pairs whose delta matches a currency-length difference between the
  two VMs. Equal-VM pairs (both EVM) can never collide because the slug lengths
  differ while the currency lengths do not.
- Check the alias path too. A spender alias is usually
  `generateAddress("relay", 20-byte sender)`; a collision needs another
  registered chain id that is a prefix of `"relay"`, which the registry
  usually does not contain.
- Liveness: the token id is global on the hub, but a retired chain is only
  withdrawable while an allocator that has its payload builder registered still
  holds `OPERATOR_ROLE`. Check `hasRole(OPERATOR_ROLE, oldAllocator)` and
  `payloadBuilderCounts(chain)` before treating a retired-chain collision as
  live.

Outcome to record: a table of prefix pairs, deltas, currency lengths and the
verdict. No matching pair means theoretical, lowest likelihood tier, not
payable. The class becomes live the day a pair with the right delta is added,
so keep the table with the engagement notes.

## 2. Differential-test hand-rolled encoders

Compare signed bytes against the canonical serializer, not field names or a
re-implementation of the same code.

| Builder | Reference |
|---|---|
| Bitcoin BIP143 | independent Python or bitcoinjs; sweep 1..N inputs |
| TON | `@ton/core` cell hash |
| Hedera | `@hashgraph/sdk` bodyBytes |
| XRP | `ripple-binary-codec` encodeForSigning |
| Tron | `ethers` TypedDataEncoder |

- A known-answer vector plus an input-count sweep catches padding and memory
  overrun bugs that a single vector misses (for example an `mstore` that writes
  past a `bytes` allocation but is never hashed).
- The negative is valid only with a field table: every field that reaches the
  wire, whether it is inside the signed digest, and the `file:line` that
  commits it. Any field outside the digest is a candidate.
- Do not re-derive the destination transaction format from the builder. If the
  builder's own comment says it must match an SDK format, test against that
  SDK.

## 3. Builder vs destination consumer release skew

A payload builder and the contract that consumes its payload can be different
releases, or live in different repos. Pull the verified deployed consumer and
compare struct layout before claiming a mismatch is exploitable.

- Sourcify v2 returns the full source set without a key:
  `https://sourcify.dev/server/v2/contract/<chainId>/<address>?fields=all`.
  Read `sources` (path to content), `compilation.compilerVersion`, and
  `creationMatch`/`runtimeMatch`.
- A builder at repo HEAD with an extra field (a commitment hash) against an
  older consumer decodes that field as the next parameter. The digest and the
  call normally diverge, so the transaction reverts: liveness, not arbitrary
  execution. Price it as freeze/DoS and check the program's fund-loss clause.
- Before claiming arbitrary calldata execution, confirm whether the consumer
  hashes the supplied calldata or trusts a committed hash. A consumer that
  computes `keccak256(suppliedData)` and executes that same data is safe, even
  if the builder also carries a hash field.

## 4. Live role enumeration under privileged-role clauses

When the program makes owner/operator/solver/oracle paths ineligible, enumerate
who holds the role before declaring a seam open or closed.

- `cast call <hub> 'hasRole(bytes32,address)(bool)' <roleHash> <addr>` for every
  known contract, the owner, and old deployments that may still be live.
- Grep the repo for callers of the grant function (`setOperatorFor`,
  `grantRole`): a role-holding contract with no path from attacker input into
  the grant closes the seam; an owner EOA holding the role is admin risk and
  caps at the lowest tier.
- Record the block number of the reads. A role can change between sessions.

A code path that is only reachable by a role holder is not a finding, but the
review of every holder's own entry points is still required: one holder that
forwards caller input into the grant turns the whole gate into a false negative.
