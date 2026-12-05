---
name: hackenproof-scope-watch
description: Use when watching HackenProof program scopes for changes.
version: 0.1.1
author: Hermes Agent
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [BugBounty, Scope, Monitoring, HackenProof]
---

# HackenProof Scope Watch

Snapshot a HackenProof program scope, then diff it on later ticks. Use for target selection and for noticing newly added in-scope assets.

## When to Use

- The operator asks to snapshot or monitor a HackenProof bounty scope.
- A report-driven target shortlist needs a before/after scope diff.
- A recurring watchdog must stay silent until a scope or program gate changes.
- The operator asks to dig into the programs behind a watch, not just watch them.

## Procedure

1. Identify the program slug from the public page, `https://hackenproof.com/programs/<slug>`. The dashboard `?tab=bounties` requires login, but the public page exposes the same program data.
2. Fetch the HTML with a normal browser User-Agent and parse the `id="__NUXT_DATA__"` script as JSON. It is a devalue array, not a plain object. When the plain fetch fails or the payload carries no program scopes (Cloudflare interstitial, JS shell), retry through Scrapling's stealth browser inside WSL2 with `snapshot.py --browser`, which writes the rendered HTML to `/mnt/e/...` and parses the same payload. In testing both transports produced an identical `content_sha256`, so a browser tick is comparable with an HTTP tick and does not fake a change.
3. Resolve devalue references: for an integer node, replace it with `payload[n]` once; strings and booleans are literals. Unwrap two-element arrays whose first item is `ShallowReactive`, `Reactive`, `Ref`, `Computed`, `Set`, or `Map`. Do not recursively resolve the numeric value you just looked up, or a literal report count like `59` will be mistaken for a reference.
4. Find the `programs-<slug>` key inside the `data` map. Its value is an integer index: dereference it once to reach the `['Reactive', n]` wrapper, unwrap that, and read the program dict from there. Do not read fields off the `data` map itself, which only holds key-to-index pointers and produces a false empty program with no `scopes` or gate fields. Each scope has `id`, `title`, `target`, `target_description`, `criticality`, `out_of_scope`, and `position`.
5. Store one immutable snapshot plus a last-good state file per program. Diff scopes by `id`, not by position or description. Report added, removed, and field changes separately from metadata changes.
6. Also record `updatedAt`, `status`, `minReputation`, `kycRequired`, `kycRequiredForPayment`, `pocRequired`, `submissionFee`, `maxReward`, `minBounty`, `submittedReports`, `totalRewards`, `hackerRanksCount`, and the `rewards` severity map (`critical`/`high`/`medium`/`low`, each a min and max index that must be dereferenced) from the same dict. A missing rep gate or fee is encoded as a null value, which means none. `totalRewards` beside `submittedReports` is the paid-history signal a vetting verdict needs: a program with hundreds of reports and $0 paid is unproven however large its headline maximum, and the gap is what makes a $10 submission fee a bad bet. A scope entry whose criticality maps to a zero-max reward tier (commonly Low) is listed surface but unpayable; say so in the verdict instead of counting it as a live target. A scope entry can also be payable elsewhere: read `programRules` for a forwarding clause (for example LayerZero OFT assets are forwarded to LayerZero's program) and subtract those entries before counting the payable surface. Why: a 42-entry scope can reduce to 23 program-owned entries, and the largest addresses may be the forwarded ones.
7. For recurring checks, use a script-only cronjob (`no_agent=true`) whose script prints nothing when the diff is empty. Failed fetches must keep the previous good state and emit a failure line. When the operator closes a target, pause the watch job with a recorded reason instead of deleting it, and write the closing verdict into the target workspace; a paused job preserves the re-arm path if the scope or program gate changes.
8. When the operator asks to dig into the targets, do not stop at the watchdog. Extract the program rules, clone the pinned in-scope repos sparse, and write a first-pass recon that ends with PoC next steps. See `references/first-pass-recon.md`. For Starknet or Cairo targets, continue with `starknet-cairo-bounty-audit` for the Scarb, Slither, and OS build paths.
9. To find programs the operator can actually submit to (for example, to climb a reputation gate), scan the whole public catalog instead of one program. See `references/program-discovery.md`.

## Pitfalls

- Do not let a stored digest short-circuit the diff on its own. Recompute the previous hash from the stored scopes and metadata and require it to match both the stored field and the new observation; a state file edited by hand, or only partially written, otherwise reports "hash unchanged" while its content differs. WHY: the shortcut exists to save a diff, not to decide whether a diff is possible, and trusting the stored string hid a synthetic change during the verification run.
- `lastUpdated` is platform metadata, not proof that a scope changed. Many programs share a bulk refresh date. Rank freshness only as a hint, then diff the scope entries themselves.
- Do not treat `scopeReview` as a scope revision counter. It advances on ordinary page reads while `updatedAt` stays fixed; diff scope entries by id and ignore counter drift. WHY: a moving counter looks like fresh scope and produces false alarms or bad freshness ranking.
- Read the code-access gate from `programRules`, not from `kycRequired`: a program can show `kycRequired: false` with `kycRequiredForPayment: true` while its rules still require completed KYC plus a paid Medium-or-higher report before granting repository access. WHY: the dashboard flags describe payouts, not code access, so trusting them sends the hunter to a gated repo with no unblock plan.
- Program pages do not expose a per-asset `Added on` date. A diff tells you that an entry changed, not when the underlying code deployment happened.
- Bulk metadata edits can create noise. Keep scope diffs and metadata diffs in separate report sections.
- Do not overwrite last-good state with an error page or a partially parsed payload.
- Scope descriptions contain markdown and CRLF. Normalize whitespace only for display; keep the raw value for diff hashes.
- A scope diff is a change detector, not code analysis. When asked to dig, follow the diff with source recon; a changed target URL is not by itself a vulnerability.
- Verify the browser fallback by importing the module, not by running it: `fetch_browser(slug)` then `observation(...)` on the returned HTML, and compare `content_sha256` with the stored state. A full run rewrites the last-good state, so a hash mismatch caused by render drift would be committed instead of caught. WHY: the fallback's whole value rests on a browser tick being comparable with the HTTP tick, and only a side-by-side hash proves it.
- Treat any program rule that rejects AI-generated reports without a runnable PoC as a hard gate: report hypotheses and a PoC plan, never submission-ready claims.
- Read the page's rendered status line before trusting the metadata `endDate`: a program can read "active now" and offer Submit while `endDate` is months past, and a future date does not prove submissions are open either. WHY: `endDate` is a plan field, the rendered status is the gate, and a program judged by the metadata alone can be skipped or hunted for nothing.
- Turn `submittedReports` and `totalRewards` into a go/no-go before reading any code: paid per report and paid against the headline ceiling size the base rate. A long report count against a small paid total means floor-tier payouts at best, so spend the first PoC where paid history is thicker. WHY: the reward table states a ceiling, only the paid total states what the program actually pays.
- Probe a known-bogus slug before trusting a batch of program URLs. HackenProof answers HTTP 200 with a "Page not found" body for slugs that do not exist, so a status-code sweep marks every guess as live; judge liveness by the `programs-<slug>` key in the `__NUXT_DATA__` payload or the rendered program header. WHY: a shortlist built from 200s is fabricated, and the next pass spends its time on programs that were never there. Other platforms differ: an unknown Immunefi slug returns a real 404, so the same sweep gives a usable negative there and a useless positive on HackenProof.
- A platform catalog page is virtualized: scrolling the public index renders a couple of dozen cards, not the whole set. Absence from that page is not evidence a program is gone; confirm with the program URL and record "no public program with this slug", never "the project has no bounty". WHY: private, renamed and unlisted programs exist, and a false negative closes a real target.

## References

- `references/first-pass-recon.md`: rules extraction, sparse clone of pinned scope refs, and the first-pass report shape.
- `references/program-discovery.md`: catalog-wide scan, gate/payout filtering, and rep-climb shortlist scoring.

## Reference implementation

`E:/audit/starknet-scope-watch/snapshot.py`, `watch.py`, and `README.md`. Cron wrapper: `C:/Users/TUF-GAMING/AppData/Local/hermes/scripts/starknet_scope_watch.py`.

## Verification

- [ ] One foreground run stores a baseline with a nonzero scope count.
- [ ] A synthetic change to a state file is detected as added, removed, or changed by id.
- [ ] A clean run produces empty stdout in `--watch` mode.
- [ ] A tick whose only difference is `scopeReview` prints nothing.
- [ ] A browser-fallback tick on an unchanged program yields the same `content_sha256` as the HTTP tick.
- [ ] Cron job is listed as scheduled with `no_agent=true`.
