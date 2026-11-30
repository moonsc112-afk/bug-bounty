"""Extract full article text from a WordPress-style entry-content block.

Usage:
  python extract_entry_content.py urls.json outdir [start] [end]

urls.json is a JSON array of article URLs. Files are named from the last
URL path segment. Existing files are overwritten only after a successful
extraction. Set FETCH_TIMEOUT to raise the per-request timeout (default 25).
"""

import datetime, html as htmlmod
import json, os, re, sys, time, urllib.request

URLS = json.load(open(sys.argv[1], encoding="utf-8"))
DEST = sys.argv[2]
START = int(sys.argv[3]) if len(sys.argv) > 3 else 0
END = int(sys.argv[4]) if len(sys.argv) > 4 else len(URLS)
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36"
os.makedirs(DEST, exist_ok=True)


def slug(u):
    s = u.rstrip("/").split("/")[-1]
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return s[:110] or "article"


def fetch(url):
    timeout = int(os.environ.get("FETCH_TIMEOUT", "25"))
    last = None
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except Exception as exc:
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise last


def html_to_md(s):
    s = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", "", s, flags=re.S | re.I)
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</(p|div|li|h[1-6]|pre|blockquote|tr|section|article)>", "\n\n", s, flags=re.I)
    s = re.sub(r"<li[^>]*>", "- ", s, flags=re.I)
    for i in range(1, 7):
        s = re.sub(rf"<h{i}[^>]*>", "#" * i + " ", s, flags=re.I)
    s = re.sub(r"<(strong|b)[^>]*>", "**", s, flags=re.I)
    s = re.sub(r"</(strong|b)>", "**", s, flags=re.I)
    s = re.sub(r"<(em|i)[^>]*>", "*", s, flags=re.I)
    s = re.sub(r"</(em|i)>", "*", s, flags=re.I)
    s = re.sub(r"<pre[^>]*>", "\n```\n", s, flags=re.I)
    s = re.sub(r"</pre>", "\n```\n", s, flags=re.I)
    s = re.sub(r"<code[^>]*>", "`", s, flags=re.I)
    s = re.sub(r"</code>", "`", s, flags=re.I)
    s = re.sub(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>', r"[\2](\1)", s, flags=re.S | re.I)
    s = re.sub(r'<img[^>]*alt="([^"]*)"[^>]*>', r"![\1]", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = htmlmod.unescape(s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n[ \t]+", "\n", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


def extract(url):
    h = fetch(url)
    m = re.search(
        r'<div class="content post-excerpt entry-content clearfix">(.*?)</div><!-- \.entry-content -->',
        h, re.S | re.I,
    )
    if not m:
        m = re.search(r'<div class="[^"]*entry-content[^"]*"[^>]*>(.*?)</div><!-- \.entry-content -->', h, re.S | re.I)
    body = html_to_md(m.group(1)) if m else ""
    t = re.search(r"<title[^>]*>(.*?)</title>", h, re.S | re.I)
    title = htmlmod.unescape(t.group(1)).strip() if t else slug(url)
    return re.sub(r"\s*-\s*Hacking Articles\s*$", "", title), body


report = []
for i in range(START, END):
    url = URLS[i]
    try:
        title, body = extract(url)
        if len(body) < 200:
            raise RuntimeError(f"suspiciously short body: {len(body)} chars")
        path = os.path.join(DEST, slug(url) + ".md")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(f"<!-- source: {url} -->\n<!-- fetched: {datetime.date.today().isoformat()} -->\n<!-- extractor: entry-content -->\n\n# {title}\n\n{body}\n")
        report.append({"url": url, "chars": len(body), "status": "ok"})
    except Exception as exc:
        report.append({"url": url, "status": "FAIL", "reason": str(exc)[:160]})
    time.sleep(0.4)

json.dump(report, open(os.path.join(DEST, "extract_report.json"), "w", encoding="utf-8"), indent=2)
ok = sum(1 for r in report if r["status"] == "ok")
print(f"ok={ok} fail={len(report)-ok}")
