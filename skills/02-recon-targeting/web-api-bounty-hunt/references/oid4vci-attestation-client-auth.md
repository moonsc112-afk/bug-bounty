# OpenID4VCI issuer: attestation-based client authentication (EUDI / PID)

Use when the target is a credential issuer (PID provider, wallet backend, eIDAS /
EUDI stack) whose authorization or token endpoint answers `invalid_client` with
client-attestation errors, or whose public integration manual documents
`OAuth-Client-Attestation` / `OAuth-Client-Attestation-PoP`.

This is the OAuth Client Attestation mechanism: the client proves its identity
with a signed attestation JWT issued by a wallet provider, plus a proof-of-
possession JWT bound to a key inside that attestation. Nothing here needs an
account, and the whole enforcement ladder is observable from outside.

## 1. Read the issuer's manual before the wallet app

Issuers publish a single integration manual (often one HTML page, ~1.5 MB) with
exact request shapes. Extract it and grep for `/par`, `/challenge`,
`/nonce`, `/credential`, `OAuth-Client-Attestation`. That is faster and more
accurate than reversing the wallet binary for endpoint names.

## 2. The flow

1. `POST /challenge` (no auth) returns `{"attestation_challenge": "<43 base64url chars>"}`.
   Some builds also return it as a `client-attestation-challenge` header on a 400.
2. Build the attestation JWT (ES256). Header `{alg:"ES256",
   typ:"oauth-client-attestation+jwt", x5c:[<base64 DER chain>]}`. Payload
   `{iss, sub: <client_id>, aud: <issuer>, iat, exp, jti,
   cnf:{jwk: <PoP public key>}, challenge}`.
3. Build the PoP JWT signed by the `cnf` key: header `{alg, typ:
   "oauth-client-attestation-pop+jwt", jwk}`, payload `{aud: <issuer>, iat, jti,
   challenge}`.
4. `POST /par` as `application/x-www-form-urlencoded` with `scope`,
   `response_type=code`, `code_challenge_method=S256`, `state`, `redirect_uri`,
   `client_id`, `code_challenge`, and the two headers
   `OAuth-Client-Attestation: <jwt>` and `OAuth-Client-Attestation-PoP: <jwt>`.
5. Success returns `{"request_uri":"urn:ietf:params:oauth:request_uri:..."}`, then
   the authorization endpoint consumes the request_uri, the token endpoint
   exchanges the code, and `/nonce` plus `/credential` issue the credential.

JWS wants raw `r||s`, not DER. `cryptography` signs to DER, so strip the sequence
header and left-pad each half to 32 bytes before base64url encoding.

## 3. The error ladder is the enforcement map

Each rejection names the exact stage that failed. Walk it; do not guess at what
is checked:

`Client Attestation not found` -> `Client Attestation JWT could not be parsed`
-> `Client Attestation PoP not found` -> `Client Id is not registered` ->
`Missing JOSE X.509 certificate chain (x5c) header` -> `Invalid JOSE X.509
certificate chain (x5c) header: Trust anchor for certification path not found`

- `alg:none` lands on "could not be parsed". Unsigned attestations never pass.
- An unknown client id is rejected BEFORE the signature and chain are evaluated,
  so a signature error never appears for an unregistered client: the registry is
  checked first.
- A self-signed `x5c` chain lands on the trust-anchor error. Registration plus a
  chain validated to a trusted wallet provider is the model, so a crafted
  attestation cannot impersonate a provider. That is the correct negative; do not
  report it as a bypass.
- The error text can blame the client id even when the PoP key does not match the
  attestation's `cnf`. Verify the key binding yourself before concluding the id
  is unknown.

## 4. Run the ladder per environment the scope lists

Registration is per environment. The client id published in the manual can be
registered on preprod and absent on production (observed on a German PID
provider: production stops at `Client Id is not registered`, preprod advances to
`Missing JOSE X.509 certificate chain`). Probing only production produces a
false "cannot test without credentials" verdict.

Scope discipline: test only hosts that appear as their own asset. A preprod host
is in scope only when the program lists it; otherwise it is out of scope even
though it answers.

## 5. `/credential` requires an encrypted request (JWE)

The issuer metadata declares `credential_request_encryption` with
`encryption_required: true` and an EC P-256 key (`kid` such as
`pp_creq_enc_ka/32`, `alg: ECDH-ES`, `enc: A256GCM`). Any plaintext request,
with or without a bearer token, returns
`invalid_credential_request: Credential request encryption required`. The
authorization check sits behind the encryption, so a JWE is the only way to
reach the next stage.

Compact JWE, five parts, direct key agreement:

1. Ephemeral P-256 key. Header `{alg:"ECDH-ES", enc:"A256GCM", kid:<metadata
   kid>, epk:<ephemeral public JWK>}`; the encrypted-key segment stays EMPTY.
2. `Z = ECDH(ephemeral_private, recipient_public)`. Derive the content key with
   Concat KDF (RFC 7518 section 4.6.2): SHA-256 over
   `counter(4-byte BE, starts at 1) || Z || AlgorithmID || PartyUInfo ||
   PartyVInfo || SuppPubInfo`, every field 4-byte length-prefixed, AlgorithmID
   being the `enc` value (`A256GCM`), PartyUInfo/PartyVInfo empty here, and
   SuppPubInfo the key length in bits (256).
3. A256GCM with a 12-byte IV and the base64url protected header as AAD.

Validate the builder two ways before reading anything into a 401: encrypt to a
key you generated and decrypt it back, and check the KDF against the RFC 7518
Appendix C vector (Alice/Bob, `A128GCM` -> derived key
`VqqN6vgjbSBcIijNcacQGg`). Sent live, a correct JWE returns **401 with an empty
body** and `WWW-Authenticate: DPoP realm="oid4vci", algs="ES256"`, and a JWE
addressed to an unknown `kid` returns the identical 401: the token is checked
before decryption, so there is no decryption oracle and no unauthenticated path
into issuance.

## 6. `/nonce` and `/token` surface

- `POST /nonce` is unauthenticated and returns a fresh `{"c_nonce": ...}`;
  `GET /nonce` answers `Bad request`. A c_nonce without a token proves nothing
  on its own.
- `/token` validates the grant before client authentication: a bogus
  `authorization_code` returns `invalid_grant: invalid authorization code` even
  with no attestation headers or a self-crafted one. Treat that as an
  error-ordering observation (a code-validity oracle), not a finding: a real
  code still has to pass attestation and is PKCE-bound. `refresh_token` and an
  unknown `grant_type` likewise answer before any client check.

## 7. What remains testable without a real wallet

- Cross-binding of a registered client id against another provider's valid chain.
  This needs a genuine attestation from a real wallet app; crafting cannot
  reach it, so park it as a documented open question instead of a hypothesis.
- Token endpoint: `request_uri` reuse, PKCE `plain` downgrade, redirect_uri
  mutation at token time (the code, not the request, is what gets bound).

## 8. Reaching the host

Issuer hosts are frequently unreachable from a hijacked local resolver or from a
DNSSEC-broken zone (valid DS record, SERVFAIL on DNSKEY/NS/A). Resolve over DoH
and pin the address:

```bash
curl -sS -i --resolve <host>:443:<ip> -X POST https://<host>/challenge
```

Keep SNI and `Host` as the real name; a bare IP request answers with the wrong
vhost or a WAF block.

## Pitfalls

- Parse curl output by normalising line endings first: `out.replace("\r\n","\n")`
  then split on the LAST `\n\n`. Splitting on `\r\n\r\n` returns an empty body on
  Windows curl builds and hides every error message.
- Fetch a fresh challenge per attempt batch; the value is short-lived and may be
  single-use, so a stale one reads as an invalid attestation.
- The PoP must be signed by the key in the attestation's `cnf`. Reusing one key
  for attestation and PoP is allowed, but the header `jwk` and `cnf` must match.
- Record the responses verbatim: the ladder messages are the evidence that the
  provider enforces registry, x5c and trust anchor.
