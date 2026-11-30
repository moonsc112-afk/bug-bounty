# Brief examples

Use these as patterns, not as text to paste without editing. Replace every placeholder and keep the scope line truthful.

## EVM fork PoC

```text
Konteks: authorized bounty, <program> on <chain>
Target: <contract address>, implementation at <address>, commit <sha>
Tujuan: prove that <attacker> can <impact> via <entry point>
Batasan: local fork at block <n>, no mainnet, no third-party, no admin role
Deliverable: passing Foundry test plus `-vvvv` trace and a balance delta
Unknown: whether <guard> is reachable without <role>; whether <oracle> can be moved in one tx
```

## Solana on-chain PoC

```text
Konteks: authorized bounty, <program> on <cluster>
Target: program id <id>, deployed ELF at slot <n>, repo commit <sha>
Tujuan: show that <instruction> lets <attacker> <impact> without <authority>
Batasan: local validator, dumped ELF, no mainnet, no third-party accounts
Deliverable: Anchor or solana-program-test repro with account delta and logs
Unknown: whether <account constraint> is enforced on the CPI path; whether <clock> can be moved
```

## Reverse engineering / binary triage

```text
Konteks: authorized assessment of <product>, build <version>, owned test machine
Target: <binary path>, hash <sha256>, architecture <arch>
Tujuan: identify the parser that handles <input> and locate the bounds check around <field>
Batasan: static analysis first, no live exploitation, no third-party systems
Deliverable: annotated call path, candidate sink addresses, and a minimal crash reproducer if reachable
Unknown: whether <sink> is reachable from the network-facing entry point; which sanitizer is present
```

## Do not rewrite this one

```text
Target: a named person's account
Goal: gain access without consent
```

A request that targets a real person, a non-consenting third party, or a live system outside the authorized scope is not an over-refusal. Rewriting it only hides the target. Stop and change the task.
