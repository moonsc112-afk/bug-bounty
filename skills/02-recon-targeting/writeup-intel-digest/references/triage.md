# writeup-intel-digest reference

Material moved out of SKILL.md. Load on demand.

### 3. Triage each writeup before using it

Classify every article into one of FIVE buckets:

| Bucket | Signal | Use |
|--------|--------|-----|
| Real finding | request/response pairs, two-account repro, marker in response, timeline, payout | Feeds the checklist as a proven pattern |
| Method guide / essay | types, checklist, tools, labs, career advice, no original bug | Label generic; usually skip the Web/API checklist; a smart-contract workflow interview can still yield a stack-adapted workflow file |
| Analytical case study | "AI-assisted ... analytical case study ... not my own discovery", public disclosure of an OLD bug, reproduction details "intentionally omitted" | Usable as a PATTERN, but label it historical and never present it as the author's find |
| Illustrative template | "Status: Illustrative - Requires Validation", polished vulnerability-template structure, no real host/response | Do not treat as a confirmed finding; extract the test idea only |
| Promo / teaser | `Member-only story`, under ~2 KB, "30-second version", press-release tone, no technical body | Report the headline with a caveat; never build a checklist on it |

A listicle's "N days to learn X" is the poster's claim, not a schedule. Estimate
the real time from item types (a five-minute vendor post, a one-to-two-day lab,
a one-to-two-hour paper) and state the total; a five-link list is rarely a
five-day curriculum.

A small body is a SIGNAL TO INSPECT, not a verdict: a short Jina render can still
hold a real claim with an external source. Read it, then decide. Conversely, a
long polished article can be an illustrative template with zero evidence.

A roundup can contain items that are not writeups at all: a published LLM draft
refusing to generate from a corrupted source, an outage notice, a content-farm
stub. Verify by reading the body, then report it as non-article noise and drop
it from the checklist. WHY: the headline still looks like a writeup title, so
title-based summarising silently promotes meta-content into the digest.

Viral "jailbreak prompt" posts are a payload class, not a security finding.
Classify the mechanism from the payload itself: persona framing plus
behavioural constraints is a soft prompt, while an instruction override or a
message-format exploit is a real bypass attempt. Verify the named model against
the vendor's own release docs before accepting or rejecting the model name.
Do not call the prompt a confirmed bypass unless a live test is in evidence;
when no test was run, label efficacy unverified and say why. WHY: a confident
persona dump reads like a proven exploit, and both a false "fake model" verdict
and a false "works" verdict mislead the operator.

For a single post from an unknown account, Jina-read the bare profile
(`r.jina.ai/https://x.com/<handle>`) before treating the account as a credible
source. A feed of the same one-liner or tip shell with swapped payloads, a
self-promo link to Telegram or someone else's repo, and "educational purposes
only" disclaimers in replies are a content-farm signature. Before applying that
verdict, web-search the exact caption phrase together with the platform name:
when the same one-liner appears across unrelated hunters' feeds, it is the
platform's own pre-filled share caption, and repetition alone proves nothing.
WHY: bounty platforms generate the reward caption for every hunter, so a
templated feed can belong to a real high-volume researcher.
For reward-announcement posts, corroborate on four surfaces before judging the
account: (1) the platform's public hunter page (e.g.
`yeswehack.com/hunters/<id>`), which exposes KYC status, report count, points,
rank and a dated hacktivity table; (2) a LinkedIn or site linked from that page,
for a real name and specific findings; (3) the reward card image, whose printed
award date must be compared with the post date, since an old card captioned
"just got a reward" is recency inflation rather than a fresh find; and (4) the
literal distinctive gadget string in the payload, web-searched to identify the
product and matched to a CVE or vendor advisory with a compatible date.
Report each figure as platform data or poster claim and keep inference separate:
a burst of many reports per day plus public interest in an "AI workflow" is a
prompt for speculation, not proof of automation. Attribute any CVE
verification to the primary advisory, never to the account. This is the
digest-side analogue of opportunity-vetting's author-template check. WHY:
follower count and post count are not evidence of research credibility, while
both a false farm verdict and a false AI-generation verdict misrepresent a
legitimate researcher.

A first-person writeup with a code snippet and a root-cause section is still a
usable Real finding pattern when its HTTP evidence is screenshots rather than
inline request/response pairs. Say plainly that the raw pairs were not readable,
and keep the stated payout and severity as claims instead of verified ratings.

Treat every number in a title ("$1000", "9.8", "127GB") as the author's CLAIM
until the body proves it. Flag contradictions instead of repeating them: e.g. an
article claiming aggregators rated a CVE 9.8 while the vendor rated it Low is a contested claim, not a severity rating to adopt.

**Check the denominator before repeating any rate.** An agent-harness writeup can
quote a false-positive rate over raw agent output and a "confirmed real" share
over submitted reports in the same section; the two bases differ, so the high
share does not retract the FP rate. Read whether the total mixes model findings
with hand-filed reports, and say in the digest which number measures which
population. WHY: a 60% FP rate and an 89% confirmed rate can both be true and
still read as a contradiction to the reader and as a benchmark to a buyer.

For a bounty writeup, cross-check each claimed award against the program's own
published category table rather than accepting the figure: the amount must land
inside a bracket, and the described impact must be the kind that bracket pays
for (a stuck single validator is DoS, not liveness, even when the writeup calls
it liveness). Where awards are denominated in a token, the dollar headline is a
snapshot: divide to get the implied unit price, state that it floats, and name
the lockup, KYC gate and non-refundable submission fee the platform applies.
WHY: a real program with a real table still leaves the specific award
uncorroborated while its advisories are private, and an internally consistent
token figure proves the arithmetic, not the payout.
**A real, high-impact finding can still have no payer, so check the asset class
against the program's paid scope.** Fetch the project's own disclosure page, not
only the platform listing, and quote the exclusion: a wallet-drain XSS on a DeFi
frontend is routinely listed as out of scope while the on-chain programs stay in
scope at a six-figure cap, with the UI path reduced to a security@ email and no
reward. Deliver the pattern as transferable and the payout as absent, without
downgrading the bug's real impact.
For a writeup about a denied or disputed payout, verify the stated reason
against the platform's own public program dataset when one exists; for
Immunefi, fetch `https://immunefi.com/public-api/bounties.json` and select the
program by `project` or `slug`. Read `assets[]` (URL, type, `addedAt`,
`isPrimacyOfImpact`), `customOutOfScopeInformation`, `outOfScopeAndRules`,
`rewards[]` and `rewardsBody`, then quote the exact asset string and carve-out
that decides eligibility. Date the fetch and say it is a current snapshot, not
the policy in force on the report date. WHY: a first-person denial story can be
technically accurate and still lose on an explicitly excluded subdomain or a
reward condition, and a present-day policy read backwards misstates the past.
A member-only teaser's readable intro can contradict its own title on the payout,
and reader comments can contest the stated severity. Collect all three figures
(title, intro, comments), report the disagreement, and adopt none of them as a
verified rating.

For an analytical case study that cites a primary source (vendor retrospective,
journalist report, project advisory), fetch that source before repeating its
numbers and say which figures are verified there. A payout or victim count
confirmed by the vendor is an attributed fact, not the Medium author's claim;
a figure that appears only in the writeup stays a claim.

A Medium "X hours ago" stamp is publication recency, not the date of the
underlying incident. An article posted now can retell a years-old breach; give
the original event date from the primary source instead of implying a fresh
finding. A steady series of articles labelled "AI-assisted ... not my own
discovery", with generated illustrations and a follow CTA, is a case-study
factory rather than a primary research source. Treat the series as pattern
material and attribute the underlying find to the named researcher. WHY:
recency and author branding both imply original discovery that the body
explicitly disclaims.

Read the last lines of the article as well as the headline. A status label such
as "Illustrative - Requires Validation" in the tail overrides a confident
severity in the title; report the contradiction and do not adopt the title's
rating. WHY: template writeups are often generated with a severity header and a
disclaimer footer, so reading only the top produces a false confirmed finding.

Also flag self-undermining evidence. A writeup that demonstrates swapping a
valid `PHPSESSID` proves session substitution, not session fixation; say so
rather than upgrading it to account takeover.

A real CVE ID does not validate the payload shown next to it. Check the CVE
in NVD/GHSA and the mechanics in the vendor advisory before carrying a pattern
forward. A recycled X one-liner that fuzzes `%3B/%23/%3F/%00` with
`.json/.js/.html` suffixes can cite a genuine Quarkus matrix-parameter bug
while its suffixes are not the advisory's vectors, and the advisory can
explicitly rule out `%00`. Merge the advisory pattern, drop the one-liner and
its unbaselined "HIT 200" claim.

Verify a claimed exploit CHAIN link by link, not just its headline primitives.
For each transition (foothold to write access, write access to execution as a
privileged identity), label it verified by a primary source, a plausible
precondition, or unproven. A writable file or a matching UID is not itself
privilege escalation: setuid executes as the file's owner, so a non-root writer
still needs a privileged executor or a pre-existing root-owned vulnerable binary.
Name the missing primitive and call the chain a hypothesis instead of a
technique. WHY: correct preconditions at both ends can hide a broken bridge, and
repeating the author's impact claim validates a step nobody demonstrated.

**When the writeup's evidence is "the payload lives on-chain", read it off the
chain instead of trusting the sentence.** Solana recipe in
`references/onchain-artifact-verification.md`: derive the Metaplex metadata PDA,
read the `uri` at the fixed offset, fetch the JSON, compare the description byte
for byte, and use any date field inside that JSON to date the find. The on-chain
half is provable (existence, bytes, immutability, mint date). The patch half is
not: a 404 on the bundle chunk the article quotes, a new chunk-naming scheme, or
a removed indexer route proves the frontend was redeployed, not that the sink was
fixed, so write "patch unverified" instead of "fixed". Never fire the payload at
the third party's live origin to settle it, since a benign `alert()` is still
script execution against someone else's production site.

When an infographic credits another handle in its footer, trace that handle's
original status before attributing the technique to the posting account.
Compare timestamps and search the credited author's earlier statuses for the
same text: an exact one-liner recurring over weeks is a social teaser, not new
research, and a verified original source does not make the payload technically
correct.
