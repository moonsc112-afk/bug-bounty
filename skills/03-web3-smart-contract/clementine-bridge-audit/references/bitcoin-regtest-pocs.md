# Bitcoin regtest PoCs for bridge claims

Use when a Clementine/Citrea contract or Rust check depends on Bitcoin consensus behaviour that cannot be proven by a Foundry test alone. Two patterns cover most cases: taproot control-block validation and sighash output binding.

## Portable Bitcoin Core

Download the Windows zip from `bitcoincore.org`, verify the SHA256 against `SHA256SUMS`, unzip, and run a throwaway regtest node:

```bash
E:/tools/bitcoin/bitcoin-28.1/bin/bitcoind.exe -regtest \
  -datadir=E:/audit/<target>/regtest-data -server \
  -rpcuser=u -rpcpassword=p -rpcport=18443 \
  -fallbackfee=0.0001 -txindex -listen=0
```

Create a wallet and mine 101 blocks before spending. Stop the node with `bitcoin-cli ... stop`; do not leave it running.

## Taproot control block: valid vs mutated

Build a P2TR output with an `OP_TRUE` leaf so the valid spend needs no signature:

1. Use internal key `G` and leaf script `0x51`.
2. `tapleaf = tagged_hash("TapLeaf", 0xc0 || 0x01 || 0x51)`.
3. `tweak = tagged_hash("TapTweak", Gx || tapleaf)`.
4. `output = G + tweak*G`; take the x-only coordinate.
5. Control block = `0xc0 | parity` followed by the 32-byte internal key. For a single leaf the length is 33 bytes.
6. Get an address with the descriptor `rawtr(<output_x>)`: run `getdescriptorinfo` first to obtain the checksum, then `deriveaddresses "rawtr(<x>)#<checksum>"`.
7. Fund the address with `sendtoaddress`.

Spend with witness `[OP_TRUE script, control block]`. Serialize the segwit transaction manually:

```text
version 02000000
marker/flag 0001
vin count 01
prev txid little-endian, vout little-endian, scriptSig length 00, sequence ffffffff
vout count 01
value little-endian, scriptPubKey length and bytes
witness count 02
  01 51
  21 <control block>
locktime 00000000
```

The witness section comes before the locktime. Passing it after the locktime produces `TX decode failed`.

Validate both versions with `testmempoolaccept`, not only `sendrawtransaction`:

```bash
bitcoin-cli ... testmempoolaccept '["<hex>"]'
```

Expected result: the correct control block is `allowed: true`; flipping the parity byte produces `mandatory-script-verify-flag-failed (Witness program hash mismatch)`.

Contract implication: `Bridge.deposit` uses only `controlBlock[1] & 0xFE` and ignores the Merkle path and parity. A mutated control block can pass the contract if the wtxId is supplied through a zero-depth light-client root, but it cannot be mined by Bitcoin. Report the contract gap only with a real-block inclusion argument; otherwise it is parser laxness, not a bounty finding.

## SIGHASH_NONE output redirection

Use this to prove that a payout signature type does not bind the output.

1. Fund a taproot key-path UTXO in a regtest wallet.
2. Build a PSBT spending that input to the intended payout output.
3. Sign with a deliberately weak type:

```bash
bitcoin-cli ... walletprocesspsbt "<psbt>" true "NONE|ANYONECANPAY" true true
```

4. Decode the signed transaction, replace output 0's value or script, and re-serialize the transaction without touching the witness.
5. `testmempoolaccept` the modified transaction. If it returns `allowed: true`, the signature does not commit output 0.
6. Broadcast and mine the modified transaction only if you need the stronger end-to-end evidence.

Use this when reviewing `Operator::withdraw`. The internal function verifies with `in_signature.sighash_type` and does not require `TapSighashType::SinglePlusAnyoneCanPay`, but every reachable withdrawal RPC calls `parse_withdrawal_sig_params`, which rejects every other type at `rpc/parser/operator.rs:199-205`. The aggregator, operator RPC (public and internal), and verifier RPC all use it. Treat the function-level gap as defense-in-depth, not an exploit. The PoC is still valuable to prove that `SIGHASH_NONE` and `SIGHASH_NONE|ANYONECANPAY` leave output 0 unbound, but do not report it without showing a reachable caller that bypasses the parser. A user signing an unsafe type is a precondition; say so explicitly instead of presenting it as unconditional theft.
