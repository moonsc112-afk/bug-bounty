# Agent-driven PoC loop (inside P2 to P4)

> Canonical copy: `evm-bounty-source-audit/references/agentic-poc-pipeline.md`. Other skills point here; edit this file only.

Adapted from the BinChomp N-day pipeline: deterministic scripts collect and
verify evidence, the model only reasons over that evidence, and every stage has
a clean-room gate. The phase router still owns P0 to P6; this file details the
inner loop for contract work.

## Split of work

| Work | Owner |
|------|-------|
| Scope, clone, build, bytecode match | Script |
| Storage layout, ABI, call graph | Script |
| Fork setup, test run, invariant run, delta check | Script |
| RCA, hypothesis, PoC code, chain, report draft | Model |
| Crash, primitive, chain, validation gates | Script plus operator |
| Reflection after a failed PoC | Model |

## Stages

| Stage | Deterministic input | Model task | Gate |
|-------|---------------------|------------|------|
| 0. Scope | `scope.json` from `chain-scope-guard` | none | `--audit` passes |
| 1. Build | commit, `forge build`, `slither`, storage layout, `cast code` | none | build ok, bytecode matches deployment |
| 2. Surface | call graph, external entries, asset sinks, guards | rank candidates | one row per entry, sink, guard |
| 3. Reachability | call paths and preconditions | explain path | every candidate has a path or a park reason |
| 4. Hypothesis | surface, known bug classes | ranked list with `file:line` and impact | location and impact present |
| 5. PoC | fork at pinned block, canary accounts | write the test | reproduces on deployed state, trace shows the path |
| 6. Primitive | clean fork, before/after balances | define capability | exact delta matches |
| 7. Chain | reusable templates and harnesses | build the full path | protocol loss proven, no admin rights |
| 8. Validate | `finding-validation-gate`, `evidence-hygiene` | draft report | loss of funds, reproducible, in scope |

## Narrow marker

BinChomp compares feature flags instead of binaries. For contracts the narrow
marker is one of:

- git diff between vulnerable and patched commits;
- ABI diff;
- storage layout diff;
- proxy implementation slot change (EIP-1967);
- a new external entry point or asset sink.

Do not hand the whole repo to the model when one of these localizes the change.

## Minimal commands

```bash
forge build
slither . --compile-force-framework foundry
forge inspect <Contract> storageLayout
cast code <address> --rpc-url <rpc> --block <n>
cast storage <proxy> 0x360894a13ba1a3210667c828492db98dca3e2076cc3735a920a3ca505d382bbc \
  --rpc-url <rpc> --block <n>
forge test --match-contract <PoC> --fork-url <rpc> --fork-block-number <n> -vvvv
echidna test/Invariant.sol --contract Invariant --config echidna.yaml
```

Solana: `cargo build-sbf`, `anchor build`, `solana program dump <id>`, then
`anchor test` or `solana-test-validator` on a local validator.

## Clean-room rules

- The verification fork starts at the pinned block from a clean RPC state.
- Use an archive RPC for historical `cast code`, `cast storage`, and fork tests;
  record the fork block in the artifact. A pruning RPC returns empty data.
- The agent does not control the verification account or the fork.
- No `vm.store`, `deal`, or admin cheat unless the test models a state the
  attacker can actually reach. State that in the test comment.
- One canary object per hypothesis; never test destructive paths on mainnet.

## Reflection pattern

After a failed PoC or a failed validation, require this before a retry:

```text
Goal:
Assumption used:
What the trace shows:
Why the hypothesis failed:
One next experiment:
```

This is the contract analogue of the cheerleader consult. It prevents blind
retries and keeps the failure evidence.

## Telemetry

Write under `E:/audit/<target>/pipeline/`: model spend per validated finding
(including failures), retries per stage, dominant failure reason, and stage
time. The BinChomp result is a reminder that structure and feedback moved the
success rate more than raw model capability did.

## Do not transfer

Windows feature flags, PDB, WinDbg, CFG, and the kernel VM. Also do not transfer
the "fully autonomous" claim: BinChomp ran supervised, and a contract pipeline
still needs the operator at validation and report delivery.
