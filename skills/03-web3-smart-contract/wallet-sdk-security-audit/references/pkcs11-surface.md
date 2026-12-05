# PKCS#11 surface for wallet audits

Use when a wallet, CLI or signer delegates key material to a PKCS#11 module:
SoftHSM in a dev profile, a vendor HSM client, a USB token, or a software module
the project ships itself. The surface list here was taken from a working
soft-HSM implementation, `CarterPerez-dev/Cybersecurity-Projects` ->
`PROJECTS/advanced/hsm-emulator` (Zig, AGPL-3.0, claims verification against
OASIS v2.40 headers and `pkcs11-tool`), read 2026-12-04. That emulator is a
teaching artifact, not a certified HSM; use it to learn the API, not as a trust
anchor.

## What a module exposes

The emulator implements the full Cryptoki spine, which is also the audit map:

| Area | Functions | What to question |
|---|---|---|
| Library | `C_Initialize`, `C_Finalize`, `C_GetInfo`, `C_GetFunctionList` | does `C_Finalize` zero keys, or leave token state? |
| Slots | `C_GetSlotList`, `C_GetSlotInfo`, `C_GetTokenInfo`, `C_WaitForSlotEvent` | token present, initialized, login required? |
| Sessions | `C_OpenSession`, `C_CloseSession`, `C_CloseAllSessions`, `C_GetSessionInfo` | `CKF_RW_SESSION`, `CKF_SERIAL`, app and user session state |
| Login | `C_Login`, `C_Logout`, `C_InitPIN`, `C_SetPIN`, `C_InitToken` | `CKU_USER` vs `CKU_SO`, PIN retry counters, SO can re-init |
| Objects | `C_CreateObject`, `C_CopyObject`, `C_DestroyObject`, `C_GetAttributeValue`, `C_SetAttributeValue`, `C_FindObjects*`, `C_GetObjectSize` | who can create, read or flip attributes |
| Keys | `C_GenerateKey`, `C_GenerateKeyPair`, `C_WrapKey`, `C_UnwrapKey`, `C_DeriveKey` | export and wrapping paths |
| Crypto | `C_Encrypt*`, `C_Decrypt*`, `C_Sign*`, `C_Verify*`, `C_Digest*` | mechanism policy, `CKA_ALWAYS_AUTHENTICATE` |
| Random | `C_SeedRandom`, `C_GenerateRandom` | seeding from user data is deprecated and wrong |
| State | `C_GetOperationState`, `C_SetOperationState`, `C_GetFunctionStatus`, `C_CancelFunction` | serialized operation state can carry secrets |

## Attributes that decide a finding

- `CKA_TOKEN` (persistent vs session object), `CKA_PRIVATE` (login required).
- `CKA_SENSITIVE` (value unreadable), `CKA_EXTRACTABLE` (can leave the token).
- `CKA_ALWAYS_SENSITIVE`, `CKA_NEVER_EXTRACTABLE`: history flags; a key created
  sensitive and never extractable must keep those values for life.
- `CKA_WRAP`, `CKA_UNWRAP`, `CKA_WRAP_WITH_TRUSTED`, `CKA_TRUSTED`: who may wrap
  or unwrap the key, and which key may wrap it.
- `CKA_ALWAYS_AUTHENTICATE`: per-use PIN for signing keys.
- `CKA_ALLOWED_MECHANISMS`, `CKA_MODIFIABLE`, `CKA_DERIVE`.

## High-yield findings in wallet code

1. **Extractable private key.** `CKA_EXTRACTABLE=True` on a signing or
   decryption key, or `CKA_SENSITIVE=False`, means the wallet's HSM is a file.
   Check the key template in the wallet's `C_GenerateKeyPair` call, not the
   vendor brochure.
2. **Attribute flip after creation.** `C_SetAttributeValue` changing
   `CKA_EXTRACTABLE` or `CKA_SENSITIVE` after `CKA_NEVER_EXTRACTABLE` was set is
   a spec violation. Look for code that "upgrades" a key template later.
3. **Login is per token, not per session.** A user session on one slot shares
   login state with every other session on that token in the same process. An
   untrusted module loaded next to the wallet can open a session and use the
   unlocked token. Treat the process boundary as the real boundary.
4. **Wrap key set to NULL or to an attacker-chosen key.** `C_WrapKey` with
   `CKA_WRAP_WITH_TRUSTED` unset lets any wrapping key export the target.
5. **Handle guessing.** `C_GetAttributeValue` and `C_Decrypt` take an object
   handle; if handles are small integers and the module does not check session
   ownership, any session can read or use another app's objects. Test with a
   second `C_OpenSession`.
6. **`C_FindObjects` wildcards.** No class or attribute filter returns every
   object the session can see, including keys the wallet never meant to expose.
7. **PIN handling.** PIN passed in `argv` or an env var, `C_InitPIN` reachable
   without SO login, unlimited retries, or `C_Login` with `CKU_CONTEXT_SPECIFIC`
   not enforced for `CKA_ALWAYS_AUTHENTICATE` keys.
8. **Operation state leakage.** `C_GetOperationState` returns a blob that may
   contain plaintext or key-derived material; check whether the wallet exposes
   or logs it.
9. **Module path trust.** `PKCS11_MODULE` or an equivalent config value pointing
   at a writable path lets a local attacker swap the module and receive every
   PIN and key operation. That is a supply-chain finding, and it is in scope
   when the wallet ships the loader.

## Verification harness

```bash
softhsm2-util --init-token --slot 0 --label test --so-pin 1234 --pin 1234
pkcs11-tool --module /path/to/module.so -L
pkcs11-tool --module /path/to/module.so --login --pin 1234 -O
pkcs11-tool --module /path/to/module.so --login --pin 1234 \
  --keypairgen --key-type rsa:2048 --id 01 --label k1
```

`p11-kit` and `pkcs11-tool` are the neutral clients; if the wallet ships its own
loader, test the module with the neutral client first to separate module bugs
from wallet bugs.

## Severity

A remote or cross-tenant key export is Critical. A same-user process reaching an
unlocked token is usually High in a desktop threat model and out of bounty scope
when the program excludes local attackers; say which model you are reporting
against. A missing `CKA_NEVER_EXTRACTABLE` in a dev-only template is hardening,
not a drain.
