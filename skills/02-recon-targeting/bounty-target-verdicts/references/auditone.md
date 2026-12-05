# AuditOne (auditone.io) verdict

Parent register: `bounty-target-verdicts` SKILL.md is currently over the 100KB limit; this entry lives here until the register is split.

Scope: web apps cockpit.auditone.io, auditor.auditone.io, www.auditone.io, the API, and subdomains under auditone.io; one contract labeled Discount Pool on IOTA EVM.

Verified-negative / dead ends:
- The scope address `0x28e59a982584987708D68754459e0375c9Caf77A` is the implementation. The live pool is `TransparentUpgradeableProxy 0x5bc5FfB84E338fc736096D9352077B2E4a080070`; the implementation's `initialize()` always reverts with `InvalidInitialization()` (expected behind a proxy). Test state at the proxy, never at the listed implementation.
- Pool TVL is 0.9 AUDIT (fractions of a cent); the treasury Safe holds 10,001.75 AUDIT; the only meaningful depositor withdrew 100k AUDIT before the listing. Critical "theft of Discount Pool funds" has no payable impact.
- Agent app backend `agents-backend.audite.one` is NXDOMAIN and outside auditone.io; the agent app is dead.
- Public API `/generateCoupons` and `/getKycStatusOfMember` gate on a private organisation code; no public path.
- Remaining surface is web: client-controlled `X-Unit-Id` tenant header in cockpit, document/contract IDOR including WOPI config, and contract OTP injection in client. Reward ceiling is High $3k.

Verdict: skip for contract loss-of-funds. Re-open only if AuditOne deploys a new DiscountPool with real TVL or changes the web auth/tenant model.
