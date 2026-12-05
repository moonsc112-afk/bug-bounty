# opportunity-vetting reference

Material moved out of SKILL.md. Load on demand.

8. **Account-side work stays with the user** (registration, KYC, login,
   public submission): produce step-by-step instructions for those parts, per
   the standing division of labor. The agent's share is drafts, verification,
   and evidence. When the operator reports an out-of-band step as done, verify
   the resulting artifact before starting dependent work (`ls -l` and `grep -c`
   for a config file, never open or print its contents): a reported "done" can mean only part of a
   command ran, and a missing secret silently blocks the next step. When the
   operator saved a secret through a GUI Save As, inspect the exact filename
   as well: typing the value into the filename field produces a file named
   `KEY=value.txt`, with the secret in the NAME and no secret in the CONTENT.
   Normalize by reading the value out of the filename into the canonical file
   without echoing it, then confirm with `grep -c` instead of reading the
   file into the conversation.

## Crypto bounty KYC rail (Immunefi-style)

Eligibility is usually sanctions-only: the program is open outside countries
restricted by OFAC and UNSC resolutions, so Indonesia is eligible. The gate is
identity, not geography. Confirm it on the program page before telling the
operator they qualify, because card/KYC products carry separate country lists.

KYC is requested after the report is confirmed valid, not at submission. The
usual flow, run by SumSub:

1. Government ID (passport, national ID, driver's license, residence permit),
   both sides where applicable.
2. Selfie liveness check.
3. Proof of address dated within 3 months (utility bill, bank statement,
   government letter) showing name and home address.
4. Email plus OTP.
5. Payment questionnaire: individual or company, US-person status, payout
   wallet.
6. Tax form: W-9 for a US person, W-8BEN for everyone else. Payout releases
   only after approval and the signed form.
7. Review normally 1 to 3 business days.

Rail facts to put in the handoff:

- Payout can be USDC on Ethereum while the program is denominated in USD; the
  wallet must be ERC-20.
- A sponsor-paid program can invoice net 30 after wallet and KYC, so cash
  arrives weeks after validity, not on platform payout day.
- KYC, bank and profile names must match; a VPN or a different country during
  verification is a withholding reason.
- Taxes and receipt costs stay with the researcher.

Operator steps: prepare ID, selfie, one recent proof of address and an ERC-20
wallet before starting; complete SumSub from the emailed link; submit the tax
form; keep the invoice and payout records for local tax reporting.
