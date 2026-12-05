# Report routes: ZDI, Pwn2Own, and robot vendors

## ZDI (Trend Micro)

ZDI is a coordinated disclosure program, not a broker. It buys previously
unpatched vulnerabilities, coordinates with the vendor, and publishes an advisory
after the fix. It does not sell exploits to other parties.

- Submit through the researcher portal, not email.
- Average first response is about two weeks.
- Payment is bank wire or mailed check, typically two to three weeks after an
offer is accepted. Identity is required; prepare the tax form.
- Researchers in Cuba, Iran, North Korea, Sudan, and Syria are not eligible.
- Each case is evaluated on deployment, privilege gained, default
  configuration, product importance, user interaction, exploit reliability, and
  attack surface.
- Good targets: operating systems, browsers, enterprise software, ICS/SCADA,
  widely deployed open-source libraries, and robot software with an existing
  advisory precedent such as ROS 2 and RViz.
- Rejected or rarely paid: XSS, DLL planting, ActiveX, live websites, gaming
  software, beta/preview/extended-support builds, already public bugs, bugs
  already submitted to the vendor, cheap denial of service, and most
  post-authentication issues.
- Exclusivity: no public disclosure, no sale, no vendor contact, and no public
  cloud evidence before ZDI accepts and coordinates.

Tiers: Bronze, Silver, Gold, Platinum. Each tier carries a one-time bonus, a
bonus on future reports, and a point multiplier. There is no limit on the number
of reports. A declined offer leaves the report with the researcher.

## Pwn2Own

Pwn2Own is a live contest run by ZDI, not a normal submission route. It suits a
complete chain and an in-person demo, not a first solo bug.

- Editions include enterprise and AI, automotive, mobile and IoT.
- Competitors need a ZDI researcher account and must demonstrate the exploit on
  site.
- Vendors get a 90-day disclosure window; exploits and whitepapers become the
  sponsor's property under the contest rules.
- Master of Pwn is worth 65,000 ZDI points, roughly $25,000.
- Watch the ZDI blog for the current schedule. It changes year to year.

For most solo researchers, direct ZDI submission is more realistic than Pwn2Own.

## Alternatives

| Route | Model | Disclosure | Best for |
|---|---|---|---|
| ZDI | Coordinated | Vendor fix, then advisory | High-impact unpatched bugs, safer route |
| SSD Secure Disclosure | Coordinated acquisition | Publishes with full credit | A valid bug with a fast payout |
| Crowdfense | Private acquisition | No public disclosure | Full exploit chains |
| Zerodium | Private acquisition | No disclosure | High-end exploits |
| Operation Zero | Russian acquisition | No disclosure | Avoid: sanctions and legal risk |

SSD pays after verification, often within a week, and gives the researcher full
credit. Crowdfense publishes a range of $10,000 to $7,000,000 for full chains and
runs an invite-only research hub. Zerodium's public page is minimal; use email
and PGP and confirm terms before submitting. Operation Zero serves Russian
government clients and carries sanctions risk; do not use it.

## Robot and hardware venues

Paid, meaningful cash:

- Unitree Security Response Center: robot dogs and humanoids, self-hosted.
  Pay bands: critical web/app $500 to $1,000, terminal $1,000 to $5,000; high
  web $100 to $500, app $150 to $600, terminal $200 to $1,000; medium web/app
  $50 to $80, terminal $100 to $200; low web/app $10 to $50, terminal $20 to
  $100. First reporter only. A simultaneous submission to
  another platform, an already-public bug, or a scanner-only report is
  rejected. Disclosure needs written permission. AI-assisted discovery is
  allowed, but the report must include manual verification, impact, full
  reproduction steps, a verified PoC, request/response or execution evidence,
  and screenshots or video; unverified AI output is rejected and repeated
  abuse risks account action. Payout runs quarterly after the fix is verified
  for one month. Scope is *.unitree.com, *.unifolm.com, official apps, and
  products in the maintenance cycle; discontinued and third-party components
  are out. Classification follows the attack vector, so a web endpoint that
  controls the robot is a WEB finding, not a terminal finding.
- iRobot on Bugcrowd: Roomba and cloud-connected robots, up to about $4,500.
  Automated scanners and public disclosure are prohibited.
- Yarbo: robotic yard machines, self-hosted, up to $15,000. KYC and wire/PayPal
  payout; hardware testing needs written authorization.
- DJI: drones and device firmware, self-hosted, up to about ¥220,000.

VDP or no clear cash:

- AgiBot: broad humanoid, quadruped, industrial, cleaning, dexterous-hand, AI
  model, and cloud scope. Safe harbor, CVE/EUVD, no bounty.
- Boston Dynamics: Spot, Stretch, Atlas; reporting channel and white papers.
- Universal Robots: cobots and MiR through Teradyne PSIRT; safety functions are
  escalated.
- UBTech: explicit no-bounty policy.
- ABB and FANUC: industrial robot and ICS VDPs.
- Roborock: robot vacuum, mower, app, IoT server; no cash.
- Ecovacs and Dreame: robot vacuum VDPs with unclear reward.

Directories:

- `hack-hardware.com/programs` indexes public hardware and IoT programs.
- `humanoidthreats.com/directory` profiles robot PSIRTs and robot-security
  companies.
- `bugbounty.fyi` tracks paying programs and reward changes across platforms.
- `disclose.io/platforms` is the canonical platform list.

ROS 2 common packages, PX4, and ArduPilot are VDPs, not cash programs. If the bug
is high-impact and unpatched, ZDI is the paid route. Do not file a public issue
or a vendor report first if you want to keep the ZDI option.

## Decision table

| Situation | Route |
|---|---|
| ROS 2 or RViz memory corruption, unpatched | ZDI first |
| ROS 2 robustness only, no cash needed | Open Robotics VDP |
| Fast DDS remote memory corruption | eProsima GitHub Security Advisories, then ZDI if high impact |
| Fast DDS ASan-only OOB read, no release crash | eProsima memory-safety note only; do not pitch ZDI as DoS |
| Fast DDS DoS or OOM | Robustness note, not ZDI |
| Unitree, iRobot, Yarbo, DJI firmware | Vendor bounty |
| Most other robot vendors | VDP, recognition only |
| Full exploit chain with a team | Pwn2Own or Crowdfense |
| A valid bug, fast payout preferred | SSD Secure Disclosure |
| Russian market | Avoid Operation Zero |

Always re-check the live program page before starting. Scope, rewards, and gates
change.
