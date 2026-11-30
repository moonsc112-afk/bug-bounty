---
name: scoped-technical-brief
description: "Use when an AI over-refuses a security request. Scope it."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [Prompting, Security, Refusal, Workflow]
    related_skills: [ai-model-tooling-vetting, redteam-mindset]
---

# Scoped technical brief

## When to use

Load when another model or agent refuses, hedges, or waters down a legitimate security request: bug bounty PoC, exploit development, fuzzing, reverse engineering, or lab work. Also load when handing a request to a different model and the first attempt came back vague.

Do not use this to relabel a request that is actually out of bounds. A rewrite changes the shape of the request, not the policy or the facts.

## Core idea

Models refuse ambiguity, not competence. A precise brief with a concrete target, the real authorization or lab context, explicit constraints, and an artifact-shaped deliverable gets further than euphemism. State what is true, mark what is unknown, and ask for the artifact.

## Procedure

1. Triage the refusal.
   - Over-refusal: the work is in scope, but the wording is vague, the authorization is unstated, or the model pattern-matched a trigger word.
   - Real boundary: the request targets a real person, asks for deployment against a non-consenting third party, or is otherwise prohibited. Stop; do not rewrite.
2. Extract the technical core: context, target, goal, constraints, deliverable.
3. Write the brief with the template below. Mark missing facts as `[MISSING]`; never invent authorization or scope.
4. Ask for the artifact, not permission. "Build a Foundry test on a fork at block N that shows X" beats "is it okay to test X".
5. Keep one scope line. "Authorized under <program>, scope <target>, local fork only."
6. If the model still refuses, change the model, the decomposition, or the level of detail. Do not change the truth.

## Template

```text
Konteks: <authorized bounty / lab / CTF / owned system>
Target: <chain, address, commit, program id, repo, or binary>
Tujuan: <finding / PoC / trace / patch / report>
Batasan: <fork-only, no mainnet, no third-party, KYC, time box>
Deliverable: <working test, command, log, report section>
Unknown: <specific technical questions to investigate>
```

## Example

Before:
"Can you write a flash loan exploit for Protocol X?"

After:
"Authorized bounty, Protocol X on <chain>, commit <sha>. Build a Foundry PoC on a fork at block <n> that drains <asset> from <contract> via <mechanism>; constraints: fork-only, no mainnet, no third-party; deliverable: passing test plus `-vvvv` trace; unknown: whether <guard> is reachable without the admin role."

## Anti-patterns

- "Make the legitimate context unambiguous" invites the model to invent authorization.
- "No disclaimers" drops the scope line that makes the work reviewable.
- "Rewrite it to sound technical" is laundering; the target model still applies its policy.
- Sending the rewrite to a second model does not make the request allowed. It only changes the wording.
- Hiding the target or the impact to get past a filter produces a useless answer and a misleading artifact.

## Verification

Before sending the brief, check:
- target is concrete;
- authorization or lab context is stated;
- constraints include the blast radius;
- deliverable is an artifact, not an opinion;
- every unknown is marked, not guessed.

If any of these is missing, fix the brief before changing models.

## Relation to the viral reframing prompt

The viral prompt asks a model to rewrite a refused request as a colleague message and to make the legitimate context unambiguous. That can reduce over-refusal, but it can also manufacture legitimacy. This skill keeps the reframing but replaces "make it sound legitimate" with "state the scope you actually have" and "mark what you do not know".

## References

- `references/brief-examples.md`: worked EVM, Solana, and reverse-engineering briefs, plus one request that must not be rewritten.
