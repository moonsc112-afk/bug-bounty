# Response signatures and presigned-URL authorization

Use when an API returns a `sign` field, or when an upload/download helper returns a presigned URL. Both are easy to over-read: a signature that looks static is usually signing identical data, and a presigned URL that carries an access key is not a leaked credential.

## Response signature

Recover the client verifier before claiming anything. Look for `verifySignature`, `verifySignaturePkcs1v15`, `canonicalJson`, `getPublicKey`, and the key asset path.

A common scheme is:

1. canonical JSON of the `data` field (sorted keys, UTF-8, no whitespace)
2. SHA-256 digest
3. RSA PKCS#1 v1.5 verify with a public key shipped in the app

The signature usually covers `data` only, not the whole envelope. That means two responses with identical `data` legitimately have identical `sign` values.

Rules:

- Compare the exact canonicalized `data` before calling a signature static or unbound. If the data differs and the signature still verifies, the canonicalizer is dropping fields or the server is signing a constant.
- A signature that fails with your candidate serializer is usually a serialization mismatch (key order, Unicode escaping, null handling), not a broken signature. Test candidate canonicalizations against the shipped public key before reporting.
- A valid signature proves the server produced the data. It does not prove the data was authorized for this caller. Keep authenticity and authorization as separate claims.

## Presigned URL authorization

A generator that takes client-supplied `bucket` and `objectKey` is high-value authz surface. The baseline request is not enough; test the boundary:

| Test | Parameters | Safe expectation |
|---|---|---|
| Baseline | `bucket=<user-bucket>&objectKey=test` | URL for the user's bucket/prefix |
| Public or firmware bucket | `bucket=<firmware-bucket>&objectKey=prod/test` | 400/403, or a URL scoped to the user's bucket |
| Foreign prefix | `bucket=<user-bucket>&objectKey=<other-user>/x` | Rejected or rewritten to the caller's prefix |
| Alternative operation | `operation=get&objectKey=<foreign-object>` | Rejected for objects the caller does not own |

Inspect the returned URL's host and path, not just the status. A 200 whose URL points at a different bucket is the finding. A 400/403 is the control.

Presigned query fields (`AWSAccessKeyId`, `Signature`, `x-amz-security-token`, `Expires`) are normal. They are scoped to the signed object and expiry. Do not report them as leaked cloud credentials unless the secret access key or a reusable session credential is also exposed.

## Public-by-design check

Before reporting an unauthenticated route, find the app's own call site. If the request builder for that route has no token parameter, and the sibling routes that return user data do, the route is probably public by design. Claim an auth gap only when the same data is available authenticated elsewhere, or the response carries user, device, or tenant data.

## Canary handling

A filename that names itself a research marker, security marker, or canary is a stop signal. Do not fetch it. Record the URL shape, the status, and the fact that it was not downloaded. The signed URL is the evidence; the object is not.

## Evidence hygiene

Redact the entire presigned query string and any bearer token. Keep the request line, HTTP status, response shape, timestamp, and the URL's host and path. Never paste a live session token into a report or chat.
