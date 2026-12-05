# shared-security-post-vetting reference

Material moved out of SKILL.md. Load on demand.

## Bounty program scope post: verify the policy, not the headline

A post that says "project X is in scope of program Y, $A to $B" is a scope claim,
not a tool and not a writeup. Verify it against the program page, then check
whether the listed surface can actually be worked today.

1. Fetch the program page, its terms and the out-of-scope section. Extract the
   scope list, the award matrix and the exclusion list as three separate blocks.
   If the platform publishes a bulk program dataset, use it as a second primary
   surface: `https://immunefi.com/public-api/bounties.json` lists each program
   with `assets[]` (URL, type, `addedAt`, `isPrimacyOfImpact`),
   `customOutOfScopeInformation`, `outOfScopeAndRules`, `rewards[]` and
   `rewardsBody`. Match exact asset strings and subdomain carve-outs, and date
   the snapshot; a current policy is not proof of what was in force on the
   report date. WHY: a writeup can lose on an explicitly excluded subdomain even
   while a broad primacy-of-impact clause appears to cover it.
2. Recover tables from raw HTML. `web_extract` and text readers collapse HTML
   tables and can stop mid-table, so curl the page to a file and strip tags
   around a known anchor: `grep -oiE '.{120}(critical|important).{160}' page.html
   | sed 's/<[^>]*>//g'`, or slice the HTML from the award header and run
   `re.sub(r'<[^>]+>', '|', seg)` in Python.   WHY: the headline range is the part
   that survives extraction; the per-class tiers and the complete/incomplete
   split live only in the table.
   When the policy itself is a PDF, `web_extract` returns a head+tail window and
   the omitted middle is where the named asset addresses, the out-of-scope list
   and the Rules of Engagement live. Download the file and run
   `pdftotext -layout policy.pdf policy.txt`, then read the scope, tier and rules
   sections from that text. A scope that looks "intentionally high-level" is
   usually the truncation talking, and the exact contracts that make the program
   workable sit in the dropped middle. WHY: a summary judged from an abbreviated
   extract reports discretionary scope on a program that names its assets.
3. Read sibling project exclusions inside the same scope bullet. A successor
   project's entry often states its predecessor repos are NOT included, and that
   sentence is what stops a days-long audit of the wrong repo.
4. Read the out-of-scope list for carve-outs that redefine the target: local
   impact excluded everywhere except named exceptions, a deserialization class
   excluded when it needs storage write access, samples, tutorials and debug UIs
   excluded. Those carve-outs decide whether a candidate class is payable at all.
5. Score severity against report completeness. A matrix that pays
   Critical-incomplete less than Important-complete makes a complete PoC worth
   more than a scarier label, so read the whole row before promising a tier.
6. Confirm the scope repo resolves before planning work: `curl -s -o /dev/null
   -w '%{http_code}'` against both the HTML page and
   `api.github.com/repos/<org>/<repo>`, with and without auth. A listed repo can
   be private, renamed or down for incident response, and that status decides the
   "reproducible on the current branch" gate. Do the same for the report channel:
   on a Help-Center-only program, confirm the bounty request type exists by
   grepping the served page payload for its label and dropdown id; an email
   sign-in is an operator gate, while a missing request type is a blocker. WHY:
   a policy that names a channel the form does not offer cannot be submitted to.
   For a GitHub-hosted self-hosted program, verify the channel operationally:
   `GET /repos/<org>/<repo>/private-vulnerability-reporting` must return
   `enabled: true`, and the SECURITY.md "create a draft advisory" link must
   point at `/security/advisories/new`. A link back to SECURITY.md itself is a
   broken instruction even when PVR is on, so name the path that works.
7. When the repo is down, audit the last clean published artifact instead: pull
   the wheel, sdist or NuGet package, pin the exact version, and map its modules
   against what the docs claim. Check OSV and the package advisory feed first for
   a malicious release, and never install it unpinned. WHY: a compromised release
   runs at import or interpreter start, so the substitute source can execute code
   before any audit begins.
8. Deliver the verdict as verified claims plus the blockers: what the post got
   right, what it omitted, and what stops work today. End with numbered options.
9. Check what the platform's own field calls a quoted dollar figure. A
   `maxBounty` beside `poolTotal: null` is a per-report cap, not a shared
   "pool"; write max bounty in the verdict. An unpublished `paidYtd` or all-zero
   `findings12mo` is no payout evidence, so do not imply the pot has paid.
10. On invite-gated platforms, verify the researcher access ladder before
   treating a program list as work. If scope, rules and the reward table are
   locked and the page says the researcher cannot submit yet, the list is a
   watchlist regardless of live status. Name the exact rung required and whether
   an open challenge exists to reach it. WHY: a finding filed below the
   submitting rung cannot be submitted, and most policies require the report
   soon after discovery.
11. Ignore countdowns and CTA buttons on the platform's marketing homepage.
   Confirm open challenges and live programs from the platform API; a hero card
   can be a static mock element rather than engagement data.
12. When the same protocol appears on two platforms, diff tier tables and
   gates, not only the maximum. Route the operator to the open program with the
   payable tiers and keep the gated copy as a note. WHY: the gated duplicate can
   pay fewer severities for the same headline cap.
13. Before naming any posted program as a candidate, load
   `bugbounty-target-selection` and run its workspace-ledger check: grep the
   verdict register, list the target directory under the audit root, and read
   the newest `engagement-status.md`. Program verification here is not target
   selection. WHY: a post-verified program can already be parked from an earlier
   session, and a shortlist built without that check re-proposes dead work and
   burns the operator's trust in the whole scan.
14. Read the program's disclosure table as two lists. Severity rows say what it
   fixed; `Known limit`, `Not a bug` and `Duplicate` rows are its pre-rejection
   list. A same-day batch of known limits on one class means the obvious vector
   is already closed by policy, so quote the exact class it pre-rejects before
   proposing a hypothesis, and do not present a documented limitation as fresh.
   WHY: the table is both the payout record and the do-not-report list, and a
   reading that takes only the severity column re-proposes closed work.
15. For a self-hosted program, price the payout against the project's own
   tokenomics and dedicated bounty wallet before believing the headline. Read
   the token allocation or disclosures PDF for the bounty pool size and any
   first-year distribution cap, then read the bounty wallet's token balance and
   outflow history. A "10% of contract value" critical can exceed the entire
   annual pool on a mid-size contract, and a wallet that has only paid a few
   thousand in micro-transfers has no proven security-payout record. Price the
   payout in the token's live liquidity, not at the sale price: a token down
   sharply from launch and trading in a thin pool pays a nominal number, not a
   real one. WHY: the program page states the formula, while the allocation
   table and wallet history state the budget and the track record.
16. Falsify a "new program / no duplicates" claim from the platform's own list item before reading the policy. On Cantina, one `GET /api/v0/opportunities?status=live&limit=100` returns `createdAt`, `timeframe.start`, `totalFindings`, `submissionFee`, `kycRequired` and `currencyCode` per item; compare the launch date with the post date and read the findings count. `joined: "restricted"` is viewer state present on every item, not an access gate. WHY: a curator post can call an eight-month-old program with 144 findings "fresh with no duplicates", and the list item settles freshness and saturation in one request.
17. Date the policy revision and diff its snapshots before trusting the current terms. GitBook serves the page's revision timestamp in the HTML (`revision\":{\"createdAt\":\"...`); Wayback lists dated captures at `web.archive.org/cdx/search/cdx?url=<policy>&output=json`, and `web.archive.org/web/<ts>id_/<url>` returns the captured HTML. Fetch the earliest and a mid-life capture, strip the main content, and diff KYC, fee, submission-handle and exclusion clauses. A submission fee or a payment-handle change that appears in one revision is a phishing pattern until a second official page confirms it. WHY: a self-hosted program can tighten KYC from "above $10k only" to "all payouts", add a processing fee, and swap the Telegram handle while the reward table stays identical, so the current page alone shows none of that.
18. A payment handle named on the policy page but absent from the security page is unresolved, not a typo. Cross-check it against the repo's commit author, the founder's X bio, and the community Discord. Do not send a submission fee or a vulnerability to the policy handle until a second official surface confirms it. WHY: a fee plus a new handle in the same revision is the shape of a docs takeover, and the report itself is the asset being phished.
19. On a platform-hosted program, read the ceiling, the `Last Updated` field and the per-severity rows from the rendered rewards table, not from the program card or the sponsor's marketing page. The card and the sponsor page can keep an older maximum after the table was revised, so quote the table and name the stale surface. Cross-check the revision against a dated changelog or news item that states the old and new figures. The platform's `Total paid` counts platform-mediated payouts only, while the sponsor's "awarded since launch" figure can include earlier direct payments, so report both scopes instead of one number. The asset list paginates and mixes repo rows with a primacy-of-impact marker, so scrape each page's anchor hrefs and count real repos separately. An out-of-scope points program is recognition only: read its per-severity schedule and say it is not cash. WHY: the disagreement between the card, the table and the sponsor page is the finding, and a verdict built from the card repeats the post's stale claim.
20. Before calling a posted program a hunting candidate, compare the asset languages and the required PoC harness with the operator's toolchain, not only the ceiling. A scope of Go and Rust node or actor code that must be reproduced on a project devnet is a different discipline from a Foundry/Solidity contract audit, so name the ramp (language, devnet build, host RAM) and give a direct fit verdict. WHY: the headline pays for impact in code the operator may not work in, and listing it as a candidate without the lane check spends a session on a target that cannot produce a submission.

## Command-list cheatsheet: verify line by line

Applies when the shared artifact is a list of shell commands ("N combos",
"cheat sheet", "one-liners", Kali slides), especially when the platform marks
the images "Made with AI". The headline is a count; the deliverable is the
count plus a per-line verdict, because a plausible-looking command that does
not exist costs the reader a failed run and trust in the whole sheet.

1. **Count before judging.** Items per slide times slides must equal the
   headline ("88" = 8 x 11). Report the arithmetic, not the claim.
2. **Transcribe per slide with vision, never from one aggregate OCR.** A
   two-column command table returns interleaved: commands and descriptions sit
   on separate lines and per-row pairing is lost, which is exactly the payload.
3. **Re-OCR one band of rows at 2x and compare with the vision transcript.**
   The vision model silently repairs garbled names back to real tools, so a
   clean transcript is not evidence the artwork is clean. Quote the literal
   pixels when they differ (`http-post-fom`, `fuzz` for wfuzz, `htm12md`).
4. **Classify every line:** OK (runs as printed), FIX (needs a mandatory
   argument the slide omits), BROKEN (binary does not exist, module the tool
   does not have, or a flag with a different meaning). State the split as a
   count; a headline number with no split is the failure this section prevents.
5. **Verify against docs, not memory:** `kali.org/tools/<name>/` status code
   plus the tool's own `--help` where it is installed. A 404 is a packaging
   signal, not proof of absence: slugs and package names differ (`httpx` is
   `httpx-toolkit` because of the Python library, `exiftool` is
   `libimage-exiftool-perl`). Script: `scripts/tool_name_check.sh`.
6. **High-yield error classes, check every one:**
   - missing `-w` wordlist (gobuster, ffuf) or a mandatory form spec
     (`hydra ... http-post-form "/login:user=^USER^&pass=^PASS^:F=incorrect"`)
   - file inputs that need an index (`patator ... user=FILE0 0=users.txt`)
   - flag collisions across tools: wfuzz `-s N` is a per-request delay and the
     status filter is `--sc`; ffuf has no `-z` payload flag
   - wrong module or version: crowbar `-b` accepts only
     openvpn/rdp/sshkey/vnckey and never brute-forces SSH passwords; amass v5
     rewrote its CLI, so v4 flags need re-checking
   - wrong argument type: holehe takes an email, not a domain
   - web services sold as binaries: osintframework, hunter.io, ghdb
   - tools absent from the distro build: `html2md`, `openvas-cli`
7. **Cut credential-attack lines out of any bounty workflow.** Brute forcing
   SSH, FTP, RDP or WinRM is out of scope on essentially every program and
   illegal without written authorization. Report those rows as out of scope,
   not as commands to run, and still count them in the total.
8. **Treat the CTA slide as artwork.** A closing slide with a profile card and
   follower counts is a mockup: compare it with the mirror's
   `author.followers`/`following` before repeating the numbers, and name the
   bio funnel (PDF, courses, Telegram) as the post's commercial purpose.
9. **Deliver** the corrected sheet as a durable Markdown file with per-line
   status and a note column, plus one chat table naming only the broken lines.
   End with numbered options.
10. **Payload snippets inside prose get the same line check.** A methodology
   article's inline payloads are only runnable in the environment the author
   used, so check the shell and the tool binary, not just the syntax:
   `{a,b}` brace expansion is bash-only, so
   `attacker+$(whoami|{xxd,-p})@example.com` fails under `sh`/dash; `nc -c cmd
   host port` exists in OpenBSD netcat and ncat while GNU netcat has no `-c`;
   placeholder hosts such as `curl --connect-timeout 10 1:0` or `ping -c 10 0`
   are not payloads. Classify each as OK / needs-context (name the shell or
   tool) / placeholder and put the caveat beside the snippet instead of
   repeating the article as a working sheet. WHY: the reader copies the payload
   verbatim, and a silent shell dependency reads as "the bug is not there".

## Runnable security tool: smoke test before the verdict

Applies when the shared artifact executes (scanner, fuzzer, C2 framework,
exploit kit), not when it is a document. Reading code proves intent only, and
the verdict must name the ref that was actually run.

1. **Probe both published refs.** In one interpreter, import the tool's core
   module from `main` and from the latest tag. Compare file presence with
   `git ls-tree -r --name-only <tag> | grep <module>` against the HEAD tree.
   WHY: main and tag break independently. A module deleted on `main` kills the
   import there while the tag still starts; a method added after the tag makes
   the tag crash at runtime. Report each ref separately.
2. **Install in a Linux venv, not Windows native.** Clone onto the WSL ext4
   filesystem, `python3 -m venv .venv`, `pip install -r requirements.txt`.
   Run long installs as a background script that logs to a file, then poll the
   log. If pip sits in resolution with no package installed after ten minutes on
   a 40+ dependency tree, switch to `uv venv` plus `uv pip install -r`: uv
   resolves the same 136 packages in about a second, turning a resolver stall
   into a plain download-speed problem. Then report the download size and the
   host's measured MB/s instead of writing "installs fine". Windows-native installs of offensive tooling get AV-flagged and the
   maintainer's own answer is often "use linux"; that requirement belongs in
   the verdict.
   Separate the analysis core from the network engine and verify each alone. A
   wrapper around Go recon binaries normally pip-installs with two or three
   pure-Python deps, so ingest, scoring, report and export all run with no
   external binary: `init`, `ingest <committed-sample>.csv`, `findings`,
   `report`, `export-html` over the repo's own demo data proves the core in
   minutes and yields real counts for the verdict. Then probe the engine with
   one live command and quote the missing-binary message: it should be an
   install hint, not a traceback. Read the Dockerfile `ARG`/`COPY` lines for
   the version-pinned binaries that actually ship and diff them against the
   module's own required-tool list. WHY: a capability the code degrades
   gracefully over is still a capability the image may not have.
3. **Stand up a ground-truth target.** Run
   `python scripts/lab_target.py --port 8899 --base <dir>` (stdlib, no install)
   and score the fixture itself with
   `python scripts/lab_verify.py --spawn --port 8899 --base <dir>`. The fixture
   must pass 13/13 before it says anything about the scanner; a failing check is
   a broken lab, not a finding. Prove the harness itself once per session with
   `python scripts/selftest.py` (14/14, about 10 seconds, Windows and Linux):
   it starts a lab, runs the verifier both directly and via `--spawn`, and
   exercises the scorer. Recipe, scoring sheet, and WSL command forms:
   `references/tool-smoke-test-lab.md`.
4. **Read the run log, not the banner.** Grep for `Traceback`,
   `Error scanning`, `AttributeError`. A run that prints `Scan completed
   successfully` with zero findings on a target you know is vulnerable has
   failed; report that with `file:line`, and then report what it does once
   patched.
5. **Count coverage at the target.** Read the target's request log and the
   discovered-URL count. A crawl that returns only the seed URL usually means
   an exception swallowed at debug level, and `quick_scan`/`--fast` modes
   reduce the scan to the seed URL by design. Both look like "clean target".
6. **Run the tool's own tests, lint and self-audit, then read open issues.**
   `pytest -o addopts="" -q --tb=no -p no:cacheprovider > /tmp/pt.log 2>&1`,
   then `grep -E '^(FAILED|ERROR)' /tmp/pt.log; tail -2 /tmp/pt.log`. Clear
   `addopts` so a project-mandated `-ra` cannot flood the skips list and push
   the pass/fail summary out of a `tail`; the summary line is the number that
   goes in the verdict. Note the skips and what caused them (usually missing
   scanners), because a suite that skips its live path has not verified it.
   Run the CI lint command as well: a lint gate red on `main` is a freshness
   signal the README will never mention. Then run the tool's own validators
   (`doctor`, `rules validate`, `rules coverage`) and quote their counts, since
   they separate rules from modifiers and name detectors that are inert for
   want of an input field.
   `gh api 'repos/<org>/<repo>/issues?state=open'` surfaces self-reported RCE
   or XSS reports and antivirus flags that belong in the verdict.
7. **Score detection, not features.** Report TP/FN per planted class, duplicate
   findings, and whether findings carry the raw request and response. Point
   `scripts/score_scan_report.py <report.json>` at the tool's own output: it
   prints the noise ratio for posture classes, the duplicate and same-endpoint
   overlap counts, and how many findings carry a raw request plus response. A finding
   with only an evidence string is a lead, not report evidence. Say which rules
   were inert on the data you ran and the firing rate of each noisy rule: a
   rule that fires on every third host is config noise, not a finding, and the
   verdict should name it so the user can filter it on day one. Also quote the
   paid-impact ratio: group findings by family and state how many survive a
   filter to the payable classes (takeover, management panel, disclosure)
   against the posture bulk. WHY: in an ASM tool the raw total overstates the
   hunt value, and the filtered number is what decides whether to keep it.
8. **Check the host can actually run it before recommending an install.**
   `docker --version` and `go version` in the environment the user will use.
   If either is missing, price the path instead of proposing it blind: a Go
   build compiles every bundled scanner, and a Docker image that builds them
   needs Docker Desktop installed first. Offer the offload already on hand
   (cloud box, sandbox) with its hourly cost, and give the binary-free ingest
   path as the light option. WHY:   the verdict must distinguish "works" from
   "works on your machine today".

## Pitfalls

- Judge an agent-security tool's enforcement in the code, not the demo. A
  hook-side policy client that is inert without an external provider env var, and
  fail-open on every error path, ships detection only: quote the file and its
  comment, then check which harnesses the cloud enforcement layer actually
  supports. WHY: the promotional clip shows the hosted product blocking a call,
  while the MIT repo it links never blocks anything by itself.
- Before calling a posted script buggy, rule out cashtag substitution: X
  autocompletes `$VAR` into a live memecoin ticker and the mint address can
  replace the variable inside the stored text. Compare `raw_text.text` with the
  Jina render, and check that the corruption sits only inside quoted strings
  where `$VAR` was expected. Report it as observed with the likely cause, then
  separate the cosmetic damage (log and error lines) from the working logic
  (`DOMAIN="${1:-}"`, the regex gate, path building), because calling the whole
  script broken is wrong when only three echo lines lost their variable.
- Measure "heating up this week" instead of repeating it: parse the
  star-history SVG (`api.star-history.com/svg?repos=<org>/<repo>&type=Date`)
  into samples and divide the last deltas by the date-label interval. WHY:
  total stars and creation date say nothing about this week, and a
  two-month-old repo with a large total can still have gone flat.
- A URL grep that returns zero lines on a large binary is usually the pattern,
  not the absence of URLs: a character class holding `-` or `[` can break under
  shell quoting. Confirm with `grep -ac http <binary>` before reporting that
  the binary contacts nothing.
- Re-hashing a release proves the download matches the checksum beside it, not
  that the release is safe: an unsigned checksum file hosted with the binary is
  regenerated along with it if the account is taken over. Say which of the two
  you verified.
- A mapper, loader or enum proves the mapping code, not the data. Before
  crediting "PCI-DSS / ISO 27001 / SOC2 ready", open the directory the loader
  names (`utils/compliance/frameworks/<file>.json`) and confirm the corpus is
  in the tree. A loader pointing at files that do not ship is an inert claim,
  and the project's own failing tests usually name the missing files. WHY: the
  code path can look complete while every call returns empty, so a verdict
  written from the module names ships a capability the tool does not have.
- When a scanner reports zero for a class your ground-truth target planted,
  read its signature list before calling it a miss. Quote the exact patterns
  it matches: a SQLi detector whose regex covers MySQL, PostgreSQL and ODBC but
  not a plain `SQLITE_ERROR` will miss a target that returns exactly that, and
  the signature list is the sentence that explains the false negative.
- Never promote a headline count or category as fact. Count the actual
  entries in the fetched file. When a README groups tools and tips under one
  "N tools and resources" heading, report the split (N tools plus M tips),
  because a post that drops "and resources" counts the tips as tools. WHY: the
  two entry kinds have different reuse value, and a merged total overstates the
  tool set.
- Read grepped attack strings in context before calling a skill pack a prompt
  injection. Override phrases and download-and-execute one-liners inside a
  prompt-injection or privesc playbook are example payloads, not instructions to
  the agent. WHY: the attack is the subject of the skill, so a keyword hit alone
  inverts the verdict.
- When a repo ships an encrypted archive with a published password, read the
  build script's stated purpose before judging it. If it says the encryption
  exists to evade endpoint scans, report an AV-evasion artifact and note that
  local AV may flag the download; it is not access control. WHY: the design that
  makes distribution possible also makes endpoint scans fire.
- Open an issue's body, not only its title, before repeating a malware or XSS
  claim in the verdict. A titled "contains malware" issue can be an empty
  template with no evidence. WHY: the title is a searchable label, the body is
  the claim.
- A cloned security repo can look broken because Windows Defender deleted a file
  after checkout (`git status` shows `D`, import raises ModuleNotFoundError).
  Verify with `git cat-file -e HEAD:<path>` and `Get-MpThreat`, then confirm on a
  Linux or WSL clone, before reporting a repo bug. WHY: quarantined payload
  files make a healthy repo look fatally broken and the wrong verdict ships.
  - The same quarantine hits files you write: a copied payload file in a Windows
    skills tree can disappear within seconds, leaving a pointer to nothing, so
    re-check existence after every copy and keep that content on the WSL
    filesystem. A deliverable markdown file that quotes a literal webshell
    payload gets the same treatment: Defender quarantines the temp file mid-write
    and the write fails with `Permission denied`. Describe the payload in prose
    instead of pasting it, or write the note on the WSL filesystem.
- Check a release tag separately from main: `git show <tag>:<file> | grep -c
  '<symbol>'`. A repo can be healthy on main and broken in the published tag,
  and the sandbox clone may sit on either ref.
- Decode link-card image snowflake ids with `(id >> 22) + 1288834974657` ms when
  judging freshness. WHY: a card generated days before the post means the same
  links were posted earlier, so a list presented as new is recycled curation
  rather than a fresh find.
- Recompute aggregate claims from primary data, not from the post's own
  figures. For "N repos, X stars combined", sum stars from `gh api` and also
  sum the per-item numbers printed in the post. WHY: the headline total can
  match one list while the visible media shows another, and agreement with
  the post's own arithmetic proves only internal consistency.
- A stale repo is not automatically wrong, but flag the last commit age beside
  each obsolete payload ("%00", overlong UTF-8, TRACE).
- `vision_analyze` can hit a fair-share 429; do not conclude the image is empty.
- A post whose only link is "Comment KEYWORD for the repo/guide" has no payload
  in `facets` and usually no author self-reply either. The resource is almost
  always public and free elsewhere. Identify the real author from the screenshot
  or README (an app title bar or version string often names him), then state that
  the CTA is engagement bait, not a gate. Do not write the keyword as if it were
  a real access step.
- A "free PDF" / "free book" CTA that resolves through a link shortener to a
  marketplace listing is affiliate monetization, not a free resource. Follow the
  redirect chain to the final URL
  (`curl -sL -o /dev/null -w '%{url_effective}' "<short-url>"`), read the
  referral parameter (`tag=`, `ref=`, `usecode`), and count the pattern in the
  account's recent feed before labelling the item. When the page also admits it
  could not verify the list it advertises, there is no payload at all: report the
  price, the product ID and the affiliate tag instead of the headline. WHY: the
  shortener hides both the marketplace and the price, so the post reads as a
  free download while the reader is routed to a paid listing that pays the
  poster.
- GitHub API via urllib gets 403 rate limit; switch to `gh api` immediately.
- CJK ideographs can slip into Indonesian prose while writing fast. Run
  `re.findall(r'[\u4e00-\u9fff]+', text)` and a dash check before delivering.
- Write casual Indonesian with no em-dash. Replace with comma or colon.
- Account-side work (login, install, submit) stays with the user; give steps. A sandboxed smoke test is not account-side work, but it can still write to live config: override every home-path variable the installer honors, including vendor ones such as `HERMES_HOME`, `CODEX_HOME` and `CLAUDE_CONFIG_DIR`, then check the real target directories and remove the test artifact. WHY: overriding `HOME` alone does not cover a vendor-specific variable, so the test mutates the operator's live profile.
- A fresh blog post or a green app status is not project liveness. Check the
  blog cadence, the org's repo `pushed_at`, Discord member and online counts,
  the token's 24h DEX volume and liquidity, and 7-day log counts for the core
  contracts, then separate "project alive" from "bounty wallet has paid a
  security researcher". WHY: teams can ship content and a token can trade
  while the bounty surface is dormant, and the reverse also happens.
- An official org repo is not a maintained one. Read commit spread
  (`commits?per_page=5`), tags and releases, and the age of open correctness
  issues before calling an artifact current: every commit on launch day, no
  release tag, and an unfixed correctness bug in the shipped guidance describe
  a shipped-once artifact, and that sentence belongs beside the star count.
  WHY: org ownership and stargazers read as authority, while commit spread and
  issue age decide whether the rules you are about to adopt are the corrected
  ones.
- Never promote a secondary writeup's payout figure to data without a primary
  report ID or platform reward table, because aggregator headlines rotate the
  amount while keeping the same headline shell.
- Do not present an analogous audit finding as evidence for the payout story in
  a methodology post. Name the differing trigger in the same sentence. WHY:
  matching mechanism is analogy, and readers promote it into a verified case
  the moment the caveat is omitted.
- Flag placeholder domains, duplicated code blocks, and malformed request
  snippets as unverified template artifacts, because those are generated
  filler, not request evidence.
- Do not merge a ratio from the current release with a bug from an older
  vulnerable release into one sentence. WHY: the numbers come from different
  dataset rows, and the combined claim overstates what either run showed.
- Treat client-rendered KPI tiles on a page labelled live draft as provisional.
  WHY: the tiles are computed at load time from a dataset that may still be
  changing, so the headline can lag the shipped rows.
- Do not accept a declared check count as coverage. Count the registered checks
  in the config and the implemented `def _check_` methods, then verify a sample
  at runtime. WHY: module directories, config entries, and working code drift
  apart, and a name in a list proves nothing about a detector. For the number
  you publish use the tool's own validator output, not a regex over the config:
  modifiers and exclusions sit in the same list and inflate a raw `- id:` count.
- Set the AI switch explicitly (`use_ai: false`) before judging detection. A
  placeholder key in the example config fails closed and hides every payload
  path, which reads like a tool with no detections instead of a misconfigured
  one.
- Name the ref (main or tag) beside every number in a tool verdict, the same
  way a benchmark verdict names the config. WHY: two refs of one repo can fail
  in different places, and a merged number describes neither.
- Read a subcommand's handler before running it. A `verify`, `confirm` or
  `publish` command that calls `input()` hangs forever under a non-TTY shell
  (`wsl ... bash -lc`), which looks like a slow bug rather than a prompt; grep
  for `input(` and pass the tool's `--yes` only when that prompt is the consent
  gate you deliberately want to skip.
- Never read `$?` after a pipe. `cmd | tail` reports `tail`'s status, so a
  failed run records `EXIT=0`; capture the tool's own status with
  `cmd > log 2>&1; echo EXIT=$?` before filtering the log.
- Diff the README's capability claims against the CLI's `--help` subcommand
  list. Drift in that direction usually hides a working path: a documented "no
  manual upload path" on a tool that ships `ingest` and `watch` means the
  intended workflow is the undocumented one, and it is often the best fit for
  the user's own pipeline.
- Grep the README, code and bundled docs for file, skill or module names that
  are absent from the tree. A headline capability that is only referenced (a
  `load_skill("x")` with no `skills/x/SKILL.md`, a diagram label "external") is
  not shipped. Before calling it unpublished, search all refs
  (`git log --all -- '*name*'`), the author's public repos and gists, and
  GitHub code search for the exact filename. Then make the missing artifact the
  adoption task instead of smoke-testing the rest and calling the claim
  verified. WHY: docs are written ahead of code, and the dangling name is the
  exact gap between the claim and the deliverable.
- Verify a post's named engine against the tree before crediting it:
  `symbolic execution`, `syscall tracing`, `memory state machine`, `sandbox`.
  Locate the module that would implement it, then read the keyword hits in
  context: a `pcap` module that parses capture files is not a live sniffer, and
  `symbolic` inside a Java decompiler or a settings file is not a
  symbolic-execution engine. The project's own docs often state that its
  "clean room" is a policy, not an OS sandbox. Give the artifact and the
  mechanism claim separate verdicts. WHY: a real, popular repo lends
  credibility to invented capabilities, and a capability word in prose is not
  a module.
- Test the tool's own metadata or discovery parser against the files it ships,
  not only its unit tests. A minimal `key: value` parser that reads
  `description: >-` as the literal `>-` strips the description from every
  block-scalar skill; run the parser over the bundled files and count sentinel
  values before trusting the index. WHY: the test suite exercises the parser on
  its own fixtures, while the shipped files use the full YAML subset.
