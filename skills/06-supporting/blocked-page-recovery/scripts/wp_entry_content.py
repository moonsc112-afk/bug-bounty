#!/usr/bin/env python3
"""Fetch an article and return only its main body as markdown.

Usage:
    python3 wp_entry_content.py URL [--out FILE]
    python3 wp_entry_content.py --file page.html [--out FILE]
"""
import argparse, html, re, sys, time, urllib.request

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/125.0 Safari/537.36")

def fetch(url, timeout=25, retries=3):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except Exception as exc:
            last = exc
            time.sleep(1.5 * (attempt + 1))
    raise last

def body_fragment(page):
    m = re.search(r'<div class="content post-excerpt entry-content clearfix">(.*?)</div><!-- \.entry-content -->',
                  page, re.S | re.I)
    if not m:
        m = re.search(r'<div class="[^"]*entry-content[^"]*"[^>]*>(.*?)</div><!-- \.entry-content -->',
                      page, re.S | re.I)
    return m.group(1) if m else ""

def to_markdown(fragment):
    s = re.sub(r"<(script|style|noscript)[^>]*>.*?</\1>", "", fragment, flags=re.S | re.I)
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
    s = html.unescape(s)
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n[ \t]+", "\n", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url", nargs="?")
    ap.add_argument("--file", help="read saved HTML instead of fetching")
    ap.add_argument("--out", help="write markdown to this path")
    ap.add_argument("--timeout", type=int, default=25)
    args = ap.parse_args()
    if not args.url and not args.file:
        ap.error("give a URL or --file")
    page = (open(args.file, encoding="utf-8", errors="ignore").read() if args.file
            else fetch(args.url, args.timeout))
    fragment = body_fragment(page)
    if not fragment:
        sys.exit("no entry-content block found; use scripts/html_to_text.py instead")
    md = to_markdown(fragment)
    if len(md) < 200:
        sys.exit(f"suspiciously short body ({len(md)} chars); check the fragment")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(md + "\n")
        print(f"wrote {args.out} ({len(md)} chars)")
    else:
        print(md)

if __name__ == "__main__":
    main()
