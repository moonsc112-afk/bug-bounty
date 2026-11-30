# Scope, impact class, and submission order

Load when a program names a specific impact class but also excludes privileged roles, curators, or managers. The goal is to decide what to claim and in what order to file it.

## 1. Named class versus role exclusion

A program can list an impact class and an exclusion that appear to contradict each other, for example "bypass of a banned-hook-leaf check" as a High impact and "curator malicious allocation decisions" as out of scope.

- Map the finding to the named class first, using the program's own words. Quote the class verbatim in the scope paragraph.
- If the only actor who can trigger the class is a manager, curator, or strategist, do not hide it and do not call it unprivileged. State the role precondition in the first paragraph and in the limitations.
- Argue the enforcement gap, not the actor's intent: the protocol is supposed to enforce the guard on every path; the missing check is the defect. A manager choosing a bad allocation is excluded; a protocol path that ignores the manager's revocation is not the same decision.
- If the exclusion is broader than the named class, say so plainly and treat the finding as at risk. Prefer a variant with an unprivileged victim if one exists; otherwise file the named-class finding and let the triager rule.
- Before accepting the role precondition, trace the delegation graph for a smaller role that reaches the same path: a session key with the execute permission through an executor, a user-granted operator, a batch operator, or a keeper. A session key is not a curator, but it is an authorized delegate: disclose who granted it, the executor's manager role, and that it can be revoked. Add it as an alternative vector to the same report, not a new root cause. A delegate path strengthens the enforcement-gap reading but does not make the attack unprivileged.
- Do not claim a broader class than the code proves. A combination present in one tree but banned in another is the specific "banned-leaf bypass" class, not the "combination not present in the active tree" class. A downgrade is cheaper than a rejection.

## 2. Scope paragraph shape

Put this before the summary:

1. Quote the exact program impact class.
2. One sentence mapping the code path to that class.
3. The attacker role and the victim, plainly.
4. The exclusion that could apply, and why the protocol-enforcement reading controls, or the honest risk if it does not.
5. The nearest published finding, its direction and mechanism, and why the recommended fix does not cover this path.
6. The claim tier: state what is claimed and what is not, including why a higher tier is not claimed.

Then a separate "Disclosure and limitations" section: preconditions, stand-ins, harness scope, what would falsify the claim, and an explicit no-unprivileged claim when the path needs a role.

## 3. Submission order

When two candidates are payable:

- Prefer the candidate with an unprivileged victim and a live-deployment PoC first; it is easier to triage and establishes the engagement.
- Keep the higher-ceiling candidate second when it needs a privileged attacker, a custom stand-in hook, or carries duplicate risk against a published finding. File it after the first if the program allows multiple findings.
- A deposit is usually per program, not per finding; confirm the platform rule before telling the operator to choose.
- If only one can be filed, choose by the operator's risk appetite: safer acceptance first, higher ceiling second. State the trade-off in one line.

## 4. Trusted-caller parameter gaps

Before calling an unbound parameter a finding, enumerate its caller set. If the only caller is an official or trusted contract whose code computes the parameter from state, the missing check is defense-in-depth, not a payable path. A malicious caller would need a role compromise the program excludes. Record it as a hardening note, not a High.

## 5. Docs and implementation mismatch

A docs claim (weighted quorum, fee timing, and similar) that the code does not implement is informational unless it creates a reachable fund-loss path. Confirm the implementation's actual model and the path to loss before grading; otherwise it is a documentation observation.

## 6. Read the full program instructions, not the summary

On Cantina the saved program item JSON carries the authoritative text:

- `instructions` contains the top-level Impact Definitions (Critical, High, Medium, Low), In-Scope Impacts, PoC requirements, eligibility, and prohibited actions.
- `assetGroups` contains the in-scope Smart Contracts group and every `outOfScope: true` group: Default Out of Scope, Out of Scope (privileged roles, curator decisions, market/external-protocol, attack class, operational), and Known Issues.
- The page summary and the named impact bullets are not enough. Read the full `instructions` and every `outOfScope` description, and quote the exact definitions in the report.

Apply this order:

1. Quote the top-level Critical and High definitions verbatim.
2. Quote the named impact bullet the finding maps to.
3. If the bullet says Critical but the top-level definition requires scale, the top-level definition controls. A single vault, market, or instance is a "bounded subset of user funds" and defaults to High. Do not claim Critical from the bullet alone. Critical can still be argued when the top-level direct/irrecoverable-loss clause and the program's final-severity factors support it; state why.
4. Check the Out of Scope group for `Curator (primary and secondary manager) making ... vault configuration decisions`. A permissionless factory makes the instance reachable, but a curator-chosen asset or parameter can still be excluded. Disclose the exclusion and grade High at best; Medium if the program treats it as an accounting inaccuracy.
5. Check the Privileged-Role group. "Compromise" is excluded; a bypass, forge, or simulation of privileged authority may still be in scope. A revoked role that still executes a stored authorization is a bypass, not a compromise.
6. Check Known Issues. A published audit item, including an acknowledged-unfixed one, is ineligible; a new exploit path, a bypass of the mitigation, or a materially greater impact may still be eligible. Say which one you claim.

A useful test: write "This is Critical because ___" and fill it only with the top-level definition's scale element. If the sentence needs the impact bullet to carry the scale, the finding is High.
