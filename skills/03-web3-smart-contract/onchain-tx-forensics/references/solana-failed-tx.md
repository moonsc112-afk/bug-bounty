# Failed Solana transactions

Same goal as the EVM path: identify the failing frame, prove the cause, and keep the finality trap in view.

## 1. Find failures

`getSignaturesForAddress` returns `err` per signature; filter non-null.

```bash
curl -s https://api.mainnet-beta.solana.com -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"getSignaturesForAddress","params":["<program-id>",{"limit":40,"commitment":"confirmed"}]}'
```

Aggregators and routers fail often by design (routing and slippage), so a double-digit failure rate across the last few dozen signatures is normal, not an exploit signal.

## 2. Fetch the failing one

`getTransaction` with `encoding: jsonParsed` and `maxSupportedTransactionVersion: 1`. Version 1 transactions exist on mainnet; sending `0` returns JSON-RPC error `-32015` naming the required value.

```bash
curl -s https://api.mainnet-beta.solana.com -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"getTransaction","params":["<sig>",{"encoding":"jsonParsed","maxSupportedTransactionVersion":1,"commitment":"confirmed"}]}'
```

## 3. Read the failure

- `meta.err` shape: `{"InstructionError": [<index>, {"Custom": <n>}]}`. The index is the top-level instruction that failed; map it to `transaction.message.instructions[index].programId` to identify the program.
- Custom numbers are per program. `0x1771` is 6001 decimal; what 6001 means depends on that program's error enum or IDL. Jupiter v6 commonly maps 6001 to slippage tolerance exceeded, and that still needs checking against its enum before it goes into a report.
- The log tail names the frame: `Program <id> consumed X of Y compute units` then `Program <id> failed: custom program error: 0x1771`. A `success` line after an inner frame means the error came from a different invocation.
- `meta.logMessages` interleaves `invoke [depth]`, `consumed X of Y compute units`, `success` or `failed`, and `Program data:` lines. Read from the bottom up.
- `meta.computeUnitsConsumed` and `meta.fee` are transaction-level numbers; the fee is charged even on failure.
- State changes from earlier instructions are rolled back, including token transfers shown in `innerInstructions`. Only the fee is final.

## 4. CLI equivalents

`solana confirm -v <sig> --url mainnet-beta` prints the same logs, and `solana logs <program-id>` streams live ones. Prefer the RPC call for evidence, because it captures the exact request and response in one file.

## 5. Pass gate

Same five questions as the EVM path: which frame failed, whether the cause was input, state or time, compute left, which logs are not final, and whether any inner failure was swallowed.
