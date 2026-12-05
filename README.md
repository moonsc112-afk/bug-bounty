# Bug Bounty Skills

Kumpulan skill untuk perburuan bug, audit smart contract, redteam, validasi PoC, dan pelaporan. Disusun dari library skill Hermes dan disinkronkan ulang.

**178 skill aktif**, **19 arsip**, **803 file**. File pendukung (references, scripts, templates) ikut disalin.

## Struktur

- `BUG_BOUNTY_SKILLS.md` - seluruh isi skill dalam satu file.
- `skills/<kategori>/<nama>/SKILL.md` - skill per file.
- `skills/<kategori>/<nama>/` - file pendukung di folder yang sama.

## Kategori

| Kategori | Jumlah | Fokus |
|---|---:|---|
| [01-web-api-hunting](skills/01-web-api-hunting/) | 61 | Web/API, XSS, SSRF, SQLi, OAuth, JWT, GraphQL, MQTT, business logic |
| [02-recon-targeting](skills/02-recon-targeting/) | 21 | Target selection, scope watch, OSINT, agentic hunt, writeup intel |
| [03-web3-smart-contract](skills/03-web3-smart-contract/) | 24 | EVM, Solana, Sui, Starknet, NEAR, Stellar, IOTA, DeFi, bridges |
| [04-security-auditing](skills/04-security-auditing/) | 26 | Audit kode, agent/MCP, mobile, desktop, cloud, native, robotics |
| [05-validation-reporting](skills/05-validation-reporting/) | 10 | Validasi finding, PoC, evidence hygiene, Bugcrowd/Sherlock reporting |
| [06-supporting](skills/06-supporting/) | 14 | QA, debugging, offload, scraping, skill tooling |
| [07-redteam-offensive](skills/07-redteam-offensive/) | 22 | Wi-Fi, Bluetooth, SDR, AD, exploit dev, TOCTOU, NetExec, mitigasi |

## Daftar Skill Aktif

### 01-web-api-hunting

| Skill | Deskripsi |
|---|---|
| [`deserialization-hunt`](skills/01-web-api-hunting/deserialization-hunt/SKILL.md) | Use when a request carries serialized Java, PHP, or .NET. |
| [`dom-clobbering-hunt`](skills/01-web-api-hunting/dom-clobbering-hunt/SKILL.md) | Use when HTML injection survives but script does not. |
| [`hunt-api-misconfig`](skills/01-web-api-hunting/hunt-api-misconfig/SKILL.md) | Use when hunting API misconfiguration. |
| [`hunt-aspnet`](skills/01-web-api-hunting/hunt-aspnet/SKILL.md) | Use when hunting ASP.NET surface. |
| [`hunt-ato`](skills/01-web-api-hunting/hunt-ato/SKILL.md) | Use when hunting account takeover paths. |
| [`hunt-auth-bypass`](skills/01-web-api-hunting/hunt-auth-bypass/SKILL.md) | Use when hunting auth bypass. |
| [`hunt-brute-force`](skills/01-web-api-hunting/hunt-brute-force/SKILL.md) | Use when hunting brute-force limits. |
| [`hunt-business-logic`](skills/01-web-api-hunting/hunt-business-logic/SKILL.md) | Use when hunting business logic bugs. |
| [`hunt-cache-poison`](skills/01-web-api-hunting/hunt-cache-poison/SKILL.md) | Use when hunting cache poisoning. |
| [`hunt-captcha-bypass`](skills/01-web-api-hunting/hunt-captcha-bypass/SKILL.md) | Use when hunting CAPTCHA bypass. |
| [`hunt-cicd`](skills/01-web-api-hunting/hunt-cicd/SKILL.md) | Use when hunting CI/CD pipeline bugs. |
| [`hunt-clickjacking`](skills/01-web-api-hunting/hunt-clickjacking/SKILL.md) | Use when hunting clickjacking. |
| [`hunt-cloud-misconfig`](skills/01-web-api-hunting/hunt-cloud-misconfig/SKILL.md) | Use when hunting cloud misconfig. |
| [`hunt-cors`](skills/01-web-api-hunting/hunt-cors/SKILL.md) | Use when hunting CORS misconfig. |
| [`hunt-csrf`](skills/01-web-api-hunting/hunt-csrf/SKILL.md) | Use when hunting CSRF. |
| [`hunt-deserialization`](skills/01-web-api-hunting/hunt-deserialization/SKILL.md) | Use when hunting deserialization bugs. |
| [`hunt-dispatch`](skills/01-web-api-hunting/hunt-dispatch/SKILL.md) | Use to route a hunt to the right skill set. |
| [`hunt-dom`](skills/01-web-api-hunting/hunt-dom/SKILL.md) | Use when hunting client-side DOM bugs. |
| [`hunt-exceptional-conditions`](skills/01-web-api-hunting/hunt-exceptional-conditions/SKILL.md) | Use when testing malformed-input handling. |
| [`hunt-file-upload`](skills/01-web-api-hunting/hunt-file-upload/SKILL.md) | Use when hunting file upload bugs. |
| [`hunt-fintech-graphql`](skills/01-web-api-hunting/hunt-fintech-graphql/SKILL.md) | Use when hunting fintech GraphQL bugs. |
| [`hunt-forgot-password`](skills/01-web-api-hunting/hunt-forgot-password/SKILL.md) | Use when hunting password reset flaws. |
| [`hunt-graphql`](skills/01-web-api-hunting/hunt-graphql/SKILL.md) | Use when hunting GraphQL bugs. |
| [`hunt-grpc`](skills/01-web-api-hunting/hunt-grpc/SKILL.md) | Use when hunting gRPC bugs. |
| [`hunt-host-header`](skills/01-web-api-hunting/hunt-host-header/SKILL.md) | Use when hunting host header injection. |
| [`hunt-html-injection`](skills/01-web-api-hunting/hunt-html-injection/SKILL.md) | Use when hunting HTML injection. |
| [`hunt-http-smuggling`](skills/01-web-api-hunting/hunt-http-smuggling/SKILL.md) | Use when hunting HTTP request smuggling. |
| [`hunt-idor`](skills/01-web-api-hunting/hunt-idor/SKILL.md) | Use when hunting IDOR. |
| [`hunt-jwt-crypto`](skills/01-web-api-hunting/hunt-jwt-crypto/SKILL.md) | Use when hunting JWT crypto flaws. |
| [`hunt-k8s`](skills/01-web-api-hunting/hunt-k8s/SKILL.md) | Use when hunting Kubernetes and Docker. |
| [`hunt-laravel`](skills/01-web-api-hunting/hunt-laravel/SKILL.md) | Use when hunting Laravel bugs. |
| [`hunt-ldap`](skills/01-web-api-hunting/hunt-ldap/SKILL.md) | Use when hunting LDAP or XPath injection. |
| [`hunt-lfi`](skills/01-web-api-hunting/hunt-lfi/SKILL.md) | Use when hunting LFI, RFI and traversal. |
| [`hunt-llm-ai`](skills/01-web-api-hunting/hunt-llm-ai/SKILL.md) | Use when hunting LLM feature bugs. |
| [`hunt-mfa-bypass`](skills/01-web-api-hunting/hunt-mfa-bypass/SKILL.md) | Use when hunting MFA bypass. |
| [`hunt-misc`](skills/01-web-api-hunting/hunt-misc/SKILL.md) | Use when hunting uncategorized web bugs. |
| [`hunt-nextjs`](skills/01-web-api-hunting/hunt-nextjs/SKILL.md) | Use when hunting Next.js bugs. |
| [`hunt-nodejs`](skills/01-web-api-hunting/hunt-nodejs/SKILL.md) | Use when hunting Node.js bugs. |
| [`hunt-nosqli`](skills/01-web-api-hunting/hunt-nosqli/SKILL.md) | Use when hunting NoSQL injection. |
| [`hunt-ntlm-info`](skills/01-web-api-hunting/hunt-ntlm-info/SKILL.md) | Use when hunting NTLM leaks on IIS. |
| [`hunt-oauth`](skills/01-web-api-hunting/hunt-oauth/SKILL.md) | Use when hunting OAuth flows. |
| [`hunt-open-redirect`](skills/01-web-api-hunting/hunt-open-redirect/SKILL.md) | Use when hunting open redirect. |
| [`hunt-race-condition`](skills/01-web-api-hunting/hunt-race-condition/SKILL.md) | Use when hunting race conditions. |
| [`hunt-rag-vector`](skills/01-web-api-hunting/hunt-rag-vector/SKILL.md) | Use when hunting RAG vector-layer flaws. |
| [`hunt-rce`](skills/01-web-api-hunting/hunt-rce/SKILL.md) | Use when hunting RCE. |
| [`hunt-saml`](skills/01-web-api-hunting/hunt-saml/SKILL.md) | Use when hunting SAML and SSO attacks. |
| [`hunt-session`](skills/01-web-api-hunting/hunt-session/SKILL.md) | Use when hunting session management bugs. |
| [`hunt-shadow-api`](skills/01-web-api-hunting/hunt-shadow-api/SKILL.md) | Use when hunting shadow API surface. |
| [`hunt-sharepoint`](skills/01-web-api-hunting/hunt-sharepoint/SKILL.md) | Use when hunting SharePoint on-prem. |
| [`hunt-source-leak`](skills/01-web-api-hunting/hunt-source-leak/SKILL.md) | Use when hunting source and build leaks. |
| [`hunt-spa-api`](skills/01-web-api-hunting/hunt-spa-api/SKILL.md) | Use when mapping a SPA's hidden API. |
| [`hunt-springboot`](skills/01-web-api-hunting/hunt-springboot/SKILL.md) | Use when hunting Spring Boot bugs. |
| [`hunt-sqli`](skills/01-web-api-hunting/hunt-sqli/SKILL.md) | Use when hunting SQL injection. |
| [`hunt-ssrf`](skills/01-web-api-hunting/hunt-ssrf/SKILL.md) | Use when hunting SSRF. |
| [`hunt-ssti`](skills/01-web-api-hunting/hunt-ssti/SKILL.md) | Use when hunting template injection. |
| [`hunt-subdomain`](skills/01-web-api-hunting/hunt-subdomain/SKILL.md) | Use when hunting subdomain takeover. |
| [`hunt-tls-network`](skills/01-web-api-hunting/hunt-tls-network/SKILL.md) | Use when hunting TLS and DNS misconfig. |
| [`hunt-websocket`](skills/01-web-api-hunting/hunt-websocket/SKILL.md) | Use when hunting WebSocket bugs. |
| [`hunt-xss`](skills/01-web-api-hunting/hunt-xss/SKILL.md) | Use when hunting XSS. |
| [`hunt-xxe`](skills/01-web-api-hunting/hunt-xxe/SKILL.md) | Use when hunting XXE. |
| [`mqtt-topic-acl-probe`](skills/01-web-api-hunting/mqtt-topic-acl-probe/SKILL.md) | Use when proving MQTT topic ACL gaps safely. |

### 02-recon-targeting

| Skill | Deskripsi |
|---|---|
| [`audit-competition-hunt`](skills/02-recon-targeting/audit-competition-hunt/SKILL.md) | Use when entering a smart-contract audit competition. |
| [`bb-methodology`](skills/02-recon-targeting/bb-methodology/SKILL.md) | Use at the start of a bounty session. |
| [`bounty-hunt-pipeline`](skills/02-recon-targeting/bounty-hunt-pipeline/SKILL.md) | Use to route a bounty engagement P0-P6 end to end. |
| [`bounty-target-verdicts`](skills/02-recon-targeting/bounty-target-verdicts/SKILL.md) | Use when picking a bounty target: check past verdicts. |
| [`bug-bounty`](skills/02-recon-targeting/bug-bounty/SKILL.md) | Use to run a bounty end to end. |
| [`bugbounty-fyi-monitor`](skills/02-recon-targeting/bugbounty-fyi-monitor/SKILL.md) | Use when monitoring/scraping bugbounty.fyi bounties. |
| [`bugbounty-payout-negotiation`](skills/02-recon-targeting/bugbounty-payout-negotiation/SKILL.md) | Use when negotiating a bounty payout or dispute. |
| [`bugbounty-target-selection`](skills/02-recon-targeting/bugbounty-target-selection/SKILL.md) | Use when choosing a bounty target or platform: gates, scope. |
| [`chain-scope-guard`](skills/02-recon-targeting/chain-scope-guard/SKILL.md) | Use before testing EVM/Solana bounty targets: enforce scope. |
| [`hackenproof-scope-watch`](skills/02-recon-targeting/hackenproof-scope-watch/SKILL.md) | Use when watching HackenProof program scopes for changes. |
| [`new-feature-bug-hunt`](skills/02-recon-targeting/new-feature-bug-hunt/SKILL.md) | Use when hunting bugs in newly released features. |
| [`offensive-osint`](skills/02-recon-targeting/offensive-osint/SKILL.md) | Use for external recon and OSINT. |
| [`opportunity-vetting`](skills/02-recon-targeting/opportunity-vetting/SKILL.md) | Use when vetting shared posts, bounty terms, or liveness. |
| [`osint-methodology`](skills/02-recon-targeting/osint-methodology/SKILL.md) | Use to plan OSINT for red-team recon. |
| [`security-arsenal`](skills/02-recon-targeting/security-arsenal/SKILL.md) | Use for payload and bypass references. |
| [`supply-chain-attack-recon`](skills/02-recon-targeting/supply-chain-attack-recon/SKILL.md) | Use for supply-chain attack surface recon. |
| [`web-api-bounty-hunt`](skills/02-recon-targeting/web-api-bounty-hunt/SKILL.md) | Use when hunting bugs in a web/API/OAuth/MCP bounty target. |
| [`web2-recon`](skills/02-recon-targeting/web2-recon/SKILL.md) | Use for web2 recon pipeline. |
| [`writeup-intel-digest`](skills/02-recon-targeting/writeup-intel-digest/SKILL.md) | Use when shared X links need a verified digest. |
| [`x-profile-intel-vetting`](skills/02-recon-targeting/x-profile-intel-vetting/SKILL.md) | Vet X hunter posts: cards, payloads, profile windows. |
| [`agentic-hunt-pipeline`](skills/02-recon-targeting/agentic-hunt-pipeline/SKILL.md) | Use for Open-Kritt, agent hunt, promptfoo, DeepEval. |

### 03-web3-smart-contract

| Skill | Deskripsi |
|---|---|
| [`bug-bounty-harness-engineering`](skills/03-web3-smart-contract/bug-bounty-harness-engineering/SKILL.md) | Use when building a bug bounty harness and ground-truth lab. |
| [`defi-attack-patterns`](skills/03-web3-smart-contract/defi-attack-patterns/SKILL.md) | Use when analyzing DeFi attack patterns. |
| [`defi-audit-reports`](skills/03-web3-smart-contract/defi-audit-reports/SKILL.md) | Use when writing DeFi reports: search 6.5k audits. |
| [`defi-bounty-predive`](skills/03-web3-smart-contract/defi-bounty-predive/SKILL.md) | Use before DeFi audits: target go/no-go and bug patterns. |
| [`defi-poc-search`](skills/03-web3-smart-contract/defi-poc-search/SKILL.md) | Use when hunting DeFi bugs: search 929 exploit PoCs. |
| [`evm-bounty-source-audit`](skills/03-web3-smart-contract/evm-bounty-source-audit/SKILL.md) | Use when bounty-auditing contracts: acquire, PoC, deliver. |
| [`evm-defi-bounty-audit`](skills/03-web3-smart-contract/evm-defi-bounty-audit/SKILL.md) | Use when auditing EVM DeFi bounties: scope, fork PoC, fuzz. |
| [`foundry-audit-harness`](skills/03-web3-smart-contract/foundry-audit-harness/SKILL.md) | Use when building Foundry invariant harnesses for audits. |
| [`hyperbridge-bounty-audit`](skills/03-web3-smart-contract/hyperbridge-bounty-audit/SKILL.md) | Use when auditing Hyperbridge/ISMP cross-chain code. |
| [`meme-coin-audit`](skills/03-web3-smart-contract/meme-coin-audit/SKILL.md) | Use when auditing meme coins for rugs. |
| [`onchain-tx-forensics`](skills/03-web3-smart-contract/onchain-tx-forensics/SKILL.md) | Use when a tx reverts: replay, read trace, map to bug. |
| [`relay-protocol-audit`](skills/03-web3-smart-contract/relay-protocol-audit/SKILL.md) | Use when auditing Relay Protocol bounties: map, seams. |
| [`smart-contract-vulnerabilities`](skills/03-web3-smart-contract/smart-contract-vulnerabilities/SKILL.md) | Use when auditing smart contracts. |
| [`solana-bounty-onchain-poc`](skills/03-web3-smart-contract/solana-bounty-onchain-poc/SKILL.md) | Use when proving Solana bugs against deployed bytecode. |
| [`solana-dapp-scope-map`](skills/03-web3-smart-contract/solana-dapp-scope-map/SKILL.md) | Use when mapping a Solana dApp frontend to on-chain scope. |
| [`solana-vulnerability-scanner`](skills/03-web3-smart-contract/solana-vulnerability-scanner/SKILL.md) | Use when auditing Solana/Anchor programs for platform bugs. |
| [`starknet-cairo-bounty-audit`](skills/03-web3-smart-contract/starknet-cairo-bounty-audit/SKILL.md) | Use when auditing Starknet/Cairo bounty programs. |
| [`sui-deployed-package-audit`](skills/03-web3-smart-contract/sui-deployed-package-audit/SKILL.md) | Use when auditing deployed Sui Move bytecode without source. |
| [`vyper-solidity-bounty-hunt`](skills/03-web3-smart-contract/vyper-solidity-bounty-hunt/SKILL.md) | Use for Vyper/Solidity EVM bounty hunts: build, PoC, report. |
| [`wallet-sdk-security-audit`](skills/03-web3-smart-contract/wallet-sdk-security-audit/SKILL.md) | Use when auditing a wallet SDK/CLI: keys, signing, policy. |
| [`web3-audit`](skills/03-web3-smart-contract/web3-audit/SKILL.md) | Use when auditing DeFi contracts. |
| [`mint-claim-vetting`](skills/03-web3-smart-contract/mint-claim-vetting/SKILL.md) | Use when checking NFT mint eligibility or claim-site safety. |
| [`trac-msb-audit`](skills/03-web3-smart-contract/trac-msb-audit/SKILL.md) | Use when auditing Trac MSB or its testnet challenge. |
| [`non-evm-contract-audit`](skills/03-web3-smart-contract/non-evm-contract-audit/SKILL.md) | Use when auditing Stellar or IOTA Move contracts. |

### 04-security-auditing

| Skill | Deskripsi |
|---|---|
| [`agent-mcp-codebase-audit`](skills/04-security-auditing/agent-mcp-codebase-audit/SKILL.md) | Use when auditing agents. Trace untrusted text to sinks. |
| [`android-app-security-review`](skills/04-security-auditing/android-app-security-review/SKILL.md) | Use when auditing an Android APK for security bugs. |
| [`apk-redteam-pipeline`](skills/04-security-auditing/apk-redteam-pipeline/SKILL.md) | Use for Android APK red-team pipeline. |
| [`bb-local-toolkit`](skills/04-security-auditing/bb-local-toolkit/SKILL.md) | Use for local bug bounty tool paths; routes to bug-bounty. |
| [`browser-extension-security-audit`](skills/04-security-auditing/browser-extension-security-audit/SKILL.md) | Use when auditing browser wallet or companion extensions. |
| [`cloud-iam-deep`](skills/04-security-auditing/cloud-iam-deep/SKILL.md) | Use for AWS/Azure/GCP IAM attack chains. |
| [`cspt-client-side-path-hunt`](skills/04-security-auditing/cspt-client-side-path-hunt/SKILL.md) | Use when hunting CSPT/CSRFg: URL-controlled path sinks. |
| [`electron-app-hardening`](skills/04-security-auditing/electron-app-hardening/SKILL.md) | Use when auditing Electron or WebView2 desktop apps. |
| [`enterprise-vpn-attack`](skills/04-security-auditing/enterprise-vpn-attack/SKILL.md) | Use against SSL VPN appliances. |
| [`exploit-completion`](skills/04-security-auditing/exploit-completion/SKILL.md) | Use when an exploit attempt stalls. |
| [`installer-static-triage`](skills/04-security-auditing/installer-static-triage/SKILL.md) | Use before running installers: hash, sign, MSI, NSIS, PKG. |
| [`ios-redteam-pipeline`](skills/04-security-auditing/ios-redteam-pipeline/SKILL.md) | Use for iOS IPA red-team pipeline. |
| [`llm-fuzz-harness-eval`](skills/04-security-auditing/llm-fuzz-harness-eval/SKILL.md) | Vet/run LLM fuzz harnesses like STITCH vs libFuzzer. |
| [`m365-entra-attack`](skills/04-security-auditing/m365-entra-attack/SKILL.md) | Use for M365 and Entra ID attack chains. |
| [`mid-engagement-ir-detection`](skills/04-security-auditing/mid-engagement-ir-detection/SKILL.md) | Use to detect SOC patches mid-engagement. |
| [`msrc-oss-bounty-maf`](skills/04-security-auditing/msrc-oss-bounty-maf/SKILL.md) | Use when hunting MAF/MSRC open-source bounty bugs. |
| [`okta-attack`](skills/04-security-auditing/okta-attack/SKILL.md) | Use for Okta IdP attack chains. |
| [`race-condition-web-api`](skills/04-security-auditing/race-condition-web-api/SKILL.md) | Use when hunting Web/API race or TOCTOU. Burst repro steps. |
| [`redteam-mindset`](skills/04-security-auditing/redteam-mindset/SKILL.md) | Use to hold coverage: breadth vs depth, no early stop. |
| [`ros2-message-bug-hunt`](skills/04-security-auditing/ros2-message-bug-hunt/SKILL.md) | Use when auditing ROS 2 packages for message-driven bugs. |
| [`security-audit`](skills/04-security-auditing/security-audit/SKILL.md) | Use when reviewing code for security bugs. |
| [`security-detection-research`](skills/04-security-auditing/security-detection-research/SKILL.md) | Use when auditing detection rules, IOCs, or agent telemetry. |
| [`skillspector-vetting`](skills/04-security-auditing/skillspector-vetting/SKILL.md) | Use when vetting a new skill or MCP. Scan and triage. |
| [`vmware-vcenter-attack`](skills/04-security-auditing/vmware-vcenter-attack/SKILL.md) | Use against VMware vCenter externally. |
| [`web-api-authz-matrix`](skills/04-security-auditing/web-api-authz-matrix/SKILL.md) | Use for IDOR/BOLA/BFLA: build the object-role matrix. |
| [`robotics-software-fuzzing`](skills/04-security-auditing/robotics-software-fuzzing/SKILL.md) | Use when fuzzing ROS 2, DDS/RTPS, RViz, or robot firmware. |

### 05-validation-reporting

| Skill | Deskripsi |
|---|---|
| [`browser-poc-verification`](skills/05-validation-reporting/browser-poc-verification/SKILL.md) | Use when verifying browser PoCs; reproduce and cross-check. |
| [`bugcrowd-reporting`](skills/05-validation-reporting/bugcrowd-reporting/SKILL.md) | Use on a Bugcrowd submission: VRT and severity ask. |
| [`evidence-hygiene`](skills/05-validation-reporting/evidence-hygiene/SKILL.md) | Use before capturing PoC evidence with PII. |
| [`finding-validation-gate`](skills/05-validation-reporting/finding-validation-gate/SKILL.md) | Use before submitting a bounty finding: validate and score. |
| [`recon-scope-triage`](skills/05-validation-reporting/recon-scope-triage/SKILL.md) | Use to triage recon output by ownership. |
| [`redteam-report-template`](skills/05-validation-reporting/redteam-report-template/SKILL.md) | Use to write a client red-team report. |
| [`report-writing`](skills/05-validation-reporting/report-writing/SKILL.md) | Use when writing a bounty report. |
| [`shared-security-post-vetting`](skills/05-validation-reporting/shared-security-post-vetting/SKILL.md) | Use when a shared post links a security repo/writeup. Vet. |
| [`triage-validation`](skills/05-validation-reporting/triage-validation/SKILL.md) | Use for CVSS tables and retraction templates. |
| [`report-draft-triage`](skills/05-validation-reporting/report-draft-triage/SKILL.md) | Use before submitting: triage a finished report draft. |

### 06-supporting

| Skill | Deskripsi |
|---|---|
| [`blocked-page-recovery`](skills/06-supporting/blocked-page-recovery/SKILL.md) | Use when a fetch is blocked: 403/429, paywall, WAF, x.com. |
| [`docker-agentic-offload`](skills/06-supporting/docker-agentic-offload/SKILL.md) | Use when offloading heavy builds to Docker sandbox. |
| [`dogfood`](skills/06-supporting/dogfood/SKILL.md) | Exploratory QA of web apps: find bugs, evidence, reports. |
| [`hermes-mcp-mantis-login`](skills/06-supporting/hermes-mcp-mantis-login/SKILL.md) | Mantis MCP OAuth fails? Install a bearer token in Hermes. |
| [`rea-static-analysis`](skills/06-supporting/rea-static-analysis/SKILL.md) | Use for native/app RE with REA or craft-anything triage. |
| [`simular-box-offload`](skills/06-supporting/simular-box-offload/SKILL.md) | Use when offloading heavy bounty builds to cloud sandboxes. |
| [`stealth-web-scraping`](skills/06-supporting/stealth-web-scraping/SKILL.md) | Use when a fetch is blocked: stealth browser, CLI, MCP. |
| [`systematic-debugging`](skills/06-supporting/systematic-debugging/SKILL.md) | 4-phase root cause debugging: understand bugs before fixing. |
| [`x-media-extract`](skills/06-supporting/x-media-extract/SKILL.md) | Use when an X post's payload is in media, not text. |
| [`session-crosscheck`](skills/06-supporting/session-crosscheck/SKILL.md) | Use when cross-checking past sessions for stale claims. |
| [`skill-authoring-patterns`](skills/06-supporting/skill-authoring-patterns/SKILL.md) | Use when writing or revising Hermes skills. |
| [`skill-eval-harness`](skills/06-supporting/skill-eval-harness/SKILL.md) | Use when building eval cases for Hermes skills. |
| [`skill-library-maintenance`](skills/06-supporting/skill-library-maintenance/SKILL.md) | Use when maintaining a Hermes skill library. |
| [`windows-console-flash-triage`](skills/06-supporting/windows-console-flash-triage/SKILL.md) | Use when cmd/console windows keep popping up on Windows. |

### 07-redteam-offensive

| Skill | Deskripsi |
|---|---|
| [`offensive-active-directory`](skills/07-redteam-offensive/offensive-active-directory/SKILL.md) | Use for internal AD attack methodology. |
| [`offensive-basic-exploitation`](skills/07-redteam-offensive/offensive-basic-exploitation/SKILL.md) | Use for week 5 exploitation basics. |
| [`offensive-bluetooth-ble`](skills/07-redteam-offensive/offensive-bluetooth-ble/SKILL.md) | Use for BLE attack methodology. |
| [`offensive-bluetooth-classic`](skills/07-redteam-offensive/offensive-bluetooth-classic/SKILL.md) | Use for Bluetooth Classic attacks. |
| [`offensive-crash-analysis`](skills/07-redteam-offensive/offensive-crash-analysis/SKILL.md) | Use for crash triage in exploit dev. |
| [`offensive-deauth-disassoc`](skills/07-redteam-offensive/offensive-deauth-disassoc/SKILL.md) | Use for 802.11 deauth attacks. |
| [`offensive-evil-twin`](skills/07-redteam-offensive/offensive-evil-twin/SKILL.md) | Use for evil twin and rogue AP work. |
| [`offensive-exploit-dev-course`](skills/07-redteam-offensive/offensive-exploit-dev-course/SKILL.md) | Use for the exploit dev course roadmap. |
| [`offensive-exploit-development`](skills/07-redteam-offensive/offensive-exploit-development/SKILL.md) | Use for exploit dev workflow and PoC. |
| [`offensive-krack-fragattacks`](skills/07-redteam-offensive/offensive-krack-fragattacks/SKILL.md) | Use for KRACK and FragAttacks. |
| [`offensive-lorawan-sub-ghz`](skills/07-redteam-offensive/offensive-lorawan-sub-ghz/SKILL.md) | Use for LoRaWAN and sub-GHz attacks. |
| [`offensive-mitigations`](skills/07-redteam-offensive/offensive-mitigations/SKILL.md) | Use for mitigation and bypass reference. |
| [`offensive-netexec`](skills/07-redteam-offensive/offensive-netexec/SKILL.md) | Use when working with NetExec. |
| [`offensive-toctou`](skills/07-redteam-offensive/offensive-toctou/SKILL.md) | Use for TOCTOU race exploitation. |
| [`offensive-wifi`](skills/07-redteam-offensive/offensive-wifi/SKILL.md) | Use for 802.11 red-team attacks. |
| [`offensive-wifi-recon`](skills/07-redteam-offensive/offensive-wifi-recon/SKILL.md) | Use for Wi-Fi recon and adapter setup. |
| [`offensive-wpa-enterprise`](skills/07-redteam-offensive/offensive-wpa-enterprise/SKILL.md) | Use for WPA-Enterprise (EAP) attacks. |
| [`offensive-wpa2-psk`](skills/07-redteam-offensive/offensive-wpa2-psk/SKILL.md) | Use for WPA2-PSK handshake attacks. |
| [`offensive-wpa3-sae`](skills/07-redteam-offensive/offensive-wpa3-sae/SKILL.md) | Use for WPA3/SAE attacks. |
| [`offensive-wps`](skills/07-redteam-offensive/offensive-wps/SKILL.md) | Use for WPS PIN attacks. |
| [`offensive-z-wave`](skills/07-redteam-offensive/offensive-z-wave/SKILL.md) | Use for Z-Wave sniffing and attacks. |
| [`offensive-zigbee-thread-matter`](skills/07-redteam-offensive/offensive-zigbee-thread-matter/SKILL.md) | Use for Zigbee, Thread and Matter. |

## Arsip

Skill berikut sudah tidak ada di library aktif, tetapi tetap disimpan agar tidak hilang.

| Skill | Kategori | Deskripsi |
|---|---|---|
| [`scoped-technical-brief`](skills/02-recon-targeting/scoped-technical-brief/SKILL.md) | 02-recon-targeting | Use when an AI over-refuses a security request. Scope it. |
| [`auction-curve-live-verification`](skills/03-web3-smart-contract/auction-curve-live-verification/SKILL.md) | 03-web3-smart-contract | Use when auditing live EVM Dutch auctions via archive RPC. |
| [`clementine-bridge-audit`](skills/03-web3-smart-contract/clementine-bridge-audit/SKILL.md) | 03-web3-smart-contract | Use when auditing Clementine/Citrea bridge, CLI, or node. |
| [`consensus-divergence-audit`](skills/03-web3-smart-contract/consensus-divergence-audit/SKILL.md) | 03-web3-smart-contract | Use when auditing multi-implementation consensus rules. |
| [`damn-vulnerable-defi-pocs`](skills/03-web3-smart-contract/damn-vulnerable-defi-pocs/SKILL.md) | 03-web3-smart-contract | Use when solving DVDF v4 challenges with Foundry PoCs. |
| [`evm-proxy-liveness-gate`](skills/03-web3-smart-contract/evm-proxy-liveness-gate/SKILL.md) | 03-web3-smart-contract | Use when a finding needs a live proxy. Prove liveness. |
| [`fluid-liquidity-audit`](skills/03-web3-smart-contract/fluid-liquidity-audit/SKILL.md) | 03-web3-smart-contract | Use when auditing Fluid/Instadapp live code or new scope. |
| [`go-reward-indexer-audit`](skills/03-web3-smart-contract/go-reward-indexer-audit/SKILL.md) | 03-web3-smart-contract | Use when auditing Go reward/staking indexers: harness. |
| [`near-bounty-audit`](skills/03-web3-smart-contract/near-bounty-audit/SKILL.md) | 03-web3-smart-contract | Use when auditing NEAR/Rust bounty targets. Verify bytecode. |
| [`native-code-vuln-reproduction`](skills/04-security-auditing/native-code-vuln-reproduction/SKILL.md) | 04-security-auditing | Use for native C/C++ PoCs: harness first, ASan on binary. |
| [`op-devstack-interop-harness`](skills/04-security-auditing/op-devstack-interop-harness/SKILL.md) | 04-security-auditing | Run OP Stack interop acceptance tests in a cloud sandbox. |
| [`windows-sandbox-hiding`](skills/04-security-auditing/windows-sandbox-hiding/SKILL.md) | 04-security-auditing | Use when hiding/detecting Windows sandboxes. Verify probes. |
| [`llm-audit-benchmark`](skills/05-validation-reporting/llm-audit-benchmark/SKILL.md) | 05-validation-reporting | Use when building an LLM audit benchmark. |
| [`sherlock-report-packaging`](skills/05-validation-reporting/sherlock-report-packaging/SKILL.md) | 05-validation-reporting | Use when packaging a bounty report for Sherlock submission. |
| [`chart-claim-verification`](skills/06-supporting/chart-claim-verification/SKILL.md) | 06-supporting | Use when checking a chart's numbers against live sources. |
| [`code-mode-mcp`](skills/06-supporting/code-mode-mcp/SKILL.md) | 06-supporting | Use when MCP tools flood context. Call them as code. |
| [`research-kb-builder`](skills/06-supporting/research-kb-builder/SKILL.md) | 06-supporting | Use when building a local KB from X threads and repos. |
| [`solana-anchor-local-test-env`](skills/06-supporting/solana-anchor-local-test-env/SKILL.md) | 06-supporting | Use when building/testing Anchor in WSL: toolchain and IDL. |
| [`x-timeline-to-roadmap`](skills/06-supporting/x-timeline-to-roadmap/SKILL.md) | 06-supporting | Use when turning an X profile feed into a cited roadmap. |

## Catatan

Konten skill bersifat generik dan tidak berisi kredensial. Gunakan sesuai scope program bounty masing-masing.
