# Email-based program submissions (age-encrypted, Merkl-style)

For programs that receive submissions by email and want sensitive findings encrypted (Merkl: `security@merkl.xyz`, recipient key `github.com/leomerkl.keys`). The encryption + fingerprint-verification recipe is in SKILL.md § Reporting & submission gates; this file covers getting the mail delivered.

## Pre-flight scope email (self-hosted programs with no asset list)

Before deep work on a self-hosted program whose policy page has no in-scope asset table, send a short scope email. It is not a vulnerability report; say so and ask the program to confirm that it does not start the reporting clock.

Ask five things:
1. Which live assets are in scope: name the exact proxies and implementations you intend to review, plus the off-chain engine, prover or guest, and API if they are part of the surface.
2. Eligibility for the researcher's jurisdiction, and whether KYC or KYB is required before testing, before payout, or both.
3. Whether a short initial report (component, impact, reproduction outline) satisfies a 24-hour rule, with the full PoC to follow.
4. Payout asset and chain after any migration, and the severity rubric beyond the headline ranges.
5. Which submission channel is authorized, and whether a third-party listing with a submit form is affiliated.

Draft it as plain text the operator sends from their own address, and keep the reply. Do not attach a PoC. If the answer excludes the contracts you named, stop before building a harness. Why: a self-hosted page can predate a chain migration and omit the asset list, and a deep pass on an unconfirmed surface is unbillable.

## Program-side rules to satisfy (re-verify per program)
- Unencrypted attachments and links are NOT opened → never attach `report.txt`; the full report travels only as `report.age`.
- "Findings only in a file are not reviewed" → put a one-line summary of every finding in the body (id, mechanism, assessed severity, live-ness), plus the "no production system was attacked; local unit tests + read-only fork sims" line and the payout address (EVM EOA line).
- First-reporter rule → send as soon as the bundle verifies; don't sit on a PoC. After sending: no more testing against production, no public disclosure before the fix is confirmed.

- Proof-of-effort gate: some programs require the first line of the email to be a fresh on-chain tx hash (for example a 1-tonne retirement) executed through the protocol no more than 30 minutes before sending, one per submission, non-refundable, with the signing address treated as the payout address. Execute it from the payout wallet, not a separate hot wallet; capture the hash immediately; a reused or older hash fails. Put the hash on the first line and verify that line byte-for-byte before sending.

## Payout eligibility and sizing (discretionary/self-hosted programs)
- Transcribe the paid categories and the exclusion list verbatim, then map the finding to one paid category before drafting. Common exclusions: griefing without attacker profit, gas/style, theoretical, front-running, privileged access, external market moves, already-known/audited.
- These programs are discretionary: no minimum, a cap for the top severity, and payout sized to funds genuinely at risk, not to the severity label. Compute live funds at risk (asset price x affected inventory) and state a realistic range; never promise the cap. A thin market shrinks the expectation even when the mechanism is clean.
- Prior-audit eligibility is a gate, not context: read the audit PDF finding table and remediation, then add a `Relation to prior audit` section naming the ID and the delta (see `post-audit-diff-triage.md`). A remediation that routes users through the vulnerable function is an incomplete-fix bypass, not a duplicate.

## Delivery path 1 (default): operator sends from their own client
Hand over a copy-paste kit:
- exact Subject line;
- paste-ready plain-text body (no markdown);
- attachment location: copy `report.age` to the Desktop and sha256-verify it through the new path, so the attach dialog is one click;
- warning: Windows hides the `.txt` extension (the folder shows "report" and "report.age" side by side: attach the `.age` one only; "report" is the plaintext);
- the payload must survive byte-identical inside the kit: keep translated glosses OUTSIDE the copied block; a program-mandated placeholder line (e.g. a gate tx-hash first line) that got glossed or translated is exactly what the verbatim line check catches, so run it before handing the kit over.

## Delivery path 2 (agent sends, only when asked): Python smtplib
- Operator fills a local ini (schema in `scripts/send_report_email.py` docstring; example: `merkl_mail_cred.ini` in the user's home). Never paste a password into chat; the script must never echo it. Gmail app passwords require 2FA enabled; strip spaces before login.
- Pre-flight egress before asking the operator for anything: socket banner test to the SMTP host on 587 and 465 (no auth needed): proves the network path.
- Use `scripts/send_report_email.py`: dry-run first (validates config + attachment sha256 against the recorded final hash), then send, print refused recipients, then IMAP-search the Sent folder for the subject as delivery evidence. Gmail auto-saves SMTP-sent mail to Sent; some providers do not: 0 hits there means "cannot verify via IMAP", not necessarily failure (report the raw SMTP result in that case).

## Status bookkeeping (both paths)
- Flip the workspace's `SUBMISSION_README.md` to SUBMITTED (date + subject + attachment) immediately: future sessions must not resend.
- Advise the operator: watch Spam for the reply; if silence for ~1–2 weeks, a short status-ping follow-up is reasonable; keep PoCs + numbers in the workspace for whatever triage asks next.
