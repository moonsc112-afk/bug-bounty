# Bugcrowd brief verification

Load this before ranking a Bugcrowd program, or when cross-checking a prior session's claims about one. The live brief is the only authority; directories and prior sessions are leads.

## 1. Extract the page that actually renders

Bugcrowd renders the program header, description, and rules in normal DOM, but the target cards, per-target reward charts, and asset sub-lists can live inside shadow roots. `document.body.innerText` returns the header and rules and makes the Targets block look empty. Walk shadow roots before concluding the scope is missing:

```js
(() => {
  const out = [];
  function walk(node) {
    if (!node) return;
    if (node.nodeType === 3) {
      const s = node.textContent.trim();
      if (s) out.push(s);
      return;
    }
    if (node.nodeType !== 1) return;
    const st = getComputedStyle(node);
    if (st.display === "none" || st.visibility === "hidden") return;
    if (node.shadowRoot) walk(node.shadowRoot);
    for (const child of node.childNodes) walk(child);
  }
  walk(document.body);
  return out.join(" | ");
})()
```

Print slices around `Targets`, `Payment reward chart`, `What's new`, and `Recent activity`. A full-page screenshot is a second check that the page actually rendered; if the text extraction and screenshot disagree, the screenshot wins.

The JSON route is not a fallback: `/engagements/<slug>.json` can answer `{"errors":[{"detail":"Not acceptable"}]}` and the changelog route can render blank. The announcements on the main page carry the scope-change text.

## 2. Read the chart per target, not per program

A program can define a separate P1 to P4 chart for each target group, for example Devices, Mobile Apps, and Cloud. Record a row per target:

| Field | What to capture |
|---|---|
| Target name | `Devices`, `Mobile Apps`, `Cloud`, or the platform's label |
| Scope | In scope or out of scope |
| Methods | The exact methods listed per path, e.g. collection GET/POST, item PUT/DELETE |
| Chart | P1, P2, P3, P4 amounts attached to that target |
| Assets | The sub-list, counted explicitly |

Traps:

- `Targets 4 out of 4` is the scope rating, not four assets.
- Out-of-scope target groups still appear in the target list. Do not count them as in-scope assets.
- The program header's top reward is the maximum across all groups. It is not the reward for the target you will test.
- A single target's chart must never be summarized as the whole program. State the target name next to the numbers.
- The collection and item paths can accept different methods. Read the method column, not the path family.

## 3. Separate rolling stats from lifetime stats

- `Vulnerabilities rewarded` is a lifetime count.
- `Average payout` and `Validation within N days` are rolling three-month metrics. They change between sessions; re-read them and do not repeat a prior session's number.
- A directory's snapshot can preserve an older rolling value. Quote the live page and note the directory date if it differs.

## 4. Treat directories as leads

Check at least the top reward, the scope count, and the disclosure rule against the program page. Directories can:

- round the top reward up to a marketing number;
- summarize one target's chart as the whole program;
- mark public disclosure as allowed when the brief forbids it;
- lag a scope change announced on the program page.

When they conflict, quote the program page and record the directory error. Do not silently repeat the directory's number.

## 5. Cross-check a prior session

1. Run `session_search` for the target name and collect every claim from prior sessions: reward chart, scope, rules, company status, and technical claims.
2. Open the live brief and extract the header, stats, targets, charts, rules, announcements, and recent activity.
3. Build a table with columns: claim, status (`Terverifikasi`, `Koreksi`, `Tidak didukung`), evidence.
4. For every correction, state the consequence for the hunt: which payout tier changes, which surface is now out of scope, which test angle is dead.
5. Verify company status from a first-party press release or filing, not from a blog summary.
6. Save `<target>-crosscheck-<date>.md` in the audit root with `Terverifikasi` and `Koreksi` sections and source URLs. Write Indonesian without em-dash and deliver with a `MEDIA:` line.

## 6. Verify technical claims against a primary source

A prior session's technical claim is not evidence. A claim such as "local MQTT is solid" or "the magic packet only works on older models" needs the primary writeup or repository. If the repository lists the newer model as supported, the claim is unsupported. Then check scope: a technically true angle on a model that is not in the device target is unpayable even if the finding is real.

## 7. Deliverable shape

Keep the crosscheck short enough to act on:

- one verdict line at the top;
- a `Terverifikasi` table;
- a `Koreksi` section with one heading per correction and the strategy consequence;
- a source list of program page, first-party releases, and primary technical writeups.

Do not put the crosscheck file inside the skill library. It belongs in the target's audit directory.
