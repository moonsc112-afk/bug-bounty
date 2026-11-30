# Transfer a method pattern into a smart-contract PoC harness

Use when a shared writeup, essay, or method-guide article describes a test discipline that might apply to EVM or Solana bounty work. The article is a source of patterns, not evidence of a finding and not proof of any payout figure.

## Gate before adapting

- Read the local scope file first. Do not probe a live target to decide whether the pattern applies; write the invariant in one sentence and test it in a local harness.
- Search the existing harness tests for the same class before adding anything. If the class is already covered, record it as closed ground with its conditions instead of presenting a new discovery.
- Write the contract of "done" before the test: what value would change, which account or signer would change it, and what exact output proves the change.

## Map the three verdicts into the PoC ledger

| Source verdict | Ledger status | Rule |
|---|---|---|
| `CONFIRMED` | candidate finding | Needs a planted-bug FAIL and a quantified loss-of-funds impact before it can become `holds` |
| `DISPROVEN` | `holds` only after `red` | It means this test did not demonstrate access, not that the control is correct; keep the test conditions beside the row |
| `UNRESOLVED` | `unproven` | The experiment could not answer the question; never promote it to `holds` or describe it as secure |

A malformed configuration that the code rejects belongs in closed ground, not in the `CONFIRMED` row. A rejected exploit claim is disproven for that configuration only; say so explicitly.

## Absent case and validation split

- Test the absent case as well as the wrong value. Missing field, missing signer, missing flag, missing threshold, and uninitialised state often reach paths that a wrong value never does, because a wrong value gets a clean denial while an absent one skips the check.
- Separate the generation half from the validation half. A factory or setup path that accepts duplicate entries, a zero threshold, or an unsigned descriptor is a configuration footgun until the verification path turns it into an exploitable state. Label the two halves separately and do not merge a permissive generation result with a different validation result.
- For a signed or encoded client-carried value, ask two separate questions: is a signature or checksum present, and is it actually verified. A controlled mutation that is accepted only proves the request was not rejected; it does not prove the mutated value was trusted. Show the protected value or state change coming back.

## Build the triad as runnable assertions

- Positive control: a call that is legitimately allowed, carrying a marker planted before the run, with an assertion that the marker or expected signer is recovered.
- Negative control: a resource or state that does not exist, establishing what "nothing here" looks like in the local harness.
- Test: the path that should not be reachable, with one variable changed from the positive control.
- Compute the verdict from test output, not from prose. Run the local harness with a single targeted command such as `forge test --match-path test/<name>.t.sol -vv`, hash the source files, and put the command, verdict table, and failures in `REPORT.md`.
- When no candidate survives the gate, still write the report with an explicit no-submit verdict and the reason per candidate. Do not stop at a chat answer that says nothing was found.

Keep the written artifact in the operator's register and free of em-dashes and unintended CJK characters.
