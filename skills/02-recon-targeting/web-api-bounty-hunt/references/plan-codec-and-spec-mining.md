# Plan-codec surfaces, cross-surface parity, and spec-driven mining

Use when a web/API target hands an integrator an executable plan (swap calldata, a signed payload,
MCP tool output) or publishes an OpenAPI spec. Both cases replace blind fuzzing with a matrix.

## 1. The plan-codec binding matrix

A codec takes two inputs: the caller's `request` object and a proof produced elsewhere (an
`eth_call` result, a server-side quote, a signed attestation). The payable class is "the plan
executes something other than what was asked", so test the binding, not the format.

1. Collect one valid `(request, proof)` pair from the target's own prepare step.
2. Mutate exactly one field of `request` and re-send with the unchanged proof.
3. Require a named 4xx mismatch code (the codec's own `exact_mismatch`, `result_mismatch`,
   `pool_unverified`, `decode_failed`), not a generic 500. A 200 with calldata is the candidate.
4. Read the encoded output and confirm it carries the caller's own recipient, token, amount and
   minimum. Record the field map: bound fields versus caller-chosen fields.

A field the scope lists as caller-chosen (recipient, slippage, deadline, pair) is not a finding when
it stays free; say so explicitly instead of filing it.

Composition rules are worth stating as verified properties: a minimum that is `max(user minimum,
intrinsic floor, protocol floor)` can only be raised, never lowered, and is a design note, not a bug.
Test it with a small matrix of (slippage, user minimum) values and show the encoded minimum never
falls below the request.

## 2. Cross-surface parity

Run identical inputs through every surface the same integrator can reach (REST endpoint, hosted MCP
tool, published SDK) and compare **field by field, never by hash**.

- A deterministic byte trailer appended by one surface (an annotation tag of a few dozen bytes) makes
  `keccak(calldata)` differ while every ABI-decoded field matches.
- Prove a suspected byte difference inert by executing both variants in one simulated block: identical
  results mean the trailer is cosmetic, and the finding is the difference in semantics, not the bytes.
- Registry/ABI/registry-listing parity matters too: two surfaces naming different contract addresses
  or different function sets for the same chain is the steering primitive, not a formatting drift.

## 3. Quote-versus-execution simulation (EVM-backed API)

When the plan is calldata for a deployed contract:

1. Pin one block for everything: prepare, the `eth_call` proofs, decode, and the simulation.
2. Simulate from a fresh address whose token balance and allowance are set by JSON-RPC state
   override. WETH9 storage: `balanceOf` at slot 3, `allowance` at slot 4, both keyed by
   `keccak256(abi.encode(key, slot))` (allowance nests: `keccak256(abi.encode(spender, keccak256(abi.encode(owner, 4))))`).
3. Compare the contract's return value against the quoted output and its minimum.
4. If the simulation reverts while the quote looked fine, suspect staleness first: a route quoted a
   few thousand blocks earlier fails its floor and reads as a bug. Re-pin both to one block before
   drawing a conclusion.

## 4. Spec-driven parameter mining

1. Build the baseline from the spec's required parameters; a baseline that returns 404 or a
   validation error invalidates the whole arm, so validate it (status 200 and expected shape) first.
2. Add one candidate per request, compare status plus body hash, and re-send every hit twice.
3. Separate documented from undocumented: a hit on a parameter the spec already lists is expected
   behavior.
4. Treat refusals as evidence: a named error such as `rpc_not_accepted` proves the endpoint enforces
   a boundary instead of silently ignoring the field.

Traps that produced false results:

- `ffuf -fs <baseline size>` at high request rate reports many hits that collapse to the documented
  parameters at low rate. Rate-limit noise has a different body length. Confirm every hit by a single
  re-fetch and a hash comparison, and re-run the wordlist at a few requests per second.
- A parameter can appear effective because the response changed for another reason (an upstream
  index's health note flipping between calls). Compare several values of the same parameter name, not
  one, before calling it read.

## 5. Cache and host-header triage on the same target

- A route that starts and ends in a static extension (`.css`) makes the edge serve its cached HTML
  error page; every path variant that reaches JSON instead of HTML is what matters. If the API has no
  authentication, cache deception has no object; record the negative with the observed cache headers.
- Compare host-header variants by body hash, not by eyeballing: `X-Forwarded-Host`, `Forwarded`,
  `X-Forwarded-Proto`, an alternate `Host`, and `Host` with an explicit port. A 301 to the canonical
  host is host enforcement, a 200 with an identical hash is a non-issue.

## 6. Two-field consistency in one hosted response

Some hosted quotes declare a fee or bound in one field and carry the executable number in another.
Test whether the two agree inside the same response. This is a different question from
request/proof binding, and a mocked response cannot answer it.

1. Find the declared field and its documented use. A fee that the SDK says is paid through the
   execution transaction's native `value` is the canonical example. If the docs give the field a
   legitimate nonzero use, a "must be zero" invariant is dead.
2. Collect a small fixed sample, not a fuzz: one same-chain control (no bridge fee expected), one
   cross-chain fee-bearing sample, and one refresh sample. Reserve request budget for the asset
   list and the refresh before spending it all on quote variants.
3. Normalize both fields to the same unit (decimal string, hex string, safe JSON number) before
   comparing. Record the fee token and type; a different token means the comparison is not
   native-value to native-fee.
4. Classify each sample:
   - value == declared fee: consistent.
   - value != declared fee: `VALUE_FEE_MISMATCH`.
   - value != 0 and no declared fee: `VALUE_WITHOUT_DECLARED_FEE`.
   - same-chain value != 0: `SAME_CHAIN_NONZERO_VALUE`, the cleanest control.
   - provider not the one that declares the fee: INCONCLUSIVE, not a finding.
5. A matching pair is a negative. Only a live mismatch is a finding. A mocked response can prove the
   decoder accepts a mismatch; it cannot prove the API returns one.

Harness rules: require an explicit scope token and a host allowlist, keep the key in the environment,
serialize requests under the program's per-minute cap, write evidence without headers, and self-test
NO_FINDING, FINDING, and INCONCLUSIVE against a local mock. When the NO_FINDING case comes back
INCONCLUSIVE, dump every sample's analysis and error; an unassigned extractor field or a mock route
mismatch is a harness bug, not target behavior.
