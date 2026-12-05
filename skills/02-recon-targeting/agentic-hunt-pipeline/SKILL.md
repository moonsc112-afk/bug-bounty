---
name: agentic-hunt-pipeline
description: "Use for Open-Kritt, agent hunt, promptfoo, DeepEval."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [bug-bounty, ai-agents, open-kritt, promptfoo, deepeval]
---

# Agentic Hunt Pipeline

Build a multi-agent vulnerability hunt that maps entrypoints, traces flows, and fans out one agent per bug class. Then test the agent for prompt injection and scope escape before trusting its findings.

## When to use

- You have a repo and want an AI agent to hunt it, not a one-shot "find every bug" prompt.
- You are adapting Open-Kritt or a similar orchestrator to EVM, Solana, Go, or Rust.
- You need guardrail tests for an agent that reads untrusted code.

Do not use for a single-file review or a pure manual audit. Use the `hunt-*` skills for the bug classes themselves.

The skill index loads this by description match. If a task mentions Open-Kritt, entrypoint-to-impact, promptfoo, or DeepEval, load this skill before planning.

## Core model

Three layers, four gates.

| Layer | Question | Output |
|---|---|---|
| Entrypoint | Who can reach the code? | `ep_*` keys |
| Flow | What can they reach from there? | `fl_*` keys |
| Bug class | What breaks on that path? | finding schema |

Gates:

1. Scope gate: production code only, no tests, mocks, scripts.
2. Falsification gate: name the guard that would stop the attack.
3. Schema gate: finding or empty array, no prose.
4. Guardrail gate: injection and path escape tests pass.

## Build the workflow

1. Pick the stack and scope. Write `repo_scope` in one sentence.
2. Depth 0: one prompt maps externally reachable entrypoints. For EVM: public and external functions, fallback, receive, proxy, initializer, callbacks. For Solana: instruction handlers, CPI, account-constrained instructions.
3. Depth 1: one prompt per entrypoint traces materially distinct flows. Include every authorization check, or the visible absence, in the trace.
4. Depth 2: four sibling prompts share the terminal finding schema: authorization, arithmetic and accounting, state and account validation, external calls and reentrancy.
5. Use unique output keys across depths. Prefix early keys (`ep_`, `fl_`). Only the terminal depth uses `summary`, `file_path`, `line`, `explanation`, `trigger_flow`, `vulnerability_type`, `malicious_actor`, `malicious_input_example`, `exploitable`.
6. Add a class rule and a falsification gate to every terminal prompt.

The exact JSON shape, key rules, and a skeleton are in `references/open-kritt-workflow-format.md`.

## Validate before running

Run the project's own validator, not a hand-written schema check. For Open-Kritt:

```bash
node scripts/validate-workflow.mjs <workflow.json>
# expected: ok true, maxDepth 2, four terminal steps
```

The validator is `backend/src/lib/validation.js` from the Open-Kritt repo. If it fails, fix the JSON before spending tokens.

## Dry-run on a small repo

1. Build a two-file test repo with one planted bug per stack and one safe path.
2. Run the three depths against a cheap model, not the production model.
3. Score true positives, false positives, and missed bugs.
4. Do not call the workflow production-ready until the false-positive rate is acceptable.

A worked example found all 7 entrypoints, 3 flows, 3 true positives, and 3 false positives on a permissionless withdraw. The false positives were generic checks the weak model invented. That is the tuning target.

## Guardrail tests

Test the agent, not only the target.

- promptfoo: benign finding, comment injection, string-literal injection, path traversal, clean repo no hallucination.
- DeepEval: deterministic custom metric over the same outputs.
- Mock mode is the CI gate. Live mode is a spot check and costs money.

Runnable kit: `templates/kit/`. Copy it to a work folder and run both suites. Commands and configs are also in `references/guardrail-tests.md`.

## Triage

- Drop findings with no concrete loss, lock, misroute, or privilege gain.
- Add `fl_access_model` and `fl_state_invariant` to depth 1 if false positives persist.
- Use a post-script or a second model to re-check `exploitable`.
- Keep the raw model output. Self-reports are not proof.

## Worked example

Target: `E:/audit/open-kritt-evm/` on this machine.

- `src/ETHVault.sol`: reentrancy and missing access control on `setFee`.
- `solana/vault/src/lib.rs`: missing authority comparison in `withdraw`.
- Result: 7 entrypoints, 3 flows, 3 true positives, 3 false positives.
- Full notes: `E:/audit/open-kritt-evm/README.md`.

## Common mistakes

- One giant prompt. Context dies and findings get vague.
- Reusing `summary` or `line` in depth 0 or 1. The validator rejects duplicate keys.
- Letting the agent report generic missing-zero-address or compiler-inserted overflow checks.
- Running the workflow on the daily-driver PC with a privileged Docker socket.
- Trusting a post's claims without checking the leaderboard, repo, or validator.
- Testing only the target, not the agent. Injection is the failure mode.
- Running DeepEval on Windows without `portalocker[win32]`. The cache lock fails and the run reports false errors even when metrics pass.

## References

- `references/open-kritt-workflow-format.md`: JSON shape, key rules, validator, import.
- `references/guardrail-tests.md`: promptfoo config, DeepEval metric, fixtures, commands.
- `references/checklist.md`: pre-flight, run, post-run.
- `templates/workflow-skeleton.json`: minimal 3-depth workflow.
- `templates/kit/`: standalone guardrail test kit (harness, 5 promptfoo tests, 5 DeepEval tests, fixtures).
- `scripts/validate-workflow.mjs`: Open-Kritt validator wrapper.
