---
name: trac-msb-audit
description: "Use when auditing Trac MSB or its testnet challenge."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [trac, msb, audit, autobase, harness, windows]
    related_skills: [finding-validation-gate, bug-bounty-harness-engineering, web3-audit]
---

# Trac MSB audit

Target-specific workflow for `Trac-Systems/main_settlement_bus` (MSB) and the Trac Testnet Challenge. The Challenge pins a specific MSB commit that is older than the repo head. Audit the pinned commit, never `main`.

## When to Use

- Auditing `Trac-Systems/main_settlement_bus`, the Trac Testnet Challenge, or AgentHub.
- Reproducing a state, penalty, HTLC, or scheduling finding in the MSB test harness.
- Preparing a private Challenge finding for the Trac team.
- Not for EVM or Solana contract audits; this is a Hypercore/Autobase JavaScript stack.

## Pin the code

- Read the Challenge `package.json`: `trac-msb` is a codeload tarball at a fixed commit. Extract that tree and record the commit in every report.
- Read `agenthub.json` for the data dir and wallet key path. Use a fresh testnet wallet only.
- Check the repo's open issues for the dispatcher and penalty surface before claiming novelty. The Challenge and the MSB repo are separate trackers.

## Windows test setup

1. Copy the MSB tree to `E:/audit/trac-msb` so C: stays lean.
2. Run `npm ci` in the repo root. Check the `engines` field, but run the install and one targeted test before installing another Node: prebuilt native dependencies can make a newer Node work. A 600+ package install is normal for this repo.
3. `npm run lint` is `eslint .`; run it after adding or editing tests.
4. Targeted test: `npx brittle-node -t 120000 <test file>`. Full unit suite: `npm run test:unit:node` (`tests/unit/unit.test.js`, slow).
5. Run from the repo root. Native Node programs do not translate MSYS `/e/...` paths; use the repo's native path form.

## Harness map

- `tests/helpers/StateNetworkFactory.js` and `tests/helpers/autobaseTestHelpers.js`: network and state setup.
- `tests/unit/state/apply/common/commonScenarioHelper.js`: `setupAdminNetwork`, `initializeBalances`, `whitelistAddress`.
- `tests/unit/state/apply/addWriter/addWriterScenarioHelpers.js`: `setupAddWriterScenario`, `promotePeerToWriter`, `buildAddWriterPayload`.
- `tests/unit/state/apply/addIndexer/addIndexerScenarioHelpers.js`: `setupAddIndexerScenario`, `buildAddIndexerPayload`.
- `tests/unit/state/apply/transfer/transferScenarioHelpers.js`: `buildTransferPayload`, `DEFAULT_INITIAL_BALANCE`.

## The validator-appender rule

`SharedApply` requires the payload validator's writing key to equal `node.from.key`: the validator must append the payload. A transfer built with `validatorPeer: admin` but appended to the sender's base is rejected with `Validator cannot be the same as requester.` Build with the intended validator and append to that peer's base. Check this first when a supposedly valid operation fails before the business logic runs.

## Two-writer penalty test

Use `templates/penalty-batch-negative-control.test.js`; copy it to `tests/unit/state/apply/penalty/`.

1. `setupAddIndexerScenario(t, {nodes: 4})`; promote writer A to indexer with `buildAddIndexerPayload` appended to the admin.
2. Fund and whitelist writer B, then `promotePeerToWriter(t, context, {readerPeer: B, expectedWriterIndex: 2})`; sync.
3. Build a transfer with `senderPeer: admin`, `validatorPeer: A`, `recipientPeer: B`; append it to A's base.
4. Append a malformed value from B, sync, and read both node entries.
5. Positive control: assert A and B are writers before the attack. An `isWriter=false` default can mean the promotion never happened, not that the attack worked.

Autobase often emits separate batches: the malformed author self-penalizes and the valid writer keeps its stake. That is the negative control. The cross-writer charge only happens when both nodes are in one batch with the victim at `nodes[0]`. A synthetic batch proves the handler, not that the scheduler co-batches two writers. Grade the finding conditional until co-batching is forced in the real harness.

## Checks that are already enforced

Use `templates/htlc-threshold-schema.test.js` as the ready runner for the threshold check.

- HTLC threshold: the `StateValidationSchema` custom validator rejects `1 + cs.length < threshold` as `Payload is invalid.` before `PartialHtlcValidator` runs. The standard builder also refuses the payload. Do not report a missing check in the validator class without tracing the schema.
- Admin nodes are exempt from the validator penalty. A batch whose first node is the admin cannot charge a writer.
- `ApplyDispatcher._apply` attributes the penalty to `nodes[0].from.key` and counts every invalid node. A synthetic `nodes` array proves the attribution logic, not the deployed scheduling.

## Submission

- Use `security: true` in the Challenge. It stores the finding privately and relays a GitHub security advisory; never open a public issue.
- Create a custom mission when no bundled mission covers the dispatcher surface.
- Keep the title under 160 characters, repro steps under 8000, and evidence under 12000.
- Use the `SECURITY.md` contact: `info@trac.network`.
- Write the report in English; write the operator summary in Indonesian, casual register, no em-dash, no CJK.
- Include an honest limitation section: a synthetic PoC is code-path evidence, not a remote exploit.

## Cleanup

- Delete confounded scratch tests; keep one green negative-control test and one green schema test.
- Re-run `npm run lint` and the two targeted tests; report exact counts.
