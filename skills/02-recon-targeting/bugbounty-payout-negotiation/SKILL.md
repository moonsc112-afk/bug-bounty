---
name: bugbounty-payout-negotiation
description: "Use when negotiating a bounty payout or dispute."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [BugBounty, Payout, Negotiation, Severity, Dispute]
---

# Bug Bounty Payout & Negotiation

Use when a report's severity/award is being decided, when a program lowballs, or when a
report is disputed. The goal is to argue the number with evidence, not feeling.

## When to Use

Load this when a report's severity or award is being decided, when a program offers less
than the published band/midpoint, when a report is disputed or rejected, or when you are
deciding whether to accept an out-of-table deal (bonus, NDA, exclusivity, IP terms).

## Core principle

Lead with **impact**, not CVSS. The program is buying the option to skip an incident:
quantify the damage, cite the program's own terms and precedents, then ask for a specific
number (top of the band), not "more".

## Numbers that anchor a negotiation (2026)

- Immunefi: median critical **$20,000**; mean **$114,355**; critical = ~92.7% of payout value.
- Scan the Chain (225 active programs, 190 critical rows): median **$100,000**, p25 $50k,
  p75 $500k, p90 $1M; largest ceiling $15M (LayerZero).
- Median onchain hack 2024-2025: **$2.2M** (avg $24.5M). Bounty is the cheap path.
- Web tables: GitHub public Low $250 / Med $2k / High $5k / Crit $10k; HackerOne
  Crit $6k-15k; Shopify Crit $90k-200k (CVSS-mapped).
- Web3 SC: 0x crit $100k-1M (10% of funds affected), Sky crit $150k-10M, Beanstalk $100k-1.1M.

## Rules that bind the outcome

- **Program is law** (Immunefi): the program page fixes severity + award; projects cannot
  retroactively underpay; researchers are bound too. Use "Request Help" for mediation.
- **Primacy of Rules vs Primacy of Impact** decides whether out-of-scope assets still pay.
- **Downgrade conditions** (race, permissioned set, governance action, collusion, easy recovery)
  are how programs lower severity - check the list and pre-empt it.
- **PoC is the gate** for Critical/High SC: no reproducible PoC = no reward.
- **Range vs static**: a range is room to negotiate; static means only discretionary bonus moves it.

## Matrix programs (severity x likelihood plus modifiers)

Some programs publish a severity x likelihood table and a fixed modifier list instead of one band. Read the ordering sentence before multiplying.

- Apply modifiers multiplicatively when the page says so, and claim every one the evidence supports. They are not alternatives. Round only at the end, to the program's step, with ties up.
- A consumed third-party fee (sequencer, relayer, gas) is a candidate for "permanently unrecoverable" even without laundering: the value cannot be restored. Argue the trigger text, not the label.
- A chain the program can pause, with monitoring, can attract the defensive x0.75. A damage cap confined to one pool or fee buffer attracts x0.5. Do not claim a sub-pool cap and full-TVL damage on the same finding.
- When the stack is arguable, lead with the conservative number and present the higher stack as an explicit alternative with its modifier citations. One overclaimed modifier is a negotiation point; an unsupported severity is a credibility loss.
- If the program caps privileged-role findings at a low tier, compute the matrix on the unprivileged path only. An admin-triggered variant does not raise the ceiling.
- Quote the floor and cap back to the program. A report that demonstrates an external exploit path is eligible for the floor even when the impact is small, and the cap applies after all modifiers.

## Negotiation moves

1. Quantify impact ($ at risk, users, conditions) before mentioning severity.
2. Cite the program's published band + precedent for the same bug class/asset.
3. Ask for top of the band specifically; offer remediation/validation as added value.
4. Appeal a low first award by quoting the program's own published table line by line, not by
   restating impact. Meta BountyCon 2024: Messenger for Windows path traversal paid **$34,500**
   first; the researcher replied that the figure did not match Meta's own mobile-RCE payout
   guidelines, and Meta re-rated to **$75,000 plus bonuses, $111,750 total** (3.2x). Meta's
   opening reply had already said a code-execution demo "may significantly increase reward", so
   ship the chain rather than the primitive and paste the table URL into the report.
5. Escalate through official channels: report thread -> program manager -> platform mediation
   (HackerOne, Immunefi, Cantina).
6. Walk away on: below-minimum offer, full IP assignment without pay, no safe harbor,
   premature-disclosure demands.
7. Never threaten public disclosure or sale - it burns reputation and can create legal exposure.

## Re-rate: when to ask, and what to send

The first award is not the final number. Ask for a re-rate only when you can point at written
program text, never because the figure feels low.

| Situation | Ask? | Why |
|---|---|---|
| Award sits below the program's band for the same class and asset | Yes | the table is program text, not opinion |
| The program asked for a deeper impact demo and you delivered it | Yes | Meta 2024: $34,500 became $111,750 |
| A multiplier (click count, asset tier, defensive modifier) was not applied | Yes, name each one | every modifier has its own sentence on the page |
| Only the impact label changes, the evidence does not | No | that is re-arguing, not a re-rate |
| Duplicate, or severity is contested | No | different path, use platform mediation |
| That program already paid the same finding | No | program history governs |

Send one message in the same thread, claim no new vulnerability, threaten nothing:

```
Subject: Re: <report id>, payout question on <class>

Thanks for the award of $X for <finding>. Two points on the amount, both from the program's
own payout page:

1. <class> on <surface> sits in the <band> row at <payout page URL>, and the report shows
   <condition that row pays for>. The multiplier here should be <0-click 1x / 1-click 0.75x>,
   not <value applied>.
2. <modifier> was not applied: "<quote the modifier text>".

Requested: $<top of band> after modifiers, i.e. <arithmetic>. PoC, logs and video are in the
report and I can re-run it on request.

If the current figure reflects an internal rule that is not on the public page, tell me which
one, so the next report is priced the same way.
```

The last sentence forces the program to name its rule. It is the one part of the template not to
drop: if they name it, you learn the price for the next report, and if they do not, the public
table stands as the reference.

## Triage follow-up before a decision

Most submissions die in silence, not in triage. Run a clock from the filing date.

1. Pull live status from the platform, never from your own notes: `list_my_submissions` on Mantis, the report page on H1 or Bugcrowd. A stale `new` is often already `duplicate` or `rejected`, and a note may call something a draft that was filed days ago. Read the status note and the message thread before drafting anything; the reviewer's reason decides whether a nudge or a close is correct.
2. First nudge at day 7, second at day 14, escalation at day 21. At day 21 ask for a decision date instead of repeating the status question.
3. A nudge asks three things and claims nothing new: confirm receipt, expected review date, whether more evidence is needed. State that the report stands as sent unless code changed since filing. New claims in a nudge restart the reviewer's reading and read as scope creep.
4. Self-hosted programs have no escrow and no SLA. The email thread is the only record, so reply in it and keep the subject. Do not open a second channel unless the first bounces.
5. Deadline-bound programs: proof of delivery comes before merit. A receipt or an advisory ID is the timeliness evidence. Without one, ask whether the report was received and whether it counts as in-window; never assert on-time submission from your own send time.
6. Contest platforms (Sherlock and similar): confirm the submission window before sending an addendum. A finding proven after the window may not be judged. Ask whether addenda are accepted instead of filing it as a new report.
7. Duplicate or rejected: copy the reviewer's reason into the register, close the entry, and do not re-argue. A duplicate thread that will not die costs credibility on the next report in the same program.

Nudge template, short and claim-free:

```
Subject: Re: <program> report, <date> (<finding IDs>)

Following up on the report sent on <date> covering <n> findings. I have not received an
acknowledgement yet. Could you confirm receipt and share the expected review date? If the
report needs more evidence or a different format, tell me what to send. The report stands as
sent; the only commits since touch non-contract files.
```

## Full reference

The full checklist, tables, per-program benchmarks, the BEMIX/CVSS/Immunefi mapping,
dispute handling, and a ready-to-use message template are in
[references/playbook.md](references/playbook.md).

Web3/smart-contract writeup precedents with disclosed bounty amounts (curated from
bugbountyhunting.com) are in [references/web3-writeups.md](references/web3-writeups.md);
the 27 paid writeups read in depth (bug class, root cause, impact, lesson) are in
[references/web3-writeups-deep.md](references/web3-writeups-deep.md).
