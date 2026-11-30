# Dead SPA data recovery

When a shared link points at a client-rendered curated directory (reading list,
tool index, report corpus) and the page shows an empty shell or a permanent
loading label, do not conclude the resource is gone. The dataset often survives
in an archived bundle. This recipe recovers it and separates a broken app from
a reader-proxy cache.

## 1. Tell a broken app from a cached render

Fetch the raw HTML and inspect the data client config. For a Supabase app the
config lives in an inline, base64 module in the import map:

```bash
curl -sL "<site>" -o page.html
```

```python
import re, json, base64
h = open("page.html", encoding="utf-8", errors="replace").read()
im = json.loads(re.search(r'<script type="importmap">(.*?)</script>', h, re.S).group(1))
for name, src in im["imports"].items():
    if src.startswith("data:application/javascript;base64,"):
        code = base64.b64decode(src.split("base64,", 1)[1]).decode("utf-8", "replace")
        print("====", name)
        print(code[:600])
```

A valid Supabase anon key is a JWT: three dot-separated segments, starting
`eyJ`. A value like `eyJhbG...Vv5Y` is a redacted placeholder, not a key to
repair or guess. Confirm the break with both checks:

- Direct REST probe with the literal key returns `401`:
  `curl -s -o /dev/null -w "%{http_code}" "https://<project>.supabase.co/rest/v1/<table>?select=id&limit=1" -H "apikey: <key>"`
- A clean Chromium session stays on the loading text and never requests the
  Supabase host:

```python
print(js("document.body.innerText.slice(0,200)"))
print(js("JSON.stringify(performance.getEntriesByType('resource').map(e=>e.name).filter(n=>n.includes('supabase')))"))
```

No request plus the loading label means the client threw before fetching. That
is a broken deployment, not a slow one.

**Reader-proxy trap.** Jina can still return a complete markdown render of the
same page from cache, even with `x-no-cache: true`; asking it for HTML
(`x-respond-with: html`) returned only the shell. Treat a reader render as a
snapshot and cite it as such. Liveness is decided by the browser and the REST
probe, not by the reader.

## 2. Find an archived build with the data embedded

List snapshots, then fetch the raw HTML with the `id_` modifier. Without `id_`
the archive injects its toolbar and rewrites URLs.

```bash
curl -sL "https://web.archive.org/cdx/search/cdx?url=<domain>&output=json&limit=40"
curl -sL "https://web.archive.org/web/<timestamp>id_/https://<domain>/" -o wayback.html
```

Choosing the snapshot: a static build is usually larger (50 KB and up) than the
backend shell (about 25 KB), and an unchanged shell repeats the same CDX
digest across months. Prefer a snapshot from before the backend migration, and
check the import map for a module that holds the dataset, often named `@/data`.
Enumerate every `data:` module, because names differ between builds.

```python
im = json.loads(re.search(r'<script type="importmap">(.*?)</script>', h, re.S).group(1))
for name, src in im["imports"].items():
    if src.startswith("data:") and "data" in name.lower():
        code = base64.b64decode(src.split("base64,", 1)[1]).decode("utf-8", "replace")
        open("data.js", "w", encoding="utf-8").write(code)
```

The dataset is usually an exported array of object literals with unquoted keys
and trailing commas, which is not JSON. Quote the keys and strip the trailing
commas before parsing:

```python
body = src.split("export const readingListData =", 1)[1].strip().rstrip(";")
body = re.sub(r'(\n\s*)([a-zA-Z_]+):', r'\1"\2":', body)
body = re.sub(r',\s*([}\]])', r'\1', body)
data = json.loads(body)
```

Assert the recovered count against the UI total or the screenshot before using
it. If no snapshot carries the data and the live key is redacted everywhere,
say the dataset is unrecoverable and report only the cached totals.

## 3. Audit the recovered dataset

Compute these before writing a verdict:

- rows, unique URLs, duplicate count (duplicates inflate a list by a few percent)
- tag or category counts, plus a sample check for wrong tags; auto-tagged
  corpora mix unrelated tags onto the same item
- date range and the share of rows added on days with five or more additions;
  that means the timestamp is ingestion, not publication
- domain concentration and a stack-keyword hit count, reading near-misses in
  context (`oracle` in an SSRF article is not a blockchain oracle)
- link health over every row, with one retry pass; classify `404/410` as dead,
  `403/405/418/503` as bot-block, and network errors as unknown

```python
import concurrent.futures as cf, requests
H = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"}
def check(u):
    try:
        r = requests.get(u, headers=H, timeout=12, allow_redirects=True, stream=True)
        c = r.status_code
        r.close()
        return u, c
    except Exception:
        return u, 0
with cf.ThreadPoolExecutor(max_workers=32) as ex:
    rows = list(ex.map(check, urls))
```

Retry non-200 rows once with a different user agent and a longer timeout before
calling them dead.

## 4. Date the screenshot and measure dormancy

- Compare the totals and page count printed in the post's screenshot with the
  live or cached build. A lower total plus an older newest row means the image
  is a capture of an earlier build, not a current view.
- Compare CDX digests across snapshots. An identical digest over months means
  the shell did not change, so a key present in December was still there in
  June.
- Compare the newest row timestamp with today. A five-month gap is dormancy,
  not a live list.

## Pitfalls

- Never try to reconstruct or brute-force a redacted key. It is a placeholder,
  and the API answers 401 for a reason.
- A reader-proxy render is not proof of liveness; it is a snapshot.
- `dateAdded` is ingestion time. Do not present it as the article's publication
  date.
- Auto-tags can be wrong on individual rows. Verify a sample before filtering by
  tag, and say in the verdict that tags are noisy.
- Use `id_` on Wayback fetches; the normal URL rewrites links and adds a toolbar.
- Client-side redirects between a vanity domain and the canonical host are
  common. Read the bundle for `window.location.replace` and use the canonical
  host for API calls.

## Output shape

State: recovered N rows from the build dated X, current app broken at the key
check, newest row dated Y, and the counts above. Mark cached totals as cached
and recovered rows as recovered. Do not present the recovered dataset as the
site's current contents.
