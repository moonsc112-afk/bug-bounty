# Verify an on-chain artifact claim, read-only

When a writeup backs a finding with "the payload lives on-chain", "the PoC mint
is live" or "the malicious metadata is immutable", read the accounts yourself.
A public RPC proves existence, ownership, bytes and dates in one call each, and
separates what the article proved from what it only asserted.

## What the chain can prove, and what it cannot

| Provable read-only | Not provable read-only |
|---|---|
| The account exists and who owns it | Whether the frontend sink still exists today |
| The exact bytes served as metadata (name, symbol, uri, description) | Whether the vendor fixed or only redeployed |
| Immutability (authority fields are null/absent) | Whether the report was filed, triaged or paid |
| Mint and metadata creation date | That the described impact was demonstrated on a victim |

## Solana: Metaplex metadata for a mint

The metadata account is a PDA of the Token Metadata program
`metaqbxxUerdq28cj1RbAWkYQm3ybzjb6a8bt518x1s`, seeds `b"metadata"`, program id,
mint bytes, bump. Find the bump by hashing down from 255 and keeping the first
result that is NOT a valid ed25519 point (on-curve rejection).

```python
import hashlib
p = 2**255 - 19
d = (-121665 * pow(121666, p-2, p)) % p
I = pow(2, (p-1)//4, p)

def on_curve(b):                      # ed25519 decompression test
    y = int.from_bytes(b, "little") & ((1 << 255) - 1)
    if y >= p:
        return False
    u, v = (y*y - 1) % p, (d*y*y + 1) % p
    x2 = u * pow(v, p-2, p) % p
    if x2 == 0:
        return True
    x = pow(x2, (p+3)//8, p)
    if (x*x - x2) % p:
        x = x * I % p
    return (x*x - x2) % p == 0

def metadata_pda(mint_b, program_b):
    for bump in range(255, -1, -1):
        h = hashlib.sha256(b"metadata" + program_b + mint_b + bytes([bump])
                           + program_b + b"ProgramDerivedAddress").digest()
        if not on_curve(h):
            return h
```

Base58 decode the mint, derive the PDA, then two `getAccountInfo` calls:

```python
rpc("getAccountInfo", [mint, {"encoding": "jsonParsed"}])     # decimals, authorities, supply
rpc("getAccountInfo", [meta_pda_b58, {"encoding": "base64"}]) # raw metadata blob
```

Metadata layout offsets, for reading the URI out of the raw blob: key(1) +
update_authority(32) + mint(32) + name(4+32) + symbol(4+10). So the URI length
is a u32 little-endian at **115** and the string starts at **119**. Strings are
zero-padded to their fixed width; strip `\x00`.

Then fetch the URI (often IPFS, Arweave or a paste host), parse the JSON, and
compare the claimed payload to the `description`/`name`/`symbol` fields byte for
byte. A `createdOn` or similar field inside that JSON dates the mint; compare it
with the article date to show when the artifact was actually made.

## EVM analog

- Existence and code: `eth_getCode` at the claimed address, on the chain named.
- Deployed vs source: fetch verified source and compare against the runtime
  bytecode, since a verified repo is not the deployed program.
- Event claims: `eth_getLogs` over the stated block range for the mint or
  transfer the writeup cites, and read the decoded fields.

## Judging patch state without attacking the target

Evidence that the app was **redeployed** (not that the bug was fixed):

- the bundle chunk hash quoted in the article now 404s;
- the new build uses a different chunk-naming scheme (random ids, not
  `NNNN.<hash>.js`);
- eagerly referenced chunks no longer contain the sink (`innerHTML`,
  `dangerouslySetInnerHTML`) at all;
- the indexer or REST route the article quotes answers 404 or 500 (moved or
  removed, not necessarily fixed).

Absence in the eager chunks is weak evidence, because component chunks load
lazily and the comments/metadata view is often one of them. Report "build
changed, sink not re-found, patch unverified" and stop there.

Never settle patch state by firing the stored payload at the live origin. A
benign `alert()` or a `document.title` marker is still script execution against
a third party's production site, outside any authorisation you hold. Static
reads only; ask the owner if the answer matters.

## Report shape

One table: artifact, address, owner or program, what the bytes say, and whether
the value matches the claim. Then one line per unverified half: patch status,
payout status, victim demonstration. Keep the verified half and the claimed half
in separate sentences so a reader cannot merge them.
