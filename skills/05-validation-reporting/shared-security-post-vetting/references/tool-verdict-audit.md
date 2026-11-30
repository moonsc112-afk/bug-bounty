# Auditing a scanner's verdicts

Use when a shared post promotes a scanning or pentest tool and the user asks
whether its findings can be trusted, or before reusing its modules.

## Nine failure patterns

1. **Proxy metric instead of the invariant.** Race detection scores status, length
   and timing variance; a real double-spend where every response is 200 gets
   missed, and a correct lock (1x200, 9x409) is flagged. Test: one endpoint that
   breaks the invariant, one that does not.
2. **Correct rejection read as evidence.** Smuggling module treats `400 Bad
   Request` as proof. Test: hardened edge that rejects CL+TE per RFC 7230.
3. **No baseline.** Absolute thresholds (`elapsed > 4.5s`, body delta > 50 bytes)
   flag slow or dynamic endpoints. Test: slow but safe endpoint.
4. **Two-party bug concluded from one response.** Desync, cache poisoning and
   OAuth need two requests or two sessions. Verify the detector sends both.
5. **Severity inflation.** Any 200 to a mutated id called critical IDOR.
6. **Dedupe that keeps duplicates.** Fingerprint includes the payload, so one
   bug yields N findings. Test: one bug, many payloads.
7. **Silent failure.** Exceptions swallowed at debug, missing module skipped,
   scan exits 0 with "success" and an empty report. Test: dead target, broken ref.
8. **Green suite, missing data.** 293 pass, 10 fail, all in a feature whose data
   files are absent from the repo.
9. **Valid payload, invalid verdict.** Capture probe bytes on your own listener
   and check them by hand; then test the classifier with known-good fixtures.

## Ten questions

1. Which invariant is proven, and where does the output show it?
2. Are there positive and negative controls in the suite?
3. Is there a per-endpoint baseline before any timing claim?
4. Does a finding store the raw request and response?
5. Does the tool separate "possible" from "confirmed"?
6. Is the exit code honest when a phase fails?
7. Is dedupe tested with one bug and many payloads?
8. Do claimed features have data and dependencies present?
9. Is the release tag tested, not only main?
10. Are there paths that swallow exceptions without output?

## Six-step lab procedure

1. Read the decision code, not the README. Collect numeric thresholds and the
   strings treated as evidence.
2. Build a lab with ground truth you wrote, including a correct implementation.
3. Measure true positives with reproducible evidence.
4. Measure false positives on the correct implementation; each one is a defect.
5. Flip one bug on and off to measure false negatives.
6. Check artefacts: request, response, status, exit code. No artefacts means no
   bounty report.

## Known-good pattern

A desync probe sends the ambiguous request, waits, then sends a follow-up on the
same connection. Report CONFIRMED only when a marker from the smuggled request
comes back; REJECTED when the server answers 400. Working implementation:
`E:/audit/deep-eye/harness/smuggle_probe.py`, verified against a pass-through
proxy over a TE back-end (CONFIRMED) and a hardened server (REJECTED).

A race probe fires N pre-connected sockets behind a barrier, then compares a
read-back counter before and after. CONFIRMED only when the delta exceeds the
allowed maximum; a correct lock gives delta 1 and NOT VULNERABLE; no read-back
means LIKELY at most. Working implementation:
`E:/audit/deep-eye/harness/race_probe.py`.
