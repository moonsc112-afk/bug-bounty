# Verifying the external premise of a payload finding

Use when a finding depends on a value inside an on-chain payload that an external
service consumes (sequencer, relayer, bridge, fee API, keeper). A local harness and
a fork PoC prove the encoding. They do not prove that the external service accepts
the value.

Worked shape: a payload builder encoded a caller-supplied `usdc_fee` while
reporting a zero withdrawal fee, so the on-chain half looked like a repeatable
drain. The destination enforced its own fee quote and returned 0 for the account
the contract actually uses, which made the attack unreachable.

## Step 1. Split the claim

Write two lines before touching the PoC:

- On-chain half: which contract, which function, which field, proven by which test.
- External half: which actor consumes the field, and under which rule.

If the external half cannot be named, the finding is a code note, not a loss claim.

## Step 2. Find the service's own validation rules

Start from its docs error table and search for the rejection that governs your field:

- grep the docs or generated reference for `invalid <field>`, `use the .* endpoint`,
  `must equal`, `minimum`, and the field name itself.
- The exact business error string is the terminal evidence. Example: an error code
  defined as `"invalid transfer fee: use the fee from the transfer fee endpoint"`
  means the field is a quote, not a free choice.
- If the service is open source, read the validator; if not, the error table plus the
  quote endpoint is the strongest available evidence.

## Step 3. Query the live quote or policy endpoint for the real account

Do not test a random account. Call the endpoint with the account index, address, or
ID that the contract itself uses, and with the destination if the API takes one:

```
GET https://<service>/api/v1/<quoteEndpoint>?account_index=<contract account>&to_account_index=<destination>
-> {"transfer_fee_usdc": 0}
```

Sample several accounts to learn whether the quote is global or per account. A zero
quote for the contract's account plus a non-zero quote elsewhere proves the field is
account-dependent, which strengthens the kill: the attacker cannot pick a different
account because the payload builder is keyed to the contract's own account.

## Step 4. Sample production usage

The protocol's own logs show whether the exploitable value is ever used.

```
topic=$(cast keccak "EventName(bytes32,bytes,bytes32[])")
eth_getLogs {address, fromBlock, toBlock, topics:[topic]}
```

- Chunk to 500 or 1000 blocks. RPCs commonly answer a wider range with
  `response size exceeds limit`; that is a range problem, not a dead end.
- Event data with dynamic members is `(bytes, bytes32[])`: read the first word as the
  payload offset, then the length word, then the payload body. Do not assume the
  payload starts at data[0].
- Payload struct layouts differ per builder or chain. Filter on an identity field
  (account index, chain id, builder address) before decoding other fields, or the
  numbers are noise from unrelated payloads.
- Report the population and the value distribution: `46 Lighter payloads, usdcFee
  distribution {0: 46}` is a kill. One crafted request is not a sample.

## Step 5. Follow the value to its beneficiary

If the forced value is paid to the external service rather than to the attacker, the
result is value destruction, not theft. A program that pays loss of funds will read
that as griefing. Name the beneficiary explicitly in the impact sentence.

## Step 6. Prove the code did not change

For a draft whose PoC is pinned to an older block, hash the deployed code at the pin
and at the head:

```
eth_getCode <address> <pinBlock>  -> sha256
eth_getCode <address> <head>      -> sha256
```

Identical hashes prove the PoC still executes the same bytecode. This re-validates
the on-chain half only; it does not revive a failed external premise.

## Step 7. Verdict and ledger

- Premise fails: close the lane. Do not submit a downgraded version unless the
  residual is an independent code-correctness defect with its own impact.
- Premise holds: keep the finding and quote the quote value, the population, and the
  beneficiary in the report.
- Record in `bounty-target-verdicts`: the exact rule that kills it (error code plus
  quote), the population sampled, and the reopen condition (quote changes, new
  builder, new account). Without a reopen condition, a later session re-derives the
  same dead end.

## Pitfalls

- A quote endpoint that returns HTTP 400 for an account usually means the account does
  not exist. It is not evidence about the fee.
- `block-height/{h}` style endpoints often return a bare string, not JSON. Use a text
  fetch for those and JSON for everything else.
- Do not present the external rule as proven if you only read docs. Quote the live
  endpoint value alongside it; docs and deployment drift.
