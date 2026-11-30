# Verifier modes

Pick the mode from the shape of the bug, not from convenience. A candidate carries
a `kind`; the dispatcher selects the verifier. One shared solver produces false
negatives for every class whose proof needs timing, state or raw bytes.

| kind | use for | required evidence | common false result |
|---|---|---|---|
| differential | BOLA, BFLA, SQLi, SSRF, traversal, double-decode path, unsafe deserialization, GraphQL IDOR, prototype pollution | baseline response and attack response, each replayed in a fresh session at least twice, with a sensitive marker only in attack | baseline sent with the same auth as attack, so an authz bug looks absent |
| race | coupon stacking, one-shot redeem, quota bypass, any check-then-write | sequential control succeeds exactly once, then a synchronized burst where more than one request succeeds, plus a state delta equal to the success count | staggered thread starts undercount successes; a consumed state key refutes attempt two |
| raw desync | CL.TE or TE.CL request smuggling | control request with a single length header yields one response and no marker; the dual-header request yields a second response containing the internal marker | scope bypass because raw sockets skipped the allowlist; a bait endpoint that rejects dual headers must be refuted |
| sequence | bugs that need ordered steps across more than one endpoint | recorded step list and a final state delta absent from the no-exploit control | replaying only the last step proves nothing |
| repeat | classes proven by comparing two identical requests: reused reset token, weak per-request entropy | both captures, plus the shared value and the endpoint that should have rotated it | a one-shot token consumed by the first request makes the second look random |
| websocket | cross-tenant channel authz | one frame from the foreign channel, one from the caller's own channel, over separate handshakes | classifying on HTTP status: a refusal can still be a 101 with an error frame |
| poison | cache poisoning or web cache deception | attacker response, then a fresh client's response containing the attacker's value | reusing one session, which only proves the cache stores, not that another user receives it |

## Raw desync with a real proxy pair

A single TE-preferring backend proves the parser bug, but a frontend that only reads
Content-Length is what turns it into a real finding. Run two sockets: frontend reads
the CL body and forwards raw bytes; backend consumes the chunked frame and leaves the
remaining bytes as its next request on the same connection. The verifier sends a PAIR
of requests on one client connection. With CL+TE, the second (legitimate) request
receives the smuggled response, i.e. response queue poisoning. The control pair with
only Content-Length must return the legitimate response. WHY: a single response with
a marker only proves a parser difference; the paired response proves user-visible
impact, which is what a report needs.

Keep the raw client on the same scope allowlist as the HTTP client, including the
frontend port, or the harness has a path around its own gate.

## Redirect-based classes

For OAuth redirect_uri or open-redirect findings, the client must NOT follow the 302.
Disable redirects for that candidate class and read Location from the 302 response.
Following it either hides the evidence or sends the harness to an out-of-scope host.
Compare the path of the attack Location with the baseline Location; a path change is
the evidence, not merely the presence of `code=`.

## Differential baseline for smart contracts

The equivalent of a clean baseline is the patched implementation. A PoC counts only
when it passes on the vulnerable contract AND fails on the patched one. If it passes
on both, it is a transaction that does not revert, not a finding. If it fails on
both, the PoC is wrong or the guard is real. Keep the patched contract in the repo
exactly for this check, and let the scorer run both sides rather than trusting a
manual observation.

## Stateful classes

Stored XSS, mass assignment, session fixation and password reset all write state that
survives the first attempt. A naive differential then fails on attempt two because the
baseline already carries the attack's effect. Fix it at the lab or at the baseline, not
by lowering `attempts`:

- return only the current write's rendering (a preview field), not the whole collection;
- have the baseline explicitly reset the privileged field to its safe value;
- use a unique nonce per attempt when the sink stores the value.

WHY: `verified=false` on a real bug reads as a weak payload, so the class silently
drops out of the score while the lab still claims to cover it.

## Fork baseline when no patched source exists

Bounty programs often publish bytecode only. The differential then becomes control vs
attack on the same forked state: the control runs the same flow WITHOUT the exploit
step and must show the plain state delta; the attack adds the exploit step and must
show the anomalous delta. Attack through an address-level interface, never through the
concrete type with internal state, or the test proves the source you happen to have.
Pin the block only when the RPC is archival; public endpoints return 403 for historical
state and the setup error looks like a harness defect. Record the actual fork block in
the output.

For Solana, `solana-program-test` with exact pinned versions runs the program natively
in a real runtime, no validator and no `anchor build`. Minimum viable set is three
tests: vulnerable instruction succeeds without the required signer, guarded variant
refuses it, signed control succeeds and moves the expected lamports.

## Synchronized burst recipe

Create one client per thread BEFORE the gate, then wait on a `threading.Barrier(n)`
and release all sends together. Connection setup is the source of jitter; gating
after the send does not help. Count 2xx responses and read the affected state after
the burst, not from the response bodies alone.

## Raw desync recipe

Build one request carrying both `Content-Length` for the full body and
`Transfer-Encoding: chunked`. The chunked frame terminates before the appended
second request, so a backend that prefers TE parses the leftover bytes as another
request. Read until timeout and parse every response by `Content-Length`. A bait
variant that rejects dual headers must return a single 400 and no marker.
