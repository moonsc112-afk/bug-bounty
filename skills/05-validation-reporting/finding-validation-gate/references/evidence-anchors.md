# finding-validation-gate reference

Material moved out of SKILL.md. Load on demand.

### Evidence anchors (calibration, not a second gate)

The 7 questions above decide pass or kill. This section only calibrates the
judgment of Q1 and Q3 against three artifacts already in this operator's archive.
It adds no new gate and no new question, and it never overrides the 7-question
result.

| Anchor | Artifact | Evidence tier | What it demonstrates |
|---|---|---|---|
| A, read-only | `E:/audit/arc-bbp/POC-01-blocklist.md` | 0, killed | Hypothesis disproven by code reading alone, no runnable test. The file says a Foundry test would have been "mock theatre" because the precompile is Rust. Correct outcome: no PoC, no submission |
| B, mock harness | `E:/audit/aero/AERO-FEE-HOOK-POC.md` | 1, code path only | `forge test` passes, production hook bytecode unchanged, but factory, pool and MEV module are mocks and the harness manually clears transient storage to cross a transaction boundary. Reproduces an already risk-accepted ChainSecurity finding. Proves a code path, not realized loss |
| C, quantified | `E:/audit/alchemix/REPORT-RE7-BANKED-MAXRATE-EN.md` | 3, submittable shape | Pinned commit `1fb43df`, scope line quoted, named passing test, balance deltas for both parties (10.698630136 ETH to attacker, 1.026595516 ETH loss on a 30 ETH vault), USD conversion at a stated price, and the deployment caveat stated instead of hidden |

The archive has no clean tier-2 example (live fork, partial impact, valuation
incomplete). Treat tier 2 as the judgment call between B and C: real state, real
delta, but one of the valuation or reachability conditions still missing.

#### Automatic fail short list (pre-flight, contract evidence)

Each line is already a rule elsewhere in this file. This is the order to check
them before answering Q1:

1. Fork or commit not pinned, or the fork block is not the deployed code under test.
2. The component under test is mocked or stubbed.
3. The harness funds the payout (`deal`, mint, transfer in setup) without a live
   balance and claim-capacity check.
4. No before/after balance delta for both the attacker and the victim.
5. Impact stated in USD with no unit price and no timestamp.
6. The attacker needs an admin, keeper or owner key.
7. The assertion is revert vs no-revert rather than value moved.
8. The behaviour is already in an in-repo audit or a public issue.
9. The action is permissionless over abandoned state that carries no value.
10. The delta is gross and ignores value the attacker forfeits on exit.

One hit is not automatically fatal on its own for items 9 and 10, because a
working chain can still hold; items 1 to 4 kill the impact claim until fixed.
