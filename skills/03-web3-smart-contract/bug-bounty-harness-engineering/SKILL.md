---
name: bug-bounty-harness-engineering
description: "Use when building a bug bounty harness and ground-truth lab."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [BugBounty, Harness, GroundTruth, Verifier, LLM]
    related_skills: [race-condition-web-api, foundry-audit-harness, llm-fuzz-harness-eval]
---

# Bug bounty harness engineering

## When to use

Building a reusable harness that runs discovery, verification, dedup, scoring and
reporting against a controlled target. Also use when extending one to a new bug
class, or when comparing a rules driver against an LLM driver on the same lab.

For a single manual race reproduction use `race-condition-web-api`; for Foundry
invariant harnesses use `foundry-audit-harness`; for evaluating published LLM
fuzz-harness claims use `llm-fuzz-harness-eval`.

## Procedure, in order

1. **Write the ground-truth manifest first.** Every planted bug gets an id, class,
   endpoint and a string marker that must appear in evidence. Every plausible
   non-bug gets an explicit bait entry with the reason it is safe. No scoring code
   before this file exists.
2. **Define one candidate schema with a verifier `kind`.** Each candidate carries
   class, endpoint, method, body, baseline body, attack and baseline urls, and a
   `kind` that selects the verifier. Adding a bug class must not change the pipeline.
3. **Enforce scope in the tool layer, not in prompts.** The HTTP client checks an
   allowlist on every request. Any raw-socket path must call the same `scope.check`
   before sending bytes, or the harness silently has a path around its own gate.
4. Put the proxy/tool layer behind an injectable transport, not inside each verifier.
   Keep scope, budget and journal in the HTTP client and let the transport replace
   only the network send. Sync the proxy's own scope from the harness scope at
   startup. When no real Burp/Caido instance exists, write a local mock that speaks
   the same REST contract and run the WHOLE lab through it; report the exact split
   between proxied requests and raw-socket requests instead of claiming a real
   integration. Confirm with the proxy's own history endpoint.
5. Implement verifiers by kind. See `references/verifier-modes.md` for the
   decision table and the evidence each mode must produce. At minimum: differential
   replay, burst race, and raw desync. Never make all classes share one solver.
6. **Store artifacts per finding.** Raw attack request, raw baseline request, response,
   repro steps, score and verdict. Regenerate these files AFTER grading so the
   artifact carries the final score, not a zero placeholder.
7. **Score against truth.** TP, FP, FN, precision, recall, collapse count, requests,
   cost. Recompute every derived number in code; never hand-calculate a rate.
8. **Wire the LLM driver last.** Model output must be strict JSON, then validated:
   class known, endpoint present in the surface, urls inside scope. Give race and
   smuggle classes their correct `kind` automatically. Unit-test the parser and
   validator offline before any network call.
9. **Build a driver comparison that refuses to invent results.** If credentials are
   absent, record `skipped` with the reason and report only the driver that ran.
   Credentials and account steps stay with the operator: give numbered shell steps,
   never ask for a key in chat, and never fill a benchmark column with a guess.
10. **Write the report in casual Indonesian, no em-dashes.** Lead with what changed,
   then the measured numbers, then limitations. Deliver with `MEDIA:` links and end
   with a short numbered option list; the operator picks numbers and those are
   finished in the same pass.

11. **Add a real-target mode before pointing the harness at a program.** One folder per engagement holding `scope.json` (hosts, deny_paths) and the program's policy. The scope file is the only allowlist and is merged before recon. Inject auth with a repeated `--header "Authorization: Bearer $BB_AUTH"` and print header NAMES only. Keep the lab ground truth default for loopback targets; a non-loopback target gets no truth and renders precision/recall as `n/a` with a note. Ship a preflight that checks python, files, ports, credential presence and the scope JSON without printing any secret value, and cap the first real run's requests.
12. **Probe five lanes through one wrapper before scaling.** One card per lane, one wrapper that forces model, reasoning effort, `--max-turns` and `--run-budget`, then reads the session cost back. See "Real-engagement lanes" below.

## Pitfalls

- Seed POST endpoints explicitly in recon. An href regex over `/docs` only sees
  anchor tags, so endpoints written as plain text never enter the surface and their
  heuristics never propose candidates. WHY: discovery is surface-driven, so an
  invisible endpoint is an unreported bug class, not a weak verifier.
- Parse query strings with `keep_blank_values=True`. The default drops `?blob=`,
  so an endpoint whose only parameter has an empty value disappears from heuristics.
- Give POST candidates both `body` and `baseline_body`. Reusing an empty baseline
  body sends a request the server rejects, which reads as a refuted finding rather
  than a harness bug.
- Restart the lab server after any server-source edit. A running process keeps
  serving the old behavior, so a green run tests code that no longer exists.
- When changing evidence wording, update grader sensitive markers in the same edit.
  A renamed marker silently drops the score from accepted to rejected with no error.
- Use a fresh state key for every verification attempt. A coupon or one-shot code
  consumed by the first attempt makes the second attempt a false refutation.
- Price tables for model calls are indicative until the operator names the provider
  and model. Label them as such and never present a hypothetical cost as measured.
- Offline parser tests prove adapter wiring, not model quality. Keep benchmark
  numbers empty until a real credentialed run produces them.
- Never score a real target against the lab truth manifest. Guard the default by
  target host: loopback gets the lab file, anything else gets none. WHY: every
  accepted finding becomes a false positive and the report reads as a failing
  harness instead of a missing baseline.
- A run without ground truth must print `n/a` for precision and recall, never
  0.0, with one line saying why. WHY: zero recall reads as "found nothing", which
  is a false claim about a target that simply has no answer key.
- Print header names, never values, when injecting credentials. WHY: run logs and
  reports get copied into chat and durable files, so one printed value leaks.
- Stateful classes break naive differentials. A stored payload stays in the database
  and a privileged field stays set, so the second attempt's baseline already contains
  the attack result. Return only the current write's rendering, or have the baseline
  explicitly reset the field. WHY: without this, attempt two refutes a real finding
  and verified=false looks like a bad payload.
- Open redirect needs `follow=false` in the shared sender, like OAuth. Following the
  Location both hides the header and sends the client to a host outside scope.
- When the target only ships bytecode, the baseline is a control run with the attack
  step removed, not a fixed contract. Attack through an address interface, assert the
  state delta, and say plainly that a mechanism demo is not a finding on that protocol.
- Pin a fork block only when the RPC is archival. Public endpoints answer latest but
  return 403 for historical state, so pinning produces a setup failure that looks like
  a broken harness. Record the actual block when unpinned.
- For Solana, `solana-program-test` with exact pinned versions runs a native program
  and a real runtime without `anchor build` or a validator. Three tests are enough to
  start: vulnerable path succeeds, guarded path refuses, signed control succeeds.
- For on-chain invariants, events first, state second. Scan pool logs for started and
  finished events with a 50k-block cap per query (publicnode allows 50k; 1rpc allows
  50 blocks), match them per account, then read state at `startBlock - 1` with an
  archive `eth_call`. Public RPCs still served state 180 days back when tested.
- If the protocol emits no bid event, the price-curve invariant cannot be verified
  from logs. Say that plainly and use transaction traces instead of claiming the
  curve was checked.
- Debt tokens round up per holder, so `sum maxWithdraw >= totalAssets` with an excess
  bounded by holders minus one. Never assert equality or call the dust a finding.
- WebSocket authz needs a real handshake and frame codec, not a GET probe. Read one
  frame per connection and compare the foreign channel against the caller's own
  channel. A server that refuses by sending `{"error":"forbidden"}` over an open
  socket is still a refutation, so classify on message content, not on status 101.
- Cache poisoning is a two-connection proof: attacker poisons, a fresh client reads.
  Reusing one session or one request cannot show the victim impact. Cache state
  survives attempts, so the bait endpoint must key on the header while the vulnerable
  one does not.
- Never merge track scores into one precision. Web counts candidates against planted
  bugs, EVM counts PoCs against two implementations, Solana counts tests. Report per
  track and keep one combined status flag.
- Upload traversal needs a write AND a read step: post a `../data/x` filename, then
  fetch it through the file endpoint. A control write without traversal proves the
  read is conditional on the escape, not just that uploads work.
- Cache state survives recon. A plain seed GET fills the cache before the verifier
  runs, so the poisoning attempt hits its own clean entry and looks refuted. Give each
  candidate a unique query parameter and include it in the cache key.
- TE.CL needs its own proxy pair, not a header variation on the CL.TE lab. Frontend
  must consume chunked and forward the raw chunk framing; backend must read only
  Content-Length. The chunk-size line length is what sets the short CL (4 for a
  two-hex-digit chunk). Compare against a plain-body pair through the same frontend.
- gRPC method authz can be tested over grpc-web without a grpc stack: POST a framed
  JSON payload, set the role in a header, and check the response frame body. Compare
  role user against role admin on the same method.
- DOM XSS without a browser is a static taint check, not proof of execution. Say so
  in the evidence; only claim execution if a real headless browser ran the sink.
- OTP reuse needs two verifies with the same code, plus a bait whose second verify
  must fail. A single 200 proves the code is valid, not that it is reusable.

- Treat a subagent or delegated audit claim as unverified. Re-run the harness and
  tests yourself, confirm the test count and the exact program error or log line,
  and check that the loaded artifact is the one you think. WHY: a child's summary is
  a self-report; two corrections in one Relay audit came from re-running the claimed
  tests, including a live-fee assumption that invalidated a finding.
- A failed or rate-limited subagent is not a negative result. Check its final status and whether the promised artifact exists; if it never wrote the candidate file, mark the lane incomplete and re-run locally or with another model. WHY: provider 429s and interrupts otherwise turn missing coverage into a false "no finding".
- Split a chain harness into a deterministic unit layer and a fork layer. The unit layer deploys the real module behind a proxy with mock vat/oracle/registry so utilization, rate and caps are inputs; the fork layer runs the real periphery and wraps actions in `try/catch` so a state-dependent refusal does not fail the suite. Live vaults move between blocks, so a suite asserting one live outcome passes once and fails the next run, and the red run reads as a protocol bug. WHY: a full redeem that failed by 2 wei at 100% utilization succeeded in the same harness at zero utilization, so the same test proved opposite conclusions depending on which layer ran it.
- Decode real oracle numbers before trusting any scale. Perp and lending oracles often scale by `1e(30 - tokenDecimals)` rather than 1e18 or 1e30, and an event log is the authoritative source when the on-chain getter refuses outside execution. A wrong scale either panics the protocol math (0x11) or cancels the action for minting zero, and both read as a target defect. WHY: two GMX harness attempts died on assumed scales before the decoded `OraclePriceUpdate` showed the token-decimal rule.
- Record pre-action balances as contract state and compute per-token deltas including every output token. A user already holding the asset makes absolute balances read as profit, and an ignored second output token breaks the valuation in either direction. The same rule applies when the harness itself is the thing being verified.
- Wire every auth edge the fork call actually needs and note it in the recipe: the auction house needs the vat ward for `slip`, the buyer needs `hope` on the auction contract because that contract calls `move`, and a new ilk needs `init` on the rate accumulator rather than a `file` on an uninitialised one. Each missing edge reverts with a generic error that reads like a protocol gate, and each costs a debugging cycle.
- Treat a null harness result as a coverage ledger, not as "the protocol is safe": count verified negatives, closed classes, and the residual surface, then switch hypothesis or target. A harness proves the invariant it was built for; adding more plumbing re-measures the same negative. Example recipes live in the `evm-bounty-source-audit` skill: its maker-sky module audit reference, section 7, and its GMX v2 fork oracle harness reference.

## Real-engagement lanes

A lab harness scores a pipeline; a live engagement runs lanes. Start with five
read-only lanes, not twenty.

- One card per lane with four fields: files it may touch, a done condition a
  script can check, an abort condition, and a budget. Starter file:
  `templates/lane-card.md`.
- One wrapper runs every lane and forces model, reasoning effort, `--max-turns`
  and `--run-budget`, then records the session cost and checks the artifact
  exists. Hand-typing the command per lane is where the effort setting reverts
  to a default that returns empty output, billed in full. Exit status is not a
  result: when the pinned provider dies mid-batch the CLI falls back to the
  session's default model and returns an empty "successful" run, so compare the
  recorded session model against the pinned one before counting the lane.
- Label each lane with the provider and model it actually ran on. A batch that
  starts on a paid provider and finishes on a free tier is still valid routing
  evidence, but mixing them silently makes the cost column meaningless and
  hides which model produced which verdict.
- Output is five fields: KLAIM / BUKTI (file:line) / VERDICT / PERINTAH / BATAS.
  The verdict names the OUTCOME, not the anomaly: `BUG ADA`, `BUG TIDAK ADA`,
  `TIDAK BISA DISIMPULKAN`. An `ADA / TIDAK ADA` enum gets answered literally; a
  card asking "does the code still use the audited value" came back ADA because
  a difference existed, even though the code was safe.
- BATAS is mandatory. A lane that does not state what it skipped cannot stand as
  a negative.
- Probe lanes are read-only: `read_file` and `search_files` only, no terminal, no
  build, no forge. Confirming a negative needs a fork run afterwards, not inside
  the lane.
- Asking the cheap executor "can you start?" per card is a card-quality gate,
  not execution. Label it as a simulation in the report.

A five-lane probe on a remediated target returned five negatives for about six
cents, which is the right outcome for a routing test and says nothing about the
contract's safety. Report it that way.

## Staged recon runner (Windows/MSYS)

A recon runner is a harness: discovery, scope filter, probe, report, one file per
stage. Rules that each cost a debugging cycle when skipped.

- **Hand native binaries a native path.** `subfinder.exe`, `httpx.exe` and
  friends cannot open `/c/Users/...`; the argument reads as a missing file and
  the tool can sit waiting on stdin. Convert before passing a path to `-l`,
  `-o` or `-w`:
  `winpath() { case "$1" in /[a-zA-Z]/*) printf '%s:/%s\n' "$(printf %s "${1:1:1}" | tr a-z A-Z)" "${1:3}" ;; *) printf '%s\n' "$1" ;; esac; }`
- **Feed host lists on stdin rather than `-l`.** A pipe exits cleanly where
  `-l <path>` can block on this build; the same substitution works for
  `nuclei`. Verify with a loopback target, not a third party.
- **Send progress lines to stderr.** A stage that does `run tool >> out.txt`
  also captures anything `run` prints to stdout, so warnings land inside the
  data file. `say()` writes to `>&2` and tees to the log.
- **Guard counts on files a dry run never wrote.** `[ -f "$f" ] && wc -l < "$f"`
  returns empty and breaks the summary; wrap it in a `count()` that echoes 0.
- **Gate active stages behind a scope file and filter before the first
  request.** Passive DNS and HTTP probing still touch third-party hosts;
  content discovery and template scans refuse to run without `-s scope.txt`,
  and `grep -Ei -f scope` runs on the host list before any tool sees it.
- **Cap every tool with `timeout`.** `subfinder -all` can run for minutes; a
  per-tool wall clock (`BB_TIMEOUT`) stops one slow source from stalling the
  run, and the stage reports a skip instead of hanging.
- **Test the pipeline without touching a third party.** Put a stub `subfinder`
  on `PATH` that echoes a loopback URL, run `python -m http.server`, and drive
  the real script end to end: discovery, resolve, probe, report. Keep
  `--dry-run` (print commands) and `--selftest` (dedupe and scope filter on
  synthetic files) green so both paths stay exercisable.
- Stage the output (`01-subdomains`, `02-dns`, `03-http`, `04-content`,
  `05-vuln`, `99-report`) and write one `summary.md`; a run that only prints to
  the terminal leaves no evidence chain.
- Wordlists are a mandatory argument for `gobuster` and `ffuf`, while
  `feroxbuster` carries a default. A command sheet that omits `-w` fails on
  first use.

Working implementation on this machine: `E:/audit/_tools/bb-recon.sh`
(`--dry-run`, `--selftest`, `--active`, `--deep`, `BB_TIMEOUT`).

## Local implementation on this machine

- `E:/bbharness` (WSL path `/e/bbharness`): `run.py` pipeline, package `bbharness/`, lab in `lab/`.
- Lab ports: HTTP target `127.0.0.1:8099` (30 planted bugs, 30 baits), smuggle frontend `8101` to backend `8102`, TE.CL frontend `8103` to backend `8104`, mock Burp REST `1337`.
- `pipeline.py` runs all three tracks and writes one report: web (30 TP), EVM (3 TP, `--evm-mode fork` for the bytecode case), Solana (TP=2 from 6 tests via `solana-lab/truth.json`). Each track keeps its own verifier; only the command, artifacts and report are unified.
- Foundry port in `sc/`: a PoC counts only when it passes on `Vault` and fails on `VaultFixed`; `scorer.py` enforces that. `sc/test/fork/ForkBaseline.t.sol` proves the bytecode case on a mainnet fork with a control baseline (3/3 pass). Echidna via `fuzz.sh`, Medusa via `medusa.sh`.
- `solana-lab/`: native program vault with two signer bugs (withdraw, set fee); `cargo test --offline` runs 6 tests (2 bug, 2 bait, 2 control). `truth.json` maps test names to roles for TP/FP/FN.
- Verified state: rules driver `TP=30 FP=0 FN=0` on `runs/lab-v15`; pipeline `runs/pipeline-03` all tracks ok; the LLM column is intentionally empty; the Burp adapter is verified against the mock only.
- Re-run: start `lab/server.py`, then `python run.py --out runs/<name>`. Adapter tests: `test_burp_adapter.py`, `test_llm_adapter.py`. Driver comparison: `compare_drivers.py`.
- Real-target flags: `--scope-file`, `--header`, `--truth` (loopback default only), `--tool burp`, `--burp-key`. `preflight.py` checks ports and credential presence without printing values; `targets/EXAMPLE/` is the onboarding template.

## Support files

Verifier decision table and required evidence: `references/verifier-modes.md`.
Lane card and executor contract: `templates/lane-card.md`.
