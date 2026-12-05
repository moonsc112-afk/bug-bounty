# OpenID4VCI attestation client auth (EUDI / PID issuers)

Covers issuers that authenticate clients with `OAuth-Client-Attestation` +
`OAuth-Client-Attestation-PoP` JWTs rather than a client secret. Confirmed
behaviour below comes from a live German PID provider.

## Surface

| endpoint | method | response |
|---|---|---|
| `/.well-known/openid-credential-issuer` | GET | metadata incl. `credential_request_encryption` |
| `/challenge` | POST | `{"attestation_challenge": "<43 chars>"}` |
| `/par` | POST | requires both attestation headers |
| `/token` | POST | `invalid_grant` for bogus codes |
| `/nonce` | POST | `{"c_nonce": "<43 chars>"}` (GET -> `Bad request`) |
| `/credential` | POST | requires a JWE body |

## JWT shapes

Attestation header: `{"alg":"ES256","typ":"oauth-client-attestation+jwt","x5c":["<b64 DER>"]}`.
Payload: `iss` (wallet provider), `sub` (client id), `aud` (issuer URL), `iat`,
`exp`, `jti`, `cnf: {jwk: <PoP public key>}`; add `challenge` when the server
issued one.

PoP header: `{"alg":"ES256","typ":"oauth-client-attestation-pop+jwt"}`.
Payload: `aud`, `iat`, `jti`, optional `challenge`.

ES256 signatures in JOSE are raw `r||s` (64 bytes), not DER. Convert:

```python
def der_to_raw(sig):
    i = 2; rlen = sig[i+1]; r = sig[i+2:i+2+rlen]; i += 2 + rlen
    slen = sig[i+1]; s = sig[i+2:i+2+slen]
    return r.rjust(32, b"\0")[-32:] + s.rjust(32, b"\0")[-32:]
```

`jwk` in the attestation header is optional once `x5c` is present.

## Test matrix (what each error means)

1. No headers -> `invalid_client: Client Attestation not found`.
2. Attestation only -> `Client Attestation PoP not found`.
3. `alg: none` -> `Client Attestation JWT could not be parsed`.
4. Self-signed attestation, unknown client id -> `Client Id is not registered`.
5. Registered id, no `x5c` header -> `Missing JOSE X.509 certificate chain (x5c) header`.
6. Registered id, self-signed `x5c` -> `Invalid JOSE X.509 certificate chain (x5c)
   header: Trust anchor for certification path not found.`

Step 6 is the end of the line without a certificate from a trusted wallet
provider. Registry and trust anchor are both enforced.

## Reaching the protected endpoints

`/credential` metadata example:

```json
"credential_request_encryption": {
  "enc": "A256GCM", "alg": "ECDH-ES", "encryption_required": true,
  "jwks": {"keys": [{"kty": "EC", "crv": "P-256", "kid": "pp_creq_enc_ka/32"}]}
}
```

A JSON body returns `invalid_credential_request: Credential request encryption
required` regardless of the bearer token, so authorization cannot be assessed
until a JWE (ECDH-ES direct key agreement + Concat KDF + AES-GCM) is built to
that key and posted as the request body.

## Error-ordering oracle

`/token` returns `invalid_grant: invalid authorization code` even with no
attestation headers and even with a crafted attestation. The code is checked
before client authentication. Consequences:

- The endpoint can be used to test whether a leaked/guessed code is valid.
- It is NOT an auth bypass: a valid code still needs PKCE verification and the
  attestation check, and the code is single-use.

## Getting a registered client id

A client id published in the issuer manual may only exist on preprod. Real ids
are recoverable from EUDI wallet binaries (AusweisApp, d-you) by grepping the
APK/IPA for `client_id` and the issuer host; with one, the open question is
whether a registered client is bound to its own provider's certificate.
