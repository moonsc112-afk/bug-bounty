# Auditing Go components of a bridge or rollup node

Use when the paid scope includes a Go node (guardian, relayer, notary, accountant, governor, transaction verifier) and the payable bug is a bypass of an off-chain check, not a Solidity function.

## Build and test

Run Go from WSL with cgo enabled. On Windows without gcc, go-ethereum 1.10.x falls back to its nocgo signature file and fails to compile against newer btcec (`assignment mismatch: 2 variables but btc_ecdsa.SignCompact returns 1 value`).

```bash
wsl -d Ubuntu-24.04
export PATH=/usr/local/go/bin:$PATH
cd /mnt/e/audit/<target>/repo/node
CGO_ENABLED=1 GOPATH=/root/go GOCACHE=/root/.cache/go-build \
  go test ./pkg/<component>/ -count=1
```

Then run the same package under `-race`. The race detector needs cgo; it is the cheapest check for the thread-safety wrappers these nodes add around caches and pending maps.

A green package is a baseline, not a finding. Pair it with a coverage ledger: which functions were read, which hypotheses were closed and by what mechanism.

## Review map by payout class

- **Message coverage (accounting bypass).** Enumerate the exact predicate that decides whether a message is handed to the accountant: emitter chain + emitter address in the configured map, and payload type. Compare it with what the on-chain bridge actually accepts. A payload type the bridge accepts and the node does not classify is a bypass; a token or emitter absent from the config is a config gap, not a code bug.
- **Digest and quorum.** The observation digest must cover every field of the message, and the signature index must be the one the verifier used. Check that duplicate submissions cannot add the same signer twice (bitmask, not a counter) and that a digest mismatch is rejected, not overwritten.
- **Notional and limits.** For a rate limiter, find where amount is normalized and where price is applied. The token bridge already trims amounts to eight decimals; the governor must divide by `10^min(decimals, 8)`. Verify the overflow checks on the running sum and the clamp that prevents a negative flow from banking capacity.
- **Queue release.** A queued transfer released after the delay without being added back to usage is the documented throttle, not a bypass; a release before the delay or without capacity is the bug.
- **Notary ordering.** Blackhole and delay checks must run before the verification-state switch, otherwise a reobservation with a different state can skip the delay.
- **Receipt provenance (verifier).** Require block number and block hash, bind the cache key to both, compare the receipt tx hash to the requested one, and check that only logs from the token bridge and core bridge emitters are counted.

## Verifier decision vs execution: the field matrix

An off-chain verifier is only as strong as the field set it reads. Build the matrix before hunting exotic bugs:

1. On the execution side, list every field the payout path consumes: token address, token chain, amount, recipient, destination chain, fee, payload type, callback payload. Record `file:line` for each read.
2. On the verifier side, list the fields parsed into the decision struct and the fields actually used in the predicate. Diff the two lists. A field that changes value movement but is absent from the predicate is the gap; a predicate that reads a different asset or chain than the one acted on is closed only when the key includes both.
3. Prove the signed body covers the payload: hash `keccak(body)`, signature over that hash, dedup key equal to that hash, and the marker set before any external call or mint. Version and guardian-set index normally sit outside the hash; they are not gaps while the version is pinned and the set is resolved from storage.
4. Enumerate fail-closed paths: parse error, missing log, malformed payload, unknown message id, failed `decimals()`, nil receipt. A skip that only removes inbound backing is safe because solvency gets stricter; a skip on the outbound side must abort the receipt.
5. When a hardening change accepts a zero or default value, prove who can produce it. Zero is safe only when a bridge-created wrapped asset can produce it (a foreign native asset with id 0); an attacker-deployed contract at a free address is not the same thing.
6. Record a verified negative with the quoted field reads and hash construction. A field matrix that closes the class is a deliverable, not a failed pass.

WHY: a verifier that authenticates a subset while the executor consumes a superset lets one authorized message pay repeatedly, and the mismatch is invisible to a green build and to unit tests that mock the other side.

## Pitfalls

- `go test ./...` from the repo root compiles every package and hides the failing one in noise; name the package.
- A missing env or config value at runtime is not a finding; record it as an unverified surface.
- The node's own tests use mocks for the wormchain contract and the chain RPC. A passing unit test proves the local logic, not the deployed configuration; check the live config list before rating a coverage gap.
