# Auditing a report tool's severity guidance

Use when a shared template, skill pack or report-writing tool ships its own CVSS
or severity rules, or when checking a draft against one. The host's canonical
CVSS tables live in `triage-validation`; this file covers the audit of someone
else's guidance.

## 1. Recompute every printed vector

Take every base vector the artifact prints and compute the score yourself. A
number in parentheses, or in a table row, is a claim until it reproduces.

```python
import math
def cvss(av, ac, pr, ui, s, c, i, a):
    AV = {'N':0.85,'A':0.62,'L':0.55,'P':0.2}[av]
    AC = {'L':0.77,'H':0.44}[ac]
    UI = {'N':0.85,'R':0.62}[ui]
    PR = {'N':{'U':0.85,'C':0.85},'L':{'U':0.62,'C':0.68},'H':{'U':0.27,'C':0.5}}[pr][s]
    C = {'H':0.56,'L':0.22,'N':0}[c]
    I = {'H':0.56,'L':0.22,'N':0}[i]
    A = {'H':0.56,'L':0.22,'N':0}[a]
    iss = 1 - (1-C)*(1-I)*(1-A)
    imp = 7.52*(iss-0.029) - 3.25*(iss-0.02)**15 if s == 'C' else 6.42*iss
    if imp <= 0:
        return 0.0
    return math.ceil(min((1.08 if s == 'C' else 1.0) * (imp + 8.22*AV*AC*PR*UI), 10) * 10) / 10

cvss('N','L','N','N','C','H','H','H')  # 10.0, the max vector WITH S:C
cvss('N','L','N','N','U','H','H','H')  # 9.8, the same vector with S:U
```

Round up to one decimal. A vector whose printed score does not survive the
function is a defect in the artifact, not in the calculator.

## 2. Two traps that ship wrong in report tooling

- **The max-severity vector.** `AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H` scores
  **10.0**, not 9.8. The 9.8 belongs to the same vector with `S:U`. A checklist
  printing 9.8 beside `S:C` tells the hunter the scope-change penalty does not
  exist.
- **`PR:N` with open self-registration.** FIRST defines `PR:N` as no privileges
  before the attack and `PR:L` as basic user capabilities. Registration open to
  anyone still means the attacker needs an account, so `PR:L` is correct. A
  guide saying "PR:N is correct when self-registration is open" is inverted and
  raises the score of every authenticated bug.

Two more worth checking in any table: a non-guessable identifier (UUIDv4,
HMAC, long opaque token) is `AC:H`, not `AC:L`; and any `Temporal` or
`Environmental` metric set by the hunter inflates the score, because base-only
is the submission convention.

## 3. Check whether the project already knows

```
gh api 'repos/<org>/<repo>/issues?state=all' --jq '.[]|[.number,.state,.title]|@tsv'
gh api repos/<org>/<repo>/issues/<n> --jq '"#"+((.number|tostring))+" "+.title+"\n"+.body'
```

An unfixed issue that documents the wrong score, on a repo with no commit since
launch, is the verdict: the artifact is not maintained, so adopt the structure
and correct the numbers instead of trusting the checklist. Recompute first, so
the finding rests on your arithmetic rather than on a stranger's.

## 4. Seed the checklist and count what fires

A checklist proves nothing until it catches a draft built to fail it. Write one
short draft that plants a single instance of each red flag the artifact claims to
catch (invented CVE, placeholder payload, ellipsis step, theoretical impact,
OWASP intro, generic fix, wrong vector, inverted PR), run the artifact's pass,
and confirm every planted defect maps to a named rule. Report the ratio. A rule
that no planted defect triggers is decoration, and a defect the pass misses is
the gap to fix before adopting the pack.

## 5. Report it

Quote the assertion (vector plus printed score), the recomputed number, and the
issue status. A guide whose selling point is severity discipline, shipping a
wrong maximum and an inverted privilege mapping, is the finding, and it goes
beside the install instructions rather than in a footnote.
