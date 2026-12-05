---
name: hyperbridge-bounty-audit
description: "Use when auditing Hyperbridge/ISMP cross-chain code."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [BugBounty, Hyperbridge, ISMP, CrossChain, Solidity, Rust]
    related_skills: [evm-bounty-source-audit, finding-validation-gate, docker-agentic-offload]
---

# Hyperbridge bounty audit

## When to use

Use for the HackenProof Hyperbridge program and the `polytope-labs/hyperbridge` repository, including `EvmHost`, `HandlerV2`, `IntentGatewayV2`, `CallDispatcher`, `HostManager`, `BandwidthManager`, `hyper-fungible-token`, the ISMP pallets, and `solidity-merkle-trees`. The program pays for loss of funds, unauthorized transactions, and transaction manipulation. Read the live program JSON before any PoC; Low currently pays zero, so only Medium or higher candidates justify harness time.

## Program gate

- Program API: `https://hackenproof.com/programs-api/programs/hyperbridge-protocol`. Read `scopes`, `focus_area`, `program_rules`, and `rewards` from the JSON, not the page summary.
- Scope is the Hyperbridge repo plus `polytope-labs/solidity-merkle-trees`. Imported-contract bugs, front-run-only bugs, theoretical claims, gas/style issues, and scanner dumps are out of scope.
- Contact and disclosure go only through HackenProof. Do not talk to the team through any other channel.
- Pin the release commit and record it. Match the live `EvmHost` and handler bytecode before treating a local finding as live: fetch `eth_getCode`, check the EIP-1967 implementation slot, strip the trailing CBOR metadata (the last two bytes give its length), then compare the remaining runtime to `forge inspect <Contract> deployedBytecode`. Metadata hashes differ by build path; the runtime must match.

## Submission gate

- Submit at `https://hackenproof.com/programs/hyperbridge-protocol`; every message, attachment, and follow-up stays in the HackenProof ticket. Never contact the team through X, Telegram, email, or Discord.
- Before submitting more than one report, build a duplicate and chain matrix. For every pair, state whether the root cause is the same. An empty search result is not proof of novelty: compare the exact field, handler, and impact. The program pays only the highest severity when findings form a chain, so submit related reports separately, name the distinct root causes, and order by payout strength. A same-root GET or output-call variant is supporting evidence, not a second report.
- Re-read the live program rules from the API before submitting. Confirm the 24-hour-from-discovery limit, first-reporter requirement, runnable-PoC requirement, and platform-only disclosure. The 24-hour clock cannot be proven from the report; submit as soon as the finding is verified.
- After editing a PoC, rerun it and replace the quoted PASS lines and gas. Stale test output is an evidence defect.

## Deliverable style

- Chat and working notes in casual Indonesian. The HackenProof report itself in English.
- No em dash. Scan the deliverable for `—` and for CJK `[\u4e00-\u9fff]` before finishing; both must be empty.
- Separate verified facts from unverified claims. End with an explicit verdict and a short numbered list of next actions. The user often replies with option numbers, so each option must be independently actionable.
- When two reports share a deployment prerequisite but have different root causes, cross-reference both directions and never merge them. Order the package by payout strength: executed loss-of-funds first, latent fund-moving second, governance-only last.
- In the PoC block, paste the executed PASS lines and the test count. Do not leave a comment-only stub or an unexecuted sketch. If the block is an excerpt, label it and attach the full runnable test.
- A final submit text should not carry an internal status label such as "candidate". Mark it submit-ready or drop it from the package.

## Procedure

1. Read both SRL reports in `audits/` before writing a PoC: the Solidity report and the ISMP baseline. Extract with `pdftotext -layout` and grep the exact function, root cause, and scenario. A public audit with status Fixed, Mitigated, or Risk accepted is prior art even when it rates the impact differently.
2. Map one money path at a time. For the core message path use `EvmHost.dispatch` -> `HandlerV2.handlePostRequests` -> `EvmHost.dispatchIncoming` -> `IApp.onAccept`. For the intents path use `IntentGatewayV2.placeOrder` / `fillOrder` -> modules -> `CallDispatcher.dispatch` -> sweep. For the HFT path use `hyper-fungible-token.send` -> `on_accept` / `on_timeout`; the refund path depends on the mutable `ContractToAsset` mapping, so token config changes are a separate failure mode.
3. For each flow, write down: entry point, commitment or id, relay actor, destination validation, state and receipt, callback, timeout or refund, privileged roles. Then ask what happens when the relay stops, the proof height is stale, the destination has no code, the callback reverts, or the allowlist changes.
4. Check the known-issue register in `references/known-issues-and-leads.md` and search the repository's public issues and pull requests before building anything. A public report with the same root cause is prior art even when it is closed or rated lower. Then read live `hostParams()` on each target host: a candidate that needs an unreachable config, such as removing the only state machine when `stateMachines` cannot be empty, is not live. Read `challengePeriod` on every host: zero removes the challenge window and is the precondition for the April 2026 exploit; record it as a live-config fact, not a bug by itself. Resolve the handler address per chain instead of reusing one address: Ethereum, Arbitrum, Base, BSC, Polygon, and Polkadot Hub run `OwnableHandler`/`OwnableHostManager`, while Optimism, Gnosis, and Soneium still run plain `HandlerV2`/`HostManager`. All reachable mainnet hosts return `stateMachines = [3367]`; all reachable testnet hosts return `[4009]`. Do not assume one host's config or handler applies to another. For any governance-gated config, decode the proposal preimage before claiming reachability: a handler or consensus-client rotation does not prove `stateMachines` can change, so inspect the exact calls. A live-fork test that simulates that change proves code reachability, not live reachability. The shared `CallDispatcher` residual-balance harvest is known and risk accepted; do not re-report it. The output-call variant has the same root cause and is duplicate risk.
5. Build a local Foundry PoC with the repo's pinned `foundry.toml`. Hyperbridge uses `via-ir`, solc 0.8.30, and a large test tree, so a cold compile can exceed five minutes. Launch it detached with a log and done marker; do not run it in a 300-second tool cell. For Substrate pallet claims, do not default to the full `modules/pallets/testsuite`; a standalone mock runtime is the cheaper route. Follow `rust-wsl-build-verification`. If the report must claim an official testsuite PASS, follow `references/official-testsuite.md`; a minimal harness is not a substitute.
6. Gate the candidate through `finding-validation-gate`. If the only loss is a user overpaying native and the host's own comments call the excess protocol revenue, treat it as low-confidence intended behaviour, not a finding.

## Known issue bar

- Predispatch residual harvest: the shared dispatcher keeps orphan balances and the sweep takes the whole input-token balance. This is documented as Medium and Risk accepted. A PoC that reproduces it is evidence for the negative ledger, not a submission.
- Gateway native overpayment: documented as Medium, Mitigated. Do not re-report overpayment in `placeOrder` or `fillOrder`.
- `order.output.call` can run arbitrary calls after a full fill and can also touch orphan balances. Same root cause as the predispatch finding. Do not submit without a triage confirmation that a different entry point is accepted.
- `EvmHost.dispatch` router refunds excess native to the host, not the caller. The host `receive()` comment says it collects dust, so this is weak as a finding. Measure it, record it, but do not lead with it.
- Governance-only findings: a missing allowlist revocation, a consensus-client rotation that bricks the host, or a token-config change that blocks refunds is real logic debt, but it is not attacker-triggered. Verify whether the program pays for privileged-action logic before writing a report, and label it Low or Medium, never High.
- `OwnableHandler.setConsensusState` is owner-only and installs a consensus state without proof; it can enable forged POSTs only after the owner acts. Treat it as a trusted-role finding, not an unprivileged forgery, and confirm the grading clause before building a PoC.
- Source binding: a proof from one state machine can carry a request whose `source` names another. The Rust ISMP handler rejects this; EVM `HandlerV2.handlePostRequests` does not. `BandwidthManager.onAccept` trusts the spoofed source and its `Withdraw` action drains the contract balance. The local suite passes both the direct spoof and the stale-removal variant; the live fork suite passes both the add and remove paths against the deployed host. The governance change is simulated, so it stays Medium latent, not High. `BandwidthManager` is the only live app found with an unguarded source; `HostManager`, `ExtrinsicIntents`, `BridgeToken` and `SimplexPaymaster` gate the relayer. The GET-response variant only reaches a mock app. Do not merge this with the timeout-binding issue or with Report 1, which is the separate revocation failure.

## Pitfalls

- Search public issues with `gh api "repos/<owner>/<repo>/issues?state=all&since=<date>&per_page=100" --jq '.[] | "#\(.number) [\(.state)] \(.title)"'` and filter titles. `gh search issues` with a quoted repo qualifier can fail and return no results; do not conclude there is no prior art from that failure. Read closed security reports too.
- A minimal mock-runtime PASS is valid evidence for the pallet path, but it is not an official-testsuite PASS. State which harness ran in the report; do not let a green minimal test imply the full testsuite was executed.
- `CallDispatcher.dispatch` is permissionless. Any token or native balance left on it is claimable by anyone; that is a property of the design, not automatically a bug. The finding needs a protocol path that leaves the balance.
- `IntentGatewayV2.placeOrder` with a predispatch call requires exactly one input leg. The sweep reads `balanceOf(dispatcher)` and sends the whole balance to the gateway, then credits only the declared input amount. Compare against the audit before calling this new.
- `IntentGateway*` Foundry suites call `vm.envString("MAINNET_FORK_URL")`; without it every test fails in `setUp`. Set a public Ethereum RPC and expect the full `IntentGateway` filter to run 311 tests. For the current-code S2-13 reproduction and the stateful invariant campaign, use `references/intentgateway-invariant-harness.md`.
- `fillOrder` calls `_execute(order)` only after a full fill. `_payLeg` pays the solver's output directly to the beneficiary, so the dispatcher often holds nothing unless the output call itself moves funds.
- `HandlerV2.batchCall` is a permissionless self-delegatecall batcher. It does not add a privileged capability by itself because every handler entry point still verifies its own proof.
- When an EVM handler check is missing, compare it with the Rust ISMP handler before dismissing it. `handlePostRequests` never binds `request.source` to `proof.height.stateMachineId`; Rust does. Build the proof as a single-leaf MMR: set `overlayRoot = request.hash()`, `multiproof = []`, `leafCount = 1`, and store the commitment as the handler. Then pick an app without a relayer gate to prove impact. `BandwidthManager.onAccept` has only a source check; `HostManager`, `ExtrinsicIntents`, and `BridgeToken` also gate the relayer. For a config-dependent finding, fork the live chain and prove the deployed contracts execute the path; resolve handler and hostManager from `hostParams()`, not from config. A simulated governance update proves code reachability, not live reachability. Recipe: `references/live-fork-reachability.md`.
- A destination with `extcodesize == 0` returns silently and leaves no receipt. This permits later delivery after deployment. Check whether any app treats that silence as final before calling it a replay bug.
- A large via-ir compile can be killed by the cell timeout. Use a detached script with `echo RC=$? > done`, then poll the log and marker. A timed-out cell does not kill the child `forge`: repeated retries stack `forge.exe` and `solc-*.exe` processes and every one recompiles. Kill stale `forge.exe` and `solc` by PID, then run exactly one detached build.
- A done marker is not proof of a passing build. Read the last log lines for `could not compile` or a failure, and confirm the test binary or `[PASS]` line before reporting success.
- Do not treat another bridge's proof-based handler as the same bug class without reading the signed or proven payload. Snowbridge explicitly excludes missing `message.origin` reports, Taiko's source-signal bug is public and patched, OmniBridge binds `originChain` inside the signature, and Whitechain is ECDSA. Verify the source field is actually unbound before building a second target.

## References

- `references/known-issues-and-leads.md`: program facts, audit findings by root cause and status, PoC paths, and the remaining lead list.
- `references/official-testsuite.md`: full `pallet-ismp-testsuite` build, test authoring, and the exact commands and pitfalls for an official PASS.
- `references/live-fork-reachability.md`: fork a live Hyperbridge host, simulate a governance update, and prove a deployed contract path without claiming live reachability.
- `references/intentgateway-invariant-harness.md`: IntentGatewayV2 settlement map, S2-13 reproduction, and the constructor-configured stateful invariant harness with the exact Forge 1.9 campaign flags.
- `references/hackenproof-submission.md`: form target, category, severity, fee, titles, PoC files, and submission flow for the current Reports 3 and 4 package.
