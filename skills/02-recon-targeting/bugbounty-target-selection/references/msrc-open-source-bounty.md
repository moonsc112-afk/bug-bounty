# Vendor-run open source bounty programs (MSRC Open Source and similar)

A vendor-run OSS program pays for bugs in its own public repositories, not for
deployed contracts. Read it as a library-security target: language toolchain,
library attack surface, and a reproducibility gate tied to the maintained
branch. Re-verify every number on the program page before use; vendor terms
change without notice.

## Program shape

- Award range and tiers live on the policy page, usually as an HTML table by
  severity and report completeness. Recover it from raw HTML; text extraction
  collapses the table (recipe in `shared-security-post-vetting`, section
  "Bounty program scope post").
- Eligible findings are typically Critical or Important only, reproducible on the
  most recent maintained branch. Moderate and Low often pay nothing, and an
  incomplete Critical can pay less than a complete Important; read the whole row.
- Submission goes through the vendor's own researcher portal, not a platform
  escrow. Account creation, KYC and submission stay with the operator.
- Typical payable classes: deserialization, code injection, authentication,
  SQLi/command injection, SSRF, improper access control, XSS, CI workflow bugs.

## Task shape

The work is a library audit plus a lab, not a fork test:

1. Confirm the scope repo resolves (HTML and API). A listed repo can be private,
   renamed or down for incident response; the reproducibility gate is unmeetable
   until it returns.
2. If it is down, audit the last clean published package and pin the version; see
   `agent-mcp-codebase-audit` section 2h and its `references/ifc-label-audit.md`.
3. Read the out-of-scope list before choosing a class. Carve-outs routinely
   exclude samples/tutorials/debug UIs, dependency confusion, and one specific
   class the maintainers are tired of receiving.
4. Check for the local-impact exception. Some vendors exclude "local machine
   only" findings globally but name exceptions (for example VS Code, TypeScript,
   Monaco, PowerShell and an agent framework). For those repos, local approval
   bypass, sandbox escape and file-containment bugs are payable, which is the
   opposite of most web programs.
5. Price completeness, not just severity. A reproducible end-to-end chain with
   impact beats a scarier label with a partial report.

## Microsoft Agent Framework specifics

- Listed in the MSRC Open Source program scope alongside Azure SDKs, FluentUI,
  PowerShell 7, TypeScript, VS Code, Monaco and MsQuic.
- `microsoft/semantic-kernel` and `microsoft/autogen` are explicitly NOT in this
  program, even though the Agent Framework is their successor. Do not audit them
  expecting a payout here.
- Out of scope for this repo: files under `samples/`, tutorials and quickstarts,
  demo or local-testing components (the bundled debug UI is named), dependency
  confusion, and pickle deserialization reports where the attacker must already
  have write access to the checkpoint storage backend.
- Local-impact bugs ARE in scope here (the named local-impact exception), so the
  interesting surfaces are the security middleware (information-flow labels),
  tool approval and auto-approval rules, the file-access provider's root
  containment, and the MCP trust boundary. Expect the obvious versions of each to
  be closed or documented; hunt the seams (compaction, sub-agents, history,
  wire formats) instead.
- Multi-language: Python, .NET and Go implementations ship separately. The Python
  package can have a supply-chain incident independent of the repo, so pin the
  last clean release and check OSV before installing.

## Selection verdict

Good fit when the operator already does agent/library security and wants a
vendor-paid finding without platform reputation gates. Bad fit as a
loss-of-funds substitute: these are library bugs, paid in hundreds to low tens of
thousands, and the reproducibility gate plus the maintained-branch requirement
means a dead repo pauses the whole engagement.
