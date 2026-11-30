#!/usr/bin/env python3
"""Strip a saved HTML file to readable text, in document order.

Usage: python3 html_to_text.py <page.html> [max_chars]
Drops scripts/styles, blank lines and consecutive duplicates.
For live/dead STATE markers, grep the RAW html file — not this output.
"""
import html as html_mod
import re
import sys

if len(sys.argv) < 2:
    sys.exit("usage: python3 html_to_text.py <page.html> [max_chars]")

limit = int(sys.argv[2]) if len(sys.argv) > 2 else 8000
raw = open(sys.argv[1], encoding="utf-8", errors="ignore").read()
raw = re.sub(r"<script[\s\S]*?</script>", " ", raw, flags=re.I)
raw = re.sub(r"<style[\s\S]*?</style>", " ", raw, flags=re.I)
txt = html_mod.unescape(re.sub(r"<[^>]+>", "\n", raw))
lines = [l.strip() for l in txt.split("\n") if l.strip()]
out = []
for l in lines:
    if not out or out[-1] != l:
        out.append(l)
print("\n".join(out)[:limit])
