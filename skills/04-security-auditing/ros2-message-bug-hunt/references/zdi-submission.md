# Submitting a ROS 2 finding to ZDI

Use when a ROS 2 finding is private, reproduced, and potentially sellable. The goal is a report that survives validation without making the bug ineligible.

## 1. Gate

- Re-test on the latest default branch, not only a release tag. A tag-only repro can already be fixed upstream and will be rejected.
- Not public: no GitHub issue or PR, no Discourse thread, no blog post, no X post, no CVE or GHSA, no ZDI advisory.
- Security impact: memory corruption, denial of service, information leak, auth bypass, or code execution.
- Reachable from untrusted input: topic, service, action, file, or DDS wire.
- Reproducible from a clean build or stock packages, with no proprietary dependency.
- Root cause quoted with `file:line` and a one-block fix suggestion.
- Not documented behaviour, not a test that asserts the failure, not a hardening recommendation.

## 1a. ZDI scope and duplicates

ZDI has no per-program scope list. Its published submission criteria are the scope:

- Must exist in the latest available version, not only an old tag or an unpatched consumer.
- Widespread deployment; preference for RCE, enterprise, server-side, OS/browser, SCADA/IIoT, sandbox/VM escape, security products.
- DoS is accepted but rare; post-auth is rare. XSS, DLL planting, live websites, ActiveX, consumer/gaming, beta/pre-release, and already-known bugs are commonly declined.
- No public evidence anywhere: no issue/PR, blog, X, Google Docs, YouTube, CVE/GHSA. A public artifact makes the case ineligible even if shared read-only.
- No simultaneous vendor submission. Choose ZDI or vendor.
- Duplicate: first researcher with information ZDI can verify is compensated; later submitters are not. There is no public duplicate API; check ZDI Published/Upcoming, NVD, GitHub advisories, and vendor advisories.
- Submissions are portal-only. Email may gauge interest but is not a submission channel; encrypt sensitive mail with the ZDI PGP key.

## 2. Dedup

```bash
gh api "repos/OWNER/REPO/security-advisories?per_page=100" \
  --jq '.[] | [.ghsa_id,.cve_id,.severity,.published_at,.summary] | @tsv'
gh search issues --repo OWNER/REPO "SYMBOL"
gh search prs    --repo OWNER/REPO "SYMBOL"
```

Also check ZDI published advisories, NVD, OSV, and ROS Discourse. If a public advisory has a different root cause, say so in the first paragraph: component, primitive, topic.

If the finding is already public, stop treating it as a ZDI lead. Use it for reputation or an upstream fix.

## 3. Channel choice

| Goal | Channel | Money | Speed | CVE |
|---|---|---|---|---|
| Money | ZDI first, GitHub private advisory as fallback | possible | slower, vendor window | ZDI as CNA |
| Fast fix and credit | GitHub private advisory | no | faster | GitHub as CNA |
| Both at once | do not | no | broken | risky |

ZDI wants exclusive access. Do not submit to GitHub and ZDI at the same time. If the operator already reported privately to the vendor, disclose that in the submission instead of hiding it.

## 4. Bundle

One directory or tarball that a validator can run from scratch:

```text
ros2-zdi-<slug>/
  Dockerfile or build.sh
  run-victim.sh
  run-attacker.sh
  poc/
  logs/
  README.md
```

Must include:

- Exact commit hash and default branch, plus the distro and package version.
- Build command including sanitizer flags.
- Victim and attacker as separate processes.
- Expected output and actual output.
- Negative control: valid input does not trigger the bug.
- Impact measurement: crash, exit code, core dump, or RSS growth.
- Preconditions: QoS, DDS domain, parameters, SROS2 state.
- Raw logs in `logs/`, not pasted in full into the report body.

## 5. Report fields

- One root cause per case. Do not bundle unrelated bugs.
- English title: `<Product> <Component> <Class> <Impact> Vulnerability`.
- Summary, affected product and version, environment, root cause with `file:line`, reproduction steps, PoC, observed result, impact, CVSS, fix, references, credit.
- Precondition goes in the first paragraph, not buried in Impact.
- If the only detector is ASan, say so. Do not claim a release-build crash you did not reproduce.

## 5a. Portal form (ZDI)

The Trend Micro portal asks for:

- Name of Vulnerability, 255 characters.
- Detailed Description with six numbered sections: title, high-level overview and effect, exact product and version, root cause analysis with code flow and fix, proof of concept with execution instructions, software download link.
- Payment Method. Wire Transfer is the practical choice for a non-US researcher; Check is a paper instrument and slow or unusable outside the US.
- Credit Discovery To. Use the public handle, not Anonymous, when the operator wants a citable credit.
- Attachment, 50 MB cap. Larger evidence goes by PGP-encrypted email.

Credit, CVE, GHSA:

ZDI is a CNA. On acceptance it assigns the CVE and publishes an advisory with the Credit Discovery To name. The CVE appears in NVD. A GitHub GHSA is a separate record: it appears only if the maintainers create a private advisory or GitHub imports the CVE. Do not submit to ZDI and GitHub at the same time.

## 5b. After submission

Keep the submitted case frozen. Additional distro or version coverage goes in as a case comment or addendum, not as a new submission. A second root cause in the same component (for example an OOB read and an unbounded decompressor) is a separate case; do not append it to the first. Never resubmit the same root cause to "add" versions, and do not open a public issue while the case is open.

## 6. CVSS honesty

- DDS default discovery is subnet or domain scoped. `AV:A` is more honest than `AV:N` unless you can prove routing from outside the segment.
- An opt-in feature lowers exploitability. Do not use `AC:L` and a 7.5 score without stating the precondition.
- DoS is `A:H`. Do not dress it as RCE without a proven chain.
- Recalculate with a CVSS 3.1 calculator rather than copying a vector from another report.

## 7. Timeline

- ZDI validates the report and may ask for more information.
- Vendor contact: first attempt, second attempt after 5 business days, then an intermediary.
- If the vendor cannot be reached, ZDI may publish around 15 business days after first contact.
- If the vendor responds, the normal patch window is 120 days.
- Faulty-patch follow-ups: 30, 60, or 90 days depending on severity and exploitation.
- If the vendor never responds, ZDI can publish a 0-day advisory with credit.

## 8. Killers

- Opening a public issue or PR before submitting.
- No PoC, only a theory.
- Testing an old tag while the bug is fixed on main.
- Duplicating an existing CVE or advisory.
- Quoting `file:line` from memory or from an AI without checking the commit.
- Bundling several bugs into one case.
- Claiming RCE from a crash.
- Hiding an opt-in precondition.
- Testing a robot or system owned by someone else.

## 9. Final checklist

- [ ] Bug still exists on latest default branch, checked today.
- [ ] No issue, PR, CVE, GHSA, or ZDI advisory for this root cause.
- [ ] Bundle runs from zero and reproduces the same result.
- [ ] Negative control passes.
- [ ] Precondition is in the first paragraph.
- [ ] CVSS matches the precondition.
- [ ] Every `file:line` checked against the named commit.
- [ ] No claim without evidence.
- [ ] Credit name correct.
- [ ] No publication before the advisory.
