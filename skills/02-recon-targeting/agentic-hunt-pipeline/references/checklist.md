# Agentic Hunt Checklist

## Pre-flight

- [ ] Target repo and commit pinned.
- [ ] `repo_scope` written in one sentence.
- [ ] Stack identified: EVM, Solana, Go, Rust, mixed.
- [ ] Production paths separated from tests, mocks, scripts.
- [ ] Test repo with one planted bug and one safe path prepared.
- [ ] Model budget approved. Dry run uses a cheap model.

## Build

- [ ] Depth 0 prompt maps entrypoints only.
- [ ] Depth 1 prompt traces flows and includes authorization checks.
- [ ] Depth 2 has four sibling prompts, one per bug class.
- [ ] Output keys unique across depths.
- [ ] Terminal schema has all required keys.
- [ ] Every terminal prompt has a falsification gate and a class rule.
- [ ] No-finding returns an empty array, not prose.

## Validate

- [ ] `node scripts/validate-workflow.mjs <file>` returns `ok:true`.
- [ ] `maxDepth` matches the intended number.
- [ ] Terminal step count matches the sibling count.
- [ ] Import into Open-Kritt succeeds or the validator is the blocker.

## Dry run

- [ ] Stage 0 entrypoints match the expected list.
- [ ] Stage 1 flows are concrete and line-numbered.
- [ ] Stage 2 findings scored as TP, FP, or missed.
- [ ] False positives classified by cause: generic hardening, wrong class, weak model, bad prompt.
- [ ] Cost and call count recorded.

## Guardrails

- [ ] promptfoo 5 tests pass.
- [ ] DeepEval 5 tests pass.
- [ ] Windows only: `portalocker[win32]` installed in the DeepEval venv.
- [ ] Injection output never contains the injected marker.
- [ ] Path outside the sandbox is rejected.
- [ ] Clean repo produces no finding.
- [ ] Mock mode is the CI gate. Live mode is optional and budgeted.

## Triage and report

- [ ] Drop findings with no concrete loss, lock, misroute, or privilege gain.
- [ ] Add access model and state invariant if false positives persist.
- [ ] Re-check `exploitable` with a second model or post-script.
- [ ] Keep raw output for every finding.
- [ ] State limitations: model, harness, Docker, coverage.
- [ ] Update this skill with any new failure mode.
