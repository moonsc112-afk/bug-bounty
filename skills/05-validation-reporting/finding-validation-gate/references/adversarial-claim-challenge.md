# Adversarial claim challenge

The gate's 7 questions are asked by the hunter who wants the finding to survive.
This pass inverts the incentive: one process gets the claims and the artifacts,
and its only job is to kill them. A claim that survives has not been confirmed,
it has merely resisted a disproof attempt, which is the most a deterministic
challenger can say.

## Why this exists

rez0 and xssdoctor ran a hacking agent that produced findings at 80 percent
false positive. They added a second agent whose reward was to kill findings, and
the rate fell to 60 percent. The remaining gap came from a human reading the
kills. Two lessons carry over:

1. A finding agent with no adversary will always convince itself. The report
   quality is not evidence of the bug.
2. A kill needs an artifact. "I could not reproduce it" is not a kill; a guard
   line, a request log, or a counter-run is.

Source: "The Bug Bounty Singularity: Our Hackbot", Joseph Thacker, 1 July 2026.

## Verdicts

| Verdict | Meaning | Action |
|---|---|---|
| `killed` | A hard check failed: evidence missing or stale, asset out of scope, no PoC command on a loss claim, or a challenger produced a reasoned kill | Drop the claim or rebuild it with new evidence |
| `needs_evidence` | The claim is not attackable yet: empty evidence list, kill reason without artifact, malformed claim | Send back to the hunter with the exact missing fact |
| `survives` | Every deterministic check passed | Still requires the 7-question gate and human read; scope check is only as good as the scope file supplied |

Exit codes: 0 all survive, 1 any killed, 3 needs_evidence only, 2 input error.
`--strict` turns needs_evidence into failure, which is the right mode for a send
kit gate.

## What it checks

- Duplicate id and duplicate normalised statement inside one claims file, which
  catches the same bug filed twice under different names.
- Evidence integrity: a `file` entry must exist and its sha256 must match, so a
  stale artifact after an edit cannot back a live claim.
- Scope: the asset string must appear in an inclusion line of the scope file. A
  line tagged exclusion, or a heading like "Not in bounty scope", marks
  everything under it as exclusion, so a domain named only in a carve-out counts
  as out of scope. Whole-token matching keeps `docs.raydium.io/...` from
  satisfying `raydium.io`.
- PoC: a `loss_of_funds` or `access_control` claim with no runnable command is
  killed, per gate Q1.
- Quoted evidence must appear in the supplied source text, so a quote cannot be
  paraphrased into existence.
- Optional network, read-only and opt-in: `--check-urls` for URL evidence, and
  `--check-rpc` for everything chain-side: a Solana account (a missing account
  means the cited PDA or mint never existed), an EVM transaction, or an EVM
  contract.
- EVM transaction evidence (`"type": "tx"`): the ref must be a 32-byte hash, the
  transaction must exist on the named chain, its receipt must report success, and
  `expect_from` / `expect_to` are compared when supplied. A reverted or missing
  transaction kills the claim. Chains default to publicnode endpoints for
  `ethereum`, `base`, `arbitrum`, `optimism`, `polygon` and `bsc`; override with
  `"rpc": "https://..."`.
- EVM contract evidence (`"type": "evm_contract"`): the address must carry
  bytecode. An EOA or undeployed address cannot back a claim about a deployed
  contract, so it kills it.
- An RPC that cannot be reached is `needs_evidence`, never a pass and never a
  kill: a claim that could not be looked up is unverified, not disproven.
- Doubts, not kills: severity above the impact class, and a missing PoC on a
  non-loss claim. Read them, do not delete them.

## How to run it

```bash
python scripts/challenge_claims.py claims.json \
  --scope-file scope.txt --check-urls --check-rpc --md --out challenge.json
```

Run it in a separate session or process that receives only the claims file, the
scope file and the artifact paths. Keep the hunter's chat history and summary
out of that context, for the same reason the gate itself runs in its own
process: a session that already decided the answer asks leading questions.

Re-run after every evidence edit, because a hash mismatch is exactly what a
stale artifact looks like. When a claim survives twice with no change, stop
challenging it and move it to the 7-question gate.

## Worked example

`reports/fixtures/raydium-xss-claims.json` plus `reports/fixtures/raydium-scope.txt`
hold a real case: a stored XSS claim on `raydium.io` with live on-chain evidence,
checked against Raydium's published scope.

```
| id    | verdict | impact        | asset              | failed checks |
| RDX-1 | killed  | loss_of_funds | raydium.io         | scope: appears only in exclusion text |
| RDX-2 | killed  | other         | metaqbxxUerd...    | scope: appears only in exclusion text |
| RDX-3 | survives| other         | LanMV9sAd7...      | poc_missing (doubt) |
```

RDX-1 is the interesting one: the on-chain payload was verified live (metadata
PDA exists, its `uri` still serves the payload), yet the claim dies on scope
because Raydium excludes frontend XSS from the bounty. Evidence quality and
eligibility are separate axes, and this pass scores them separately.

## Limits

- It does not judge exploitability, only the claim's own support. A `survives`
  verdict means the evidence is intact and the asset looks in scope.
- A verified transaction is not a verified exploit: `eth_getTransactionReceipt`
  proves the call executed and succeeded, not that it produced the claimed state
  change. Keep the balance-delta or log evidence beside it.
- The scope parser is heuristic. When the program page has a structured scope
  API, prefer exporting the asset list into `scope_entries` in the claims file.
- `--check-rpc` is public-endpoint and rate-limited; batch big runs and pass
  `"rpc"` for a paid endpoint when checking many transactions.
- It never contacts a target's application surface; only public artifacts and
  RPC reads. Keep it that way.
