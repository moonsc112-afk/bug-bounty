# Transfer a method pattern into a smart-contract PoC harness

Use when a shared writeup, essay, or method-guide article describes a test discipline that might apply to EVM or Solana bounty work. The article is a source of patterns, not evidence of a finding and not proof of any payout figure.

## Gate before adapting

- Read the local scope file first. Do not probe a live target to decide whether the pattern applies; write the invariant in one sentence and test it in a local harness.
- Search the existing harness tests for the same class before adding anything. If the class is already covered, record it as closed ground with its conditions instead of presenting a new discovery.
- Write the contract of "done" before the test: what value would change, which account or signer would change it, and what exact output proves the change.

## Map the three verdicts into the PoC ledger

| Source verdict | Ledger status | Rule |
|---|---|---|
| `CONFIRMED` | candidate finding | Needs a planted-bug FAIL and a quantified loss-of-funds impact before it can become `holds` |
| `DISPROVEN` | `holds` only after `red` | It means this test did not demonstrate access, not that the control is correct; keep the test conditions beside the row |
| `UNRESOLVED` | `unproven` | The experiment could not answer the question; never promote it to `holds` or describe it as secure |

A malformed configuration that the code rejects belongs in closed ground, not in the `CONFIRMED` row. A rejected exploit claim is disproven for that configuration only; say so explicitly.

## Absent case and validation split

- Test the absent case as well as the wrong value. Missing field, missing signer, missing flag, missing threshold, and uninitialised state often reach paths that a wrong value never does, because a wrong value gets a clean denial while an absent one skips the check.
- Separate the generation half from the validation half. A factory or setup path that accepts duplicate entries, a zero threshold, or an unsigned descriptor is a configuration footgun until the verification path turns it into an exploitable state. Label the two halves separately and do not merge a permissive generation result with a different validation result.
- For a signed or encoded client-carried value, ask two separate questions: is a signature or checksum present, and is it actually verified. A controlled mutation that is accepted only proves the request was not rejected; it does not prove the mutated value was trusted. Show the protected value or state change coming back.

## Control-field chain: weak writer, privileged reader

Source pattern: a medium write primitive plus a recovery or reset flow that trusts the written field. The invariant: a field that decides funds or authority must not have a writer whose authorization is weaker than the flow that later reads it.

Apply in order, stop at the first failure:

1. List every writer of control fields: owner, guardian, recovery, sequencer, verifier, endpoint, linked signer, fee collector, withdraw pool, insurance, oracle.
2. Compare sibling guards. Two paths to the same field must require equivalent authorization. A user-signature path, an `onlyEndpoint` path, and an `onlyOwner` path must not meet on the same field without a re-check.
3. Trace the reader. Find the flow that spends funds or grants authority from the field, and check whether it re-verifies who wrote it, or whether the value it authenticates is the value it executes.
4. Test the absent case. Deleted signer, zero address, missing field, empty index, and default state often skip the check that a wrong value would hit.
5. Gate on impact. Require a balance change, a signing right, or an admin capability. Revert-only, DoS, or cosmetic effects stay as notes.

If the only writer is a trusted role, read the program rules before investing: a finding whose only actor is the sequencer, admin, or oracle may be excluded even when the code path is real.

## Build the triad as runnable assertions

- Positive control: a call that is legitimately allowed, carrying a marker planted before the run, with an assertion that the marker or expected signer is recovered.
- Negative control: a resource or state that does not exist, establishing what "nothing here" looks like in the local harness.
- Test: the path that should not be reachable, with one variable changed from the positive control.
- Compute the verdict from test output, not from prose. Run the local harness with a single targeted command such as `forge test --match-path test/<name>.t.sol -vv`, hash the source files, and put the command, verdict table, and failures in `REPORT.md`.
- When no candidate survives the gate, still write the report with an explicit no-submit verdict and the reason per candidate. Do not stop at a chat answer that says nothing was found.

Keep the written artifact in the operator's register and free of em-dashes and unintended CJK characters.

## Parser differential: verifier authenticates A, executor consumes B

Source pattern: SAML XML Signature Wrapping (XSW). The XML signature library
verifies a valid signature on one Assertion node, while the application
controller runs an unanchored XPath and reads the first Assertion in the
document. The signed node stays intact at the bottom, the forged node sits
above it. The signature is real, the identity is not. OWASP documents the class
and traces it to the 2012 USENIX paper "On Breaking SAML"; CVE-2017-11427 is
one concrete implementation failure.

The invariant: the exact object the verifier authenticated must be the exact
object the business logic consumes. Every field that changes execution must be
bound into the signed digest, the domain separator, and the nonce.

### Where it appears on chain

1. Permit and meta-transactions. `ecrecover` or `isValidSignature` checks a
   hash of one struct, while the executor decodes `to`, `value`, `data` and
   `nonce` from calldata or a second struct. If the digest does not cover the
   executed fields, the signature authorizes a different call.
2. EIP-1271 smart wallets. The wallet returns the magic value for `hash`, but
   the caller executes a different call or trusts `_msgSender()` from a
   forwarder that appended different calldata. Bind the hash to the exact
   `(target, value, data, nonce, chainId)` tuple.
3. Cross-chain messages and oracles. A proof or signed report authenticates
   payload A, while the executor decodes payload B or reads a different field
   or round. Compare the verified root or hash with the exact bytes passed to
   the handler.

### Foundry transfer test

- Positive control: the owner signs `(owner, target, 1, nonce 0)` and the same
  tuple executes. The target records the transfer.
- Test: the owner signs the benign tuple, the attacker submits the same
  signature with `(attacker, 100)`. The vulnerable path verifies the signature
  over the benign blob but executes the unsigned blob.
- Negative control: the fixed path hashes the exact executed blob before
  recovery, so the same mismatch reverts.
- Verdict: `CONFIRMED` only when the vulnerable path moves value or changes
  state and the fixed path rejects the same bytes. A revert on the fixed path
  is the control, not a finding.

Runnable template: `E:/audit/_templates/parser-differential.t.sol`. It has no
forge-std dependency: a minimal `Vm` interface supplies `sign` and `addr`.
Verified with `forge test -vv`, two passing tests.

### Validation bar

- Show the value or state change, not just a successful call.
- Show the fixed path rejects the same bytes.
- State the exact hash preimage and every field it covers.
- For `ecrecover`, check `s` malleability and accepted `v` values; use
  OpenZeppelin ECDSA in the PoC when the target does.
- For EIP-1271, check the magic value and that the hash matches the executed
  call, not a sibling call.
- If the target already binds every field, record it as closed ground. A
  signature that is present but not verified is a separate pattern, not this
  one.
