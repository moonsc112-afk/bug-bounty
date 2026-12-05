# Identity-wallet backend audit (issuance, WSCA, device trust, push, status list)

Server-side companion to the client-side steps in SKILL.md. Applies to national-identity wallets and any verifiable-credential backend that issues PIDs, signs with remote HSM keys, or binds a phone to an account.

## Component map

| Component | Common route | Owns | What must be verified |
| --- | --- | --- | --- |
| Wallet provider backend (WPB) | `/v1/wpb` | account, Wallet Instance Attestation | client attestation JWT + proof-of-possession, audience, one-time challenge |
| Remote signing (WSCA/RWSCD) | `/v1/rwsca` | wrapped private keys, PIN | PIN session token bound to account, PIN retry counter under lock, wrapped-key AAD account id |
| Device trust (MDVM) | `/v1/mdvm` | possession token, device attestation | key attestation nonce = hash(challenge), attested key thumbprint = request auth key, RASP response |
| Push (PNS) | `/v1/pns` | push token per wallet | possession token account id, request signature, challenge freshness |
| Status list | `/status-lists` | revocation distribution | signed list, freshness, no cross-environment reuse |

## Auth stack, in the order a request passes it

1. **Challenge token** - a JWT the client requests first. Check `typ`, `alg`, `iss` (must equal the service's own issuer), HSM-backed HMAC/ECDSA signature, `iat` within a configured window, and the `nonce` claim. A challenge that is validated but never stored is replayable for its whole TTL.
2. **Possession / device token** - `mdvm-token+jwt`. Check `typ`, `alg` (ES256), `iss`, the x5c chain against the MDVM root, CRL revocation, `exp`, and the `cnf` key. The account id comes from the `mdvm_wi_id` claim, not from a request header.
3. **HTTP message signature (RFC 9421)** - the required component set must include `@method`, `@path`, `header(auth-challenge)`, `header(content-digest)` and the account/token headers the flow depends on. Verify the metadata `containsAll(required)` check, and verify the signature base is built from the live request URI, not from a client-supplied string.
4. **PIN session token** - after a successful PIN. Carries `rwsca_account_id` and an expiry; the route must compare it with the header account id and with the account it loads.

## Verifier no-op traps

Read every `verify*` body; the name is not the behaviour.

- `verifyResponse(keyId, challenge, response, skip)` that only does `requireKnown(keyId)` and `response != null` never validates `response` against `challenge`. `@Suppress("UnusedParameter")` on the class is the tell. Impact is limited when key attestation still runs, so triage as informational unless it is the only device control.
- `if (keyId == null || skip) return` - an absent field skips the control entirely. Check whether the request DTO marks it nullable and whether the flow enforces presence elsewhere.
- A client-settable header such as `skip-integrity-checks: all` is safe only because a server config rejects it: find `allowSkipKeyAttestation`, read its default (usually `false`) and the deployed profile, and quote which profile enables it. A `true` in a test/CI profile plus a client header is not a bug by itself; a `true` in the deployed profile is.
- A signature verifier that takes `requiredComponents` from the caller can be weakened by one endpoint passing a shorter list. Grep every call site's list, not the shared helper.

## State-changing counters

PIN retries and attempt budgets must be read under a row lock and written in a transaction that commits on failure:

```kotlin
repository.findByAccountIdForUpdate(id)          // SELECT ... FOR UPDATE
@Transactional(noRollbackFor = [PinVerificationFailedException::class])
```

Without the lock, parallel wrong-PIN guesses all read the same counter. Without `noRollbackFor`, the counter increment rolls back when the request throws. Read both before reporting a bypass; with both, the race hypothesis is refuted and should be recorded as such.

## Binding checks that decide account takeover

- Token `mdvm_wi_id` == request header account id == stored account id.
- Attested public key thumbprint == request `authPubk` thumbprint (Android key attestation).
- Wrapped private key AAD account id == loaded account id (`signData` path).
- PIN session token account id == header account id.

Any one of these missing is a candidate; all four present is a refuted surface worth recording.

## OpenID4VCI, DPoP and authorization-code checks

These defects are easy to miss because the control exists and is called; the gap is an argument or an ordering.

### DPoP jti single-use

Nimbus `DPoPTokenRequestVerifier` and `DPoPProtectedResourceRequestVerifier` take a `SingleUseChecker` argument. Passing `null` disables jti replay caching: the same signed proof verifies twice. Prove it with a throwaway EC key and the resource verifier's 4-arg constructor (the token verifier takes the same checker as its 5th argument), then repeat with an in-memory checker; the second call must throw `The jti was already used...`. At source level grep the constructor call, not the class name. A null checker is not a library default; it is the app's choice.

### Client-attestation challenge optional

A verifier that does `if (challenge == null) return;` treats a missing challenge claim as valid. The attestation PoP is then replayable for the proof-validity window. The attestation can still be validly signed; the gap is liveness. Triage low unless the replay crosses a security boundary between holders or wallet instances.

### Self-signed is not a trust-anchor bypass

`allowSelfSigned=true` only skips the explicit self-signed rejection; PKIX still requires the leaf to chain to `getClientAttestationCerts(clientId)`. Prove it with two self-signed certs: attacker leaf against the configured anchor fails `Path does not chain with any of the trust anchors`, while the same cert used as the anchor passes. Do not report client impersonation until a cert that is not the configured anchor is accepted.

### Authorization-code state-machine race

A `nextExpectedRequest` check followed by a save is read-modify-write. Without `@Version` or `SELECT ... FOR UPDATE`, two token requests can both load `TOKEN_REQUEST`, both pass the check, and both consume the code. If the app cannot be built, reproduce at SQL level with the same table and transition: two transactions read `TOKEN_REQUEST`, both `UPDATE 1`, both commit; with `FOR UPDATE` and a conditional update, the second reads `CREDENTIAL_REQUEST` and `UPDATE 0`. Label it a root-cause proof, not a live PoC.

## Published-snapshot build reality

A public source snapshot for an identity wallet is often not buildable: generated OpenAPI specs, an unpublished Kotlin/JVM sibling jar, and proprietary HSM packages (`CryptoServerAPI`/`CryptoServerCXI`) can be omitted. Check the build manifest for `system`-scope jars and `<inputSpec>` files that are absent from the tree before starting the build. A build failure from those omissions is a fact about the program's transparency, not a local setup bug; do not stub proprietary crypto jars to force a green build. Record the missing artifacts, then either test the live endpoint or prove the logic at the library or SQL layer and label the limitation.

## Access reality

- Source is frequently public even when the product is not: apps and backend under the vendor's GitHub org, endpoints replaced by `.example.invalid` placeholders in the published build.
- The live sandbox may sit behind a gateway that answers `401 Client authentication failed.` (plain text, hardened headers) on every route, including the supposedly public `/challenge`. That is a gateway or client-auth wall, not a dead host; distinguish it from a 404 at the component root.
- Play/TestFlight listings can 404 while the app is distributed through a closed track. Source review is startable immediately; dynamic testing needs the build.

## Payout triage

| Finding | Typical tier |
| --- | --- |
| Missing account-id binding on a signing path, or possession-token forgery | critical |
| PIN counter bypass with a demonstrated attempt-budget escape | high |
| Challenge replay that re-executes a state-changing captured request | medium, only with a concrete effect |
| DPoP jti replay with the same holder and no cross-holder effect | low, hardening unless a captured proof yields a new credential |
| Authorization-code race that issues a second token set from one code | medium only with a demonstrated interception or cross-client effect |
| Supplementary control that is a no-op (RASP, voice, risk score) | informational |
| Client-settable skip header correctly gated by server config | not a finding |

Record refuted surfaces with `path:line` and the code that kills each one; a backend review that finds nothing is still a verified negative when the checks are listed.
