# HackerOne VDP onboarding and Signal

Use when a new HackerOne account shows `Your Signal: Still being determined`, or a program page shows `Signal Required 1.0` and the submit form is locked.

## Read the gate correctly

- The program page's **Program highlights** carries the gate: `Signal Requirement X or higher past-year Signal required, with use of trial reports for hackers below it.`
  - `0.0` means no Signal gate; the account can submit now.
  - No Signal line means no Signal gate is advertised; still confirm on the submission form.
  - `1.0` or higher is a real gate. A below-gate account can submit only if that program enables trial reports.
- The public page does not show whether trial reports are enabled; the report form does. Open the form and look for a trial-report control or remaining count. Never infer the allowance from the policy prose alone.
- ID verification is required for bug bounty submissions; VDPs generally accept a report without it. Confirm the exact requirement on the program page before telling the operator to verify.
- Do not create a second account, fake a report, or manufacture a resolved state to raise Signal. That is platform abuse and puts the account at risk.

## Trial reports

- HackerOne grants three trial reports in total, shared across every program where the account is below the Signal requirement.
- A report closed as Triaged or Resolved returns the trial allowance to the maximum. A VDP report counts.
- A duplicate of an already-triaged report returns one trial report.
- After three trial reports are used without a qualifying resolution, submissions pause for 90 days.
- Signal is activity over a 365-day window. A single low-quality report can lower the average, so do not spend probes or trial reports on speculative findings.

## Build Signal deliberately

1. Read the gate on the target program before choosing the surface.
2. If the form offers a trial report and the finding is ready, use it on the strongest report.
3. If not, pick a VDP whose highlights show `0.0` or no Signal line. A valid VDP resolution both builds Signal and restores the trial allowance.
4. Check `https://hackerone.com/<program>/policy_scopes` before scoping: the table lists asset, type, coverage, max severity, bounty, last update, and resolved reports. `0 (0%)` means no public resolved report, not that the surface is unexplored.
5. A resolved-report count is not a duplicate check. The titles and root causes stay hidden; click the count or filter Hacktivity while logged in before submitting a near-duplicate.
6. Keep account-side steps with the operator: signup, email verification, ID verification, and the public submit. The agent prepares the report, evidence, and the exact gate explanation.
