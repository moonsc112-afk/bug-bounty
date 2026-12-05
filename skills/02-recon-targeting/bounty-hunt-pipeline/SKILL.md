---
name: bounty-hunt-pipeline
description: "Use to route a bounty engagement P0-P6 end to end."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [BugBounty, Pipeline, Orchestration, Workflow]
    related_skills: [bugbounty-target-selection, chain-scope-guard, evm-bounty-source-audit, web-api-bounty-hunt, finding-validation-gate, report-writing]
---

# Bounty hunt pipeline (P0 to P6)

One router for a full engagement. It does not duplicate any phase skill: it names the phase, the skill that owns it, the artifact that must exist before the next phase, and the condition that sends you back.

## When to Use

- Starting a new target, or resuming one after a gap, and the next step is unclear.
- Deciding whether a candidate is worth a phase transition.
- Not for a single-finding question (that is `finding-validation-gate`) and not for readiness of the arsenal (`skill-library-audit`).

## Phases

| Phase | Owner skill | Artifact to produce | Gate forward |
|---|---|---|---|
| P0 Target | `bugbounty-target-selection`, `bounty-target-verdicts` | Gate sheet: rep, KYC, PoC rule, payout band and its calculation (cap vs floor, computed funds at risk), every payer program and its root-cause routing, prior verdicts, freshness | All recorded, and not already parked at HEAD |
| P1 Scope | `chain-scope-guard` (contracts) or the live brief transcript (web2) | `scope.json` with every in-scope id and rule | `--audit` passes; a three-line quote of the accepted-impact clause |
| P2 Recon | `new-feature-bug-hunt`, `web-api-bounty-hunt` | Asset and entry-point inventory, code age, deployment map, local-vs-deployed delta when a deployment exists | One inventory row per scope entry; every instruction or route present in only one of repo/deployment recorded |
| P3 Hunt | `evm-bounty-source-audit` or `web-api-bounty-hunt`, spokes only as routed | Test matrix plus coverage ledger (`redteam-mindset`) | All sweep classes recorded |
| P4 Validate | `finding-validation-gate` | Gate sheet per candidate, microscope on the strongest, one duplicate-confidence line per candidate against the program's paid and accepted findings | Every survivor has a PoC or a named park condition, and no candidate above half duplicate confidence is deepened without a verified differentiating fact |
| P5 Evidence | `evidence-hygiene` | Redacted screenshots, sanitized HAR or tx bundle, SHA256 manifest | Manifest verifies, secret scan clean |
| P6 Deliver | `report-writing`, plus `bugcrowd-reporting` on Bugcrowd | Paste-ready draft plus an audited send kit shown to the operator | Every kit item matches current status; operator approves; submission ID recorded |

## Routing fork

- Contracts (static source, fork, fuzz): P3 is `evm-bounty-source-audit`. Add `defi-bounty-predive` for go/no-go and `meme-coin-audit` only on token scopes. Never both checklists at once.
- Web or API (live HTTP): P3 is `web-api-bounty-hunt`, with `web-api-authz-matrix` for object and role boundaries, `race-condition-web-api` for one-use flows, and `cspt-client-side-path-hunt` when a URL value reaches a client-built request path.
- Mobile or binary: `android-app-security-review` or `rea-static-analysis` at P3, with the same P1 and P5 rules.
- Substrate/Rust node source with pallet-based scope (for example a self-hosted node bounty): P3 is read-only static review of the pallet named in the newest release-prep commit, entered through a tag-to-tag diff so only the fresh lines are hunted. P1 is the program's own brief transcript, not a chain-address guard, when the program takes reports by email. Do not install the wasm32/Substrate build stack before an in-scope candidate exists; when the operator authorizes a runtime build, offload it to Colab or Kaggle rather than compiling locally. WHY: the runtime build is the expensive step and the fresh pallet diff is where the least-reviewed code sits.

## Agent-driven PoC loop

When an agent runs P2 to P4 semi-autonomously, use
`evm-bounty-source-audit: references/agentic-poc-pipeline.md`. It maps the BinChomp pattern (deterministic
evidence collection, model reasoning, clean-room verification gates, reflection
after failure) onto the existing phase artifacts. The router still owns the
gates; the reference only details the inner loop.

When that loop spans sessions or lanes, pick the model per role instead of one
model for the whole engagement: the lead keeps scope, hypotheses and severity,
bulk lanes run mechanical work, and the judge runs in a separate process on a
different model. Load the `hermes-agent` skill's "model routing and real token
cost" reference for the role table, per-role pinning commands and the real token
bill. WHY: a
bulk lane that decides severity prices its own work, and a judge sharing the
author's thread repeats the self-grading failure the gates exist to catch.

## Send-backs

- P4 kills the only candidate: return to P3, next sweep class, not to P0.
- P3 yields only role-triggered candidates while the operator accepts only permissionless loss: park each one with its role precondition and return to P0 for a new target. Do not keep polishing a role-gated finding or relabel an impersonated-manager PoC as permissionless.
- P1 loses an asset the finding depends on: the finding becomes a chain at P4, or dies.
- A new commit lands on an in-scope surface after P5: restart P2 for that surface only, then P4.

## Non-negotiables

- Every phase writes a file under `E:/audit/<target>/`. Chat is not storage.
- On a resume where the operator re-sends the same prompt and the same attachment without naming a target, recover the original task from `C:/Users/<user>/AppData/Local/hermes/sessions/request_dump_*.json` before any repo work: load the JSON, read `request.body.messages` (the payload is under `body`, not `json`/`data`), take the last `role: user` entry, and use the file path in its `--- Attached Context ---` block. Then read `E:/audit/<target>/findings/engagement-status.md`. WHY: the fresh conversation has only an attachment and no target name, and guessing from a near-match directory sends the session to the wrong repo.
- On any "how many bugs / what is new / what is left" question, reconcile first:
  search prior sessions for the target, inventory every findings directory
  including any final audit report and coverage ledger, and rank the newest
  verified artifact above older drafts. Report confirmed, retracted and
  submittable counts separately. WHY: a parallel session can retract a finding
  or add one after the current context was written, and an outdated count sends
  the operator to submit a dead finding.
- At P6, audit the send kit itself. Every panduan, paste file, bundle README
  and checksum manifest must agree with current finding status; remove
  retracted and disqualified items and regenerate the manifest. WHY: the
  operator copies the kit, not the chat conclusion, so a stale bundle is an
  active submission hazard.
- When a phase is executed by delegated subagents, the phase artifact is the
  final log or manifest, not the child's summary sentence. Open the run log and
  confirm the last `Suite result: ok` / manifest verification after the child
  finishes; a stale process tail can print a failing run after a corrected one.
  A summary that claims N/N passes without the final log is a draft, not evidence.
  Re-run every subagent CONFIRMED PoC and live precondition yourself before
  pricing it: children misprice bounded per-transaction griefing as High and can
  miss a dated internal record that makes a passing PoC unpayable. Require
  `file:line` plus command output in each child artifact; a prose claim is not evidence.
- When the operator answers a numbered option menu with several numbers, execute
  every selected item to completion in the order given before replying. WHY: this
  operator routinely replies with a bare list of numbers and expects all of it done,
  not the first item or a fresh confirmation question.
- Every new submission ID goes into the status-monitor script's tracked list in
  the same turn the report is filed, then run the script once to write the
  baseline. The monitor reports changes only for IDs it already tracks, so a stale
  list silently misses triage on the newest report. Confirm one line per new ID
  before relying on the cron.
  - A script-only freshness watch for a blocked hypothesis must stay silent while the precondition is absent, append one deterministic JSON line per tick, and print an alert only when the precondition appears. Guard overlapping ticks with a lock file, and detect RPC throttling from stderr only: numeric on-chain fields can contain the digits of a rate-limit code, so a substring search over stdout turns valid data into a false error. Deduplicate candidate addresses from repeated on-chain array slots before applying a multi-party threshold, and when the blocker has a prepared fork PoC, have the same tick run it with the pinned block and candidate id, save its log, and include pass/fail plus the log path in the alert. WHY: noisy watches are ignored, a false error hides the honest absence-of-evidence record, a repeated slot can manufacture a false candidate, and an alert that only says the target is ready leaves the expensive PoC to a later session.
  - When the surviving candidates are all known or non-loss and the operator asks
  whether the target is exhausted or what the work was for, answer with the
  negative map, the realistic payout per open submission, and a stop-or-repivot
  recommendation. Do not launch another exploratory pass to postpone the verdict.
  WHY: the operator pays for findings, not coverage, and a clear closed-door
  ledger is the deliverable at that point.
- No phase starts with its artifact from the previous phase still empty. A skipped artifact is the usual cause of a wrong report.
- When a phase is blocked on an operator-side dependency (account, session, deposit, KYC), still write that phase's artifact with an explicit blocked status and the named unblocking condition, then write each downstream artifact as an empty placeholder with `[TOFILL]` and no invented finding. WHY: a missing artifact invites the next session to jump the gate and manufacture a report to fill the hole.
- Do not append a verdict to `bounty-target-verdicts` for a target that is still active with no finding. Reserve that register for submitted findings and closed negative verdicts with evidence paths. WHY: a parked label on a live target stops a future session from resuming it.
- Account steps (signup, KYC, deposit, public submit) belong to the operator; hand them a numbered list, never a paragraph.
- A program rule requiring the operator to personally validate the finding and run the PoC is a P6 gate, not a P3 blocker: continue the read-only hunt, build PoCs and drafts, and mark P6 blocked with the operator's own validation as the named unblock. Public submission stays with the operator by default; the per-report explicit-submit exception and the read-back verification live in `finding-validation-gate` and the platform skill.
- A parked verdict in `bounty-target-verdicts` reopens only on new code touching the parked surface, checked by commit date.
- A P1 group that verifies negative is not a target-level park while the scope payload lists newer untested deployments. Mark the group closed, keep the target active or partial, and list the untested groups by their asset `addedAt` date. WHY: the rendered scope table hides most assets, so the visible group is rarely the newest, and a PARKED label on a live multi-chain target stops the next session from opening the freshest surface.
- When a register entry is known-wrong but the register's SKILL.md is over the size cap and refuses the patch, write the correction as a topical reference under that skill and name it in the close-out. Do not leave the stale entry as the only record and do not append an UPDATE block to a file that cannot take it.
- At P0, map every program that can pay the root cause when the target is an app wrapper over a base protocol. Read each program's `contactRules`: app-owned bugs go to the app program, base-owned bugs to the base program, and a base bug is not a duplicate of an app bug. Record the routing sentence next to the gate sheet. WHY: a valid finding sent to the wrong payer is a zero, and the app page may explicitly redirect base-layer findings.
- Before starting any operator-selected target or phase, run a prior-work check even when the operator did not ask: search `E:/audit` for the protocol slug and every in-scope address, and `C:/Users/<user>/Documents` for `<protocol>-*audit*.md`, `*-vetting*.md`, `*-verdict*.md`, and `engagement*.md`, plus `bounty-target-verdicts`. A prior full pass (deep audit, legacy audit, verdict) makes the selected option a duplicate: report which session did it and its finding status, then skip it or narrow to the untouched delta instead of re-running the sweep. WHY: this operator's tree holds hundreds of engagements and parallel sessions write deep-audit notes to Documents, so a target that looks fresh can already be closed.
- At P0, read the program's reward calculation, not only the maximum bounty. A table number can be a cap, not a floor: "Critical pays 10% of funds affected, max USD 2M" has no USD 2M minimum TVL. Compute funds at risk from positions or the protocol's own market state, not from one token balance at an assumed address. Park only when the page itself states a minimum funds-at-risk threshold or the impact is unreachable. WHY: a cap read as a floor produces a false park and closes a live Critical-eligible target.
- Do not skip P0 to save time on a listing badge: listing age is not code age.
- Never park an in-scope program as unauditable for lack of source before searching the local audit corpus, the SDK IDL, and public forks whose shipped release artifact hashes to the live code hash. A private repository still leaves public audit PDFs, and those name the functions, file paths, patch identifiers and acknowledged-versus-resolved status; that is enough to rank a live hunt without the source tree. WHY: "no public repo" is a statement about git access, not about the amount of specification or hash-verifiable source available, and a parked lane with an unread audit is a coverage hole that survives into later sessions.
- When the operator asks what else can be dug while one lead is blocked, answer with a ranked shortlist of in-scope surfaces tied to scope groups and expected impact, name the first surface to open, and offer a numbered pick. When they answer with several numbers or an all-of-them instruction, execute every selected branch in order with one repo copy per branch and a shared coverage ledger instead of re-asking. WHY: a broad question without a ranked queue turns into a vague inventory, and this operator answers short number strings and expects all of them done.
- When the operator asks what changed or what was under-dug, run a freshness pass before answering: remote HEADs of every cloned repo, the protocol's own config API listing, the protocol's live on-chain registry or market list with each entry's status, the program page's last-updated field, and the local audit directory. Report the deltas with evidence, then act on the highest-value gap in the same turn rather than delivering an inventory alone. A new endorsed market can appear while every repo HEAD and the program page are unchanged; treat it as a new surface, locate its branch, and diff that branch before declaring no delta.
- When the target is a live deployment with a public repo, diff the deployed instruction/route set against the repo's list before P3. A handler present only in the deployment is unaudited by every published review; a handler present only in the repo does not exist on chain and a PoC built on it reverts. Also re-read offsets out of the deployment (an SDK IDL, the program's own error text), never out of a repo struct — a drifting layout gives reads that look plausible and are wrong. The same check covers an address-book scope: call the deployed contract's own config getters (`factory()`, `ingress()`, `buckets()`, the proxy implementation slot) and confirm every component that actually moves funds is listed in the program's deployment file. A live path built on unlisted addresses cannot pay, even when the listed version is dead.
- A repo with an old last commit is not a dead deployment, and a recent program-page update is not new code. Before parking a system on commit age, read its own event log for the value-moving entrypoint (a Pull/Convert/take topic) and confirm it still moves funds. Park on reachability and payout, never on commit date or the page's last-updated field.
- A prior "verified negative" on a public repo does not transfer to a live deployment until the deployed version and source metadata match the reviewed source. Before reusing one, read the contract's own version getter and on-chain source/build metadata, then match them against candidate branches by their declared package version. WHY: private mirrors, backports and stale default branches mean the audited commit and the running bytecode differ even when the program page is unchanged.
- When delegating branch audits, verify every claimed state-shape or version discriminator against the actual diff before making it a premise in the child's context: read the struct or getter in both branches and cite path:line. If no on-chain getter exposes the difference, label deployment status UNKNOWN. WHY: an invented field or guessed version mapping is repeated as fact by every child and yields confident but wrong deployability claims.
- Before auditing a fresh branch or new module, trace every candidate function to an externally callable entrypoint in the deployed artifact. A function behind a panic stub, a closed-flag guard or a disabled message variant is dead code even when it is present in the source and in the bytecode; label it dead and redirect the sweep to reachable paths. WHY: post-incident builds often keep the old feature code but close its entrypoints, so a confident finding on the new module cannot be reached on chain.

## Close-out

Coverage ledger, verdict per lane, carry-overs, monitor jobs if freshness matters, and the verdict appended to `bounty-target-verdicts`. Then stop; no padding.

If the engagement is blocked before a verdict exists, close with the carry-over list and the named unblocking step instead. A status file that names each phase, its owner skill, its artifact, and its gate is the router's own output; keep it beside the phase artifacts so a resumed session starts from the gate, not from chat history.
