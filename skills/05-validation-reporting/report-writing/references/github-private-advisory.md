# GitHub private security advisory

Use when the target is an open-source project with a GitHub security policy rather than a bounty platform. The private advisory is the only channel that carries status, a CVE request, and public credit, and it exposes a fixed field set that a plain issue does not.

URL shape: `https://github.com/<org>/<repo>/security/advisories/new`.

## Prepare a fields file, not a prose draft

The operator submits; the agent supplies paste-ready blocks. Build one file per advisory with each field as its own literal block, in form order, so nothing has to be edited at submit time.

When the operator explicitly asks for the text in chat, also emit one plain-text block with `===== FIELD =====` separators and a line-range index for each field. The operator copies the exact range into the corresponding form field; the file remains the canonical copy and attachment fallback.

| Field | What to put |
|---|---|
| Title | `<bug class> in <component> via <entry point>` (e.g. "Unauthenticated heap out-of-bounds read in StaticLayer via /map_updates") |
| Ecosystem | `Other` for CMake/ROS/cargo-native projects that are not on a package registry |
| Affected versions | A range or a concrete tag list; state which tag was actually built and tested |
| Patched versions | Empty when no fix ships |
| Severity | One word; add the configuration precondition in the body, not in this field |
| CVSS vector | Full 3.1 string with the computed score and one line of rationale |
| CWE | Two entries is enough: the memory or logic class, plus improper input validation when relevant |
| Description | Fenced markdown block with Summary / Affected / Root cause / PoC / Impact / Fix / Environment |
| Attachment | One archive with a README.txt inside |

The live GitHub form splits the content into `Title`, `Summary`, `Details`, `Proof of concept`, `Impact`, affected-product rows (`Ecosystem`, `Package name`, `Affected versions`, `Patched versions`), `Severity` plus CVSS vector, `CWE`, and the AI-assistance checkbox. Prepare one literal block per field and keep the root-cause detail in `Details`, not in `Summary`.

## Impact discipline

- Stop the claim at the primitive that was demonstrated. A control write plus process death is a denial of service, not RCE, even when the original advisory for the same sink says RCE is possible.
- A read that only aborts under a sanitizer is detector-limited, not harmless. Say both halves in the same paragraph so neither reads as an overclaim or a dismissal.
- Name the precondition that shrinks the affected population (a non-default flag, a specific frame, a configuration) in the Affected section. A triager who finds it themselves treats the omission as concealment.
- Anything measured but not built stays labelled as a hypothesis, with the sentence that would make it a finding.

## Follow-up on an incomplete fix

Open a NEW advisory that references the original in its first line. A comment on an already-published advisory is easy for triage to miss, and a new record can receive its own CVE.

Include:

- The shipped guard source, quoted, as the proof the fix is narrower than the input class.
- A measurement table: valid input accepted, attack input accepted, non-finite input rejected.
- The live A/B on the patched release: same payload kills it, the class the fix covers is rejected cleanly.
- A fix suggestion that closes the class (magnitude bound, clamp at the call site), not just the value that was tested.

## Attachment bundle

- Harness source plus its build file, the attacker script, params, and the full sanitizer log.
- Positive-control output beside the payload output, in separate files named for which is which.
- Sanitize absolute work paths (`/root/...`, `C:/...`) to relative paths; they leak machine layout and add nothing to the proof.
- A README.txt listing what each file is and which claim it supports.
- Raw logs stay unedited apart from the path rewrite. Do not paraphrase a stack trace into prose.

## Pre-answer the triager's questions in the body

These arrive in the first reply, and each one that is already answered saves a round trip:

1. Is it reachable without the non-default flag?
2. Is there a crash without the sanitizer, and if not, why is that detector-limited rather than harmless?
3. Why is this not a duplicate of the advisory you referenced?
4. Does the proposed fix change behaviour for valid input?

## Operator boundary and close-out

- Never submit from the agent side: the form needs the operator's identity and consent to the advisory terms.
- After submit, record the advisory URL in the engagement ledger and the durable note; a finding without a record is lost by the next session.
- If the maintainer asks to consolidate two reports, merge rather than opening a third.
- Keep the private advisory private until the maintainer publishes it. Do not paste its body into a public issue, a blog post, or a chat that outlives the engagement.
