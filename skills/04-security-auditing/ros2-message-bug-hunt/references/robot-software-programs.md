# Robot software and firmware reporting landscape

Use when a finding sits in robot software beyond a single ROS 2 package, or when the question is which robot or firmware program to submit to.

## Open-source robot software

| Program | Scope | Contact | Cash | Disclosure | AI policy |
|---|---|---|---|---|---|
| ROS 2 / Open Robotics | REP-2005 common packages | security@openrobotics.org | No | 90 days, safe harbor, no testing operating robots | Not published |
| PX4 | Flight controller, MAVLink, uXRCE-DDS, Zenoh | GitHub Security Advisories | No | GitHub advisory | AI-assisted findings must be a public PR with a fix, not a private advisory; reproducer stays private; SITL reproducer expected |
| ArduPilot | Vehicle firmware, MAVLink2 signing, secure boot, Remote ID | GitHub issues | No | Public issue | Disclose AI/fuzzer use; reproduce on current master; security boundary excludes the physical link |

## Vendor firmware

| Program | Scope | Cash | Notes |
|---|---|---|---|
| Unitree | Robot dog/humanoid, app, cloud | $20-$5k | AI report rules; first reporter; disclosure permission |
| iRobot | Roomba, cloud API | $100-$4.5k | Bugcrowd; no automated scanners; no disclosure |
| Yarbo | Robot yard, OTA, cloud | $100-$15k | KYC; hardware testing needs written authorization |
| DJI | Drone firmware | Up to ¥220k | EOL out of scope |
| AgiBot | Humanoid/quadruped/industrial, AI models | No cash | Broad VDP; safe harbor; CVE/EUVD |
| Boston Dynamics | Spot/Stretch/Atlas | No cash | VDP |
| Universal Robots | Cobot, controller, MiR | No cash | Teradyne PSIRT; safety escalation |
| ABB/FANUC | Industrial robot/ICS | No cash | VDP forms |
| Roborock/Ecovacs/Dreame | Robot vacuum, app, cloud | No cash or unclear | Good for practice, not income |

## AI-assisted findings: decide before filing

The AI policy decides the channel, so read it before any submission.

- PX4: AI-assisted findings are public by policy. Open a pull request with a fix. Do not file a private advisory. The reproducer is the exception and stays private. This path cannot also be a ZDI case.
- ArduPilot: report through a public GitHub issue and state that a fuzzer or AI assistant found it. A public issue makes the finding ineligible for ZDI.
- ROS 2: the VDP email is private and has no published AI clause. If the finding is high-impact and sellable, submit to ZDI before emailing Open Robotics. A vendor submission makes it ineligible for ZDI.
- Unitree: read the AI-report rules before submitting. Low-quality AI reports are filtered.
- iRobot/Yarbo: scanner output or AI-generated reports without a working PoC are commonly rejected.

## Channel decision

| Situation | Channel |
|---|---|
| Manual high-impact finding, want cash | ZDI first, no upstream contact |
| AI-assisted PX4 finding | Public PR with fix, no ZDI |
| AI-assisted ArduPilot finding | Public issue, no ZDI |
| Vendor firmware finding | Vendor VDP/bounty; ZDI only if widely deployed and vendor not contacted |
| Want a fix and credit, no cash | Upstream VDP |
| Full exploit chain | Crowdfense or Pwn2Own |

## Other zero-day channels

| Channel | Model | Use when |
|---|---|---|
| ZDI | Coordinated, exclusive | High-impact robot/ICS/enterprise bug, want a safe paid route |
| Pwn2Own | Contest, vendor disclosure | Full chain, can demo in person |
| SSD Secure Disclosure | Coordinated, fast payout | Want a quick coordinated payout with credit |
| Crowdfense | Private acquisition, full chains | Weaponized chain, accept no public disclosure |
| Zerodium | Private acquisition, no disclosure | High-end exploit, no disclosure wanted |
| Operation Zero | Russian acquisition | Avoid: sanctions and legal risk |

## Local Indonesia

| Venue | Scope | Reward | Notes |
|---|---|---|---|
| RedStorm | Crowdsourced web app | P1 Rp 2jt, P2 Rp 1jt, P3 Rp 500k | Monthly payout; local portfolio |
| JULO | Fintech web/API/mobile | Private | Invite via security@julo.co.id |
| Zid.sa | E-commerce SaaS | $150-$1k | Self-hosted example |
| Bali Gov | Provincial systems | Certificate | No cash |
| Zentara/Tjakrabirawa/Jadi Hacker | Managed/local platforms | Varies | Not public marketplaces |

## Pitfalls

- A public issue or PR before ZDI makes the finding ineligible. This includes PX4 and ArduPilot.
- PX4's AI policy is the opposite of a private bounty: AI-assisted findings must be public. Do not file a private advisory.
- ArduPilot's security boundary excludes the physical link. A crash from malformed MAVLink is a robustness bug unless it defeats MAVLink2 signing, secure firmware, or Remote ID.
- Testing an operating robot without owner consent violates the ROS 2 policy and is a safety risk.
- Most robot vendors run VDPs with no cash. Do not spend hardware time assuming a payout.
- Hardware testing often needs written authorization; Yarbo states it explicitly.
- ZDI DoS acceptance is rare. A DoS-only robot finding is a low-probability payout.
