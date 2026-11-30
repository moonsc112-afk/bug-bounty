# Google VRP surface map

Use this before ranking Google web/API surfaces. The live rules page is authoritative; reward numbers and scope change.

## Programs

- Google and Alphabet VRP: web apps, account, Gmail, Search, Pay, Workspace, and other Google-owned services.
- Cloud VRP: Google Cloud products and web services.
- AI VRP: AI/GenAI products, including Gemini and Workspace AI surfaces.
- Abuse VRP: abuse and platform-integrity issues.
- Google Mobile VRP: first-party Android apps (Google, Fitbit, Nest, Waymo, Waze).
- Android & Devices VRP: Pixel, Nest, Fitbit, watches, and platform/device issues.
- Chrome, ChromeOS, Chrome Extensions, OSS, and Patch Rewards are separate programs.

Do not route a first-party app finding to the web VRP, or a platform finding to Mobile VRP. The program pages define the split.

## Domain tiers and reward shape

Google ranks the application by domain tier and the bug by information tier or action criticality. Typical classes:

| Tier | Meaning |
|---|---|
| T0 | Critical domains where XSS/RCE compromises an account or executes code |
| T1 | High-sensitivity Google applications |
| T2 | Normal Google applications, including most `*.google.com`, YouTube, Blogger, AdMob |
| T3a | Acquisition Tier 0/1 domains |
| T3b | Other acquisitions and sandboxed/low-priority apps |

Representative T2 rewards, before the report-quality multiplier:

| Class | T2 reward |
|---|---|
| RCE server (S0) | $75,000 |
| Logic flaw, Information Tier 0 or Critical Action (S2a) | $31,337 |
| Logic flaw, Information Tier 1 or Impactful Action (S2b) | $13,337 |
| Logic flaw, Information Tier 2 or Moderate Action (S2c) | $3,133.7 |
| Client code execution/XSS (C0) | $10,000 |
| CSRF/XSLeak/clickjacking, Tier 0 or Critical Action (C1a) | $7,500 |

T0/T1 pay more; T3a/T3b pay much less. The report-quality multiplier is 0.8x for low quality, 1x for good, 1.2x for exceptional with a $5,000 cap. A clear attack scenario and a minimal PoC matter more than a long narrative; AI slop is a downgrade factor.

## Surface order for a solo hunter

1. **Authorization and logic flaws on T2.** IDOR, BOLA, role escalation, cross-tenant access, share/export bypass, billing object access, API-key object access. Google's own examples name "direct object reference" and "remote user impersonation" for S2. This is the cheapest payable class: two accounts plus an object-role matrix, no exploit development.
2. **AI VRP cross-account issues.** S1 Rogue Actions (flagship $20,000), S2 Sensitive Data Exfiltration ($15,000), A3 Context Manipulation ($5,000 flagship). The impact must cross an account boundary and be persistent or hidden. Jailbreaks, hallucinations, guardrail bypasses, and non-sensitive prompt extraction are explicitly non-qualifying.
3. **XS-Leak, CSRF, and clickjacking on state-changing flows.** C1a T2 pays $7,500. Many hunters focus on XSS; these classes are less crowded, but modern SameSite cookies reduce the surface.
4. **Cloud VRP IAM and tenant isolation.** Cross-project access, service-account impersonation, metadata SSRF, Cloud Run/Functions URL fetch, storage ACL bypass. Higher ceiling but needs GCP fluency and test projects.
5. **XSS on T2.** C0 pays $10,000, but Google's CSP and framework hardening make it competitive and duplicate-prone.
6. **Chrome and Android platform.** High ceiling, low probability for a solo web hunter. Memory-safety work needs a dedicated exploit toolchain; do not rank it as a first target.

## High-probability Google surfaces

- Cloud console and Cloud APIs: project IDs, billing account IDs, service accounts, IAM bindings, API keys.
- AI Studio and Gemini: project/API-key objects, conversation/file objects, sharing, agent tools, cross-account memory or context.
- Workspace: Drive sharing, Calendar invites, Gmail delegated access, admin roles, cross-tenant membership.
- Google Pay merchant: payment methods, invoices, transactions, refunds, business profiles.
- Firebase: project members, Realtime Database/Firestore rules, Storage rules, Cloud Functions.
- Blogger, AdMob, YouTube Studio: content ownership, monetization settings, channel permissions.
- Acquisitions: lower security maturity but lower reward; respect the six-month blackout for new acquisitions.

## Gates and pitfalls

- Test only your own accounts. Never read another user's data to prove a point; stop at the first proof.
- No DoS, volumetric testing, spam, or black-hat SEO. Google's code of conduct treats those as out of scope.
- A missing header, version banner, self-XSS, open redirect alone, or public API key is not a finding.
- The report needs a valid attack scenario and a concrete victim impact. "Could be used for" and speculative impact are downgraded.
- Check disclosed reports and Bug Hunter University before deep work; Google VRP is duplicate-heavy.
- AI VRP rejects policy-violating content generation, guardrail bypass, hallucination, and non-sensitive prompt extraction. A cross-account memory poisoning or rogue action is the payable shape.
- Google Mobile VRP rejects attacks that require a rooted device, hardcoded API keys, StrandHogg/tapjacking variants, and bugs that do not work on the latest OS. Reproduce on a non-root device when the program requires it.
- The Google Play Security Reward Program was wound down. Third-party APK bounties are company-specific programs, not a Google-wide APK bounty.
