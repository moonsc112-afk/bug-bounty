# Third-party transaction integrity

Use this when a wallet adapter gets a transaction from an aggregator, bridge, router or paymaster API instead of building it locally. The class is "the client trusts fields that decide where funds go".

## Trace the data path

1. Adapter calls an SDK method such as `getRate` or `buildTx`.
2. The SDK POSTs to the provider's API and returns the response body.
3. The adapter validates some fields and passes the transaction to `sendTransaction`.
4. The wallet signs. The router executes the calldata.

Read the SDK's `buildTx` implementation, not just the adapter. If it returns the HTTP body verbatim, every field in that body is attacker-controlled from the client's point of view.

## The verifier checklist

An adapter that checks only a subset is the finding. List every field it does check, then compare with what the router needs:

| Field | Why it matters |
|---|---|
| `to` | must be the pinned router, not any contract |
| selector | must be one of the swap functions the adapter supports, not an arbitrary call |
| `beneficiary` / `receiver` | the output recipient; the API is instructed to set it to the user, so verify it did |
| `fromToken`, `toToken` | a route to a different token can still pass an amount check |
| `fromAmount` | must not exceed the quoted and approved amount |
| minimum output / `minAmountOut` | must be at least the user's slippage bound |
| deadline | must be present and reasonable |
| `value` | must equal the input amount when the input is native, zero otherwise |

`to`, hex shape and `value` are not enough. A calldata that calls the right router with the right value and a different beneficiary passes all three.

## The misleading guard

Common partial verifier:

```js
if (tx.to.toLowerCase() !== PINNED_ROUTER) throw new Error('wrong router')
if (!/^0x[0-9a-f]{8}(?:[0-9a-f]{2})*$/i.test(tx.data)) throw new Error('malformed calldata')
if (BigInt(tx.value) !== expectedValue) throw new Error('wrong value')
return { to: PINNED_ROUTER, data: tx.data, value: expectedValue }
```

It rejects wrong router, wrong value and malformed hex while accepting any beneficiary, token or amount inside `data`. If the adapter also passes `receiver: user` to the API, the intent to bind the recipient is visible but unverified. Report the missing decode, not the absence of a verifier.

## Approval enabler

A swap usually requires an approval to the router first. Check whether the approval is exact or unlimited, and whether the spender is asserted. An unlimited approval turns a redirected calldata into a full-balance loss; an exact approval limits it to the swap input.

## Proof shape

Do not reimplement the verifier. Use `templates/js-method-harness.mjs` to run the real method body with the imports stubbed, then produce:

- accepting case: correct router, correct version, correct value, calldata with an attacker address in the args;
- negative control: wrong router, wrong value, malformed calldata, wrong version, each must throw;
- output: JSON with `ACCEPTED` or `REJECTED` and the reason, plus a boolean showing the attacker bytes survived.

A clean run shows the check works for what it covers and not for the field that matters.

## Triage wording

The program may treat the third-party API as trusted and downgrade the report. Frame it as an integration check:

- quote the adapter line that passes `receiver` to the API and the line that accepts the response;
- quote the SDK line that returns the HTTP body verbatim;
- name the exact missing assertion (`beneficiary == receiver`);
- state the threat model plainly: compromised or malicious provider response, or a TLS-level break;
- do not claim the provider was attacked.

If the program's scope excludes third-party services but includes their integration, this is an integration finding. If it excludes both, park it as a hardening note.

## Detection grep

```bash
grep -rn "buildTx\|getRate\|ignoreChecks\|beneficiary\|receiver" src/ | head -50
grep -rn "toLowerCase() !==\|startsWith('0x')\|CALLDATA_PATTERN\|calldata" src/ | head -50
```

A verifier that only compares `to` and a regex is the lead. Read the method to see whether it decodes.
