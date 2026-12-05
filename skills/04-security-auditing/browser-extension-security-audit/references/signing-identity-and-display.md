# Signing approval: identity and message display

Use for any message-signing approval (personal_sign, zcash_signMessage, NEP-413,
BIP-322, WalletConnect) when the approval payload is suspected of hiding what is
actually signed. Two independent checks: which identity signs, and whether the
rendered message matches the signed bytes.

## 1. Which identity signs

1. Trace the request end to end: provider factory, dApp handler, options parser,
   approval payload, signing call. Record the exact approval fields. The approval
   must carry the signer address and the signing mode; if it only carries the
   message, origin, and network, the signer is undisclosed.
2. Grep every identity constant used by the signing path (`SIGNING_ACCOUNT_INDEX`,
   derived index, legacy index, private-execution account index) across the
   extension and SDK. List every caller.
3. Classify each caller by what it signs:
   - fund-moving intent, transaction, or withdrawal payload: a hidden identity here
     is a severity lever;
   - read-only protocol challenge, status token, or ownership proof: privacy and
     consent only;
   - internal ping or cache warmup: not a finding.
4. Read the provider guide and SDK README for the mode name. A documented or
   recommended mode (for example "privacy-preserving identity for off-chain
   identity binding") is not the vulnerability; the missing disclosure is.
5. Check identity-read methods. If `getPublicKey` (or the equivalent) returns the
   non-default identity without opening an approval, the dApp can learn the address
   before the signature request; note this in the impact chain.
6. Decision table:

   | Signer differs from approved account | Approval shows signer | What the identity signs | Grade |
   |---|---|---|---|
   | no | n/a | anything | not a finding |
   | yes | yes, and bound to the approval | anything | not a finding |
   | yes | no | read-only token or status proof | Medium consent/privacy; subtract a band when the mode is documented and recommended |
   | yes | no | withdrawal or fund-moving intent | High, Critical ceiling only with a proven asset delta |

## 2. Does the rendered message match the signed bytes

1. Find the approval renderer for each family. Look for a normalization or
   opaque-text fallback; a family that rejects `\p{C}` (or equivalent) and falls
   back to hex is protected. A family that renders the raw string is not.
2. Compare families. An asymmetry (one family's hex fallback versus another's raw
   message) is the lead: the raw family can display a different message than the
   bytes that are signed.
3. Reproduce with a message containing a right-to-left override, an isolate
   character, or a zero-width character. Capture the approval screenshot, record
   the raw text content, and put both next to the string the verifier sees.
4. Grade it as message handling with restricted impact (Low to Medium), not as a
   transaction-signing divergence. The signature verifies over the raw bytes; the
   defect is the approval display.

## Notes

- Do not conflate the two checks. A documented-mode finding does not make a
  raw-rendering message safe, and a raw message does not prove the signer is hidden.
- Keep all evidence from a controlled test wallet; never use real user data.
