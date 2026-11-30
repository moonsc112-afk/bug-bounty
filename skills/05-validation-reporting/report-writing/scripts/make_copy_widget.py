#!/usr/bin/env python3
"""Build an HTML page that carries a file's exact text in a copyable textarea.

Usage: python make_copy_widget.py <source-file> [output.html] [hint text]

Use when report or PoC text has to reach a web form intact: the page shows the
raw characters with fences preserved, a Copy button and a select-all fallback.
Prints the output path, character count and a fence integrity report so the
caller can confirm the paste will carry a code block.
"""
from __future__ import annotations

import html
import pathlib
import sys

TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><style>
  .bar{display:flex;gap:10px;align-items:center;margin:0 0 8px}
  button{font:inherit;font-size:13px;padding:8px 14px;border-radius:8px;cursor:pointer;
         border:1px solid var(--border);background:var(--card);color:var(--foreground)}
  button:hover{border-color:var(--accent);color:var(--accent)}
  .ok{color:#34d399;font-size:13px}
  .hint{color:var(--muted-foreground);font-size:12px;margin:0 0 10px;line-height:1.5}
  textarea{width:100%;height:420px;box-sizing:border-box;resize:vertical;
           font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;font-size:12px;
           line-height:1.5;padding:12px;border-radius:8px;border:1px solid var(--border);
           background:var(--card);color:var(--foreground)}
</style></head><body>
<div class="bar"><button id="cp">Copy raw text</button><button id="sel">Select all</button><span class="ok" id="msg"></span></div>
<p class="hint">__HINT__</p>
<textarea id="src" spellcheck="false">__BODY__</textarea>
<script>
var ta = document.getElementById('src'), msg = document.getElementById('msg');
function flash(t){ msg.textContent = t; setTimeout(function(){ msg.textContent = ''; }, 2200); }
document.getElementById('cp').onclick = async function(){
  try { await navigator.clipboard.writeText(ta.value); flash('Copied'); return; } catch(e){}
  ta.focus(); ta.select();
  try { document.execCommand('copy'); flash('Copied (execCommand)'); }
  catch(e){ flash('Clipboard blocked, press Ctrl+C'); }
};
document.getElementById('sel').onclick = function(){ ta.focus(); ta.select(); flash('Selected, press Ctrl+C'); };
</script>
</body></html>"""

DEFAULT_HINT = (
    "This is the file byte for byte. Click Copy raw text, or Select all then Ctrl+C, "
    "then paste into the form. Do not retype or reformat it."
)


def fence_report(text: str) -> str:
    lines = text.splitlines()
    fences = [(i, l) for i, l in enumerate(lines, 1) if l.lstrip().startswith("```")]
    col0 = all(l == l.lstrip() for _, l in fences)
    paired = len(fences) % 2 == 0
    return (
        f"lines={len(lines)} chars={len(text)} fences={len(fences)} "
        f"at_column_0={col0} paired={paired} positions={[i for i, _ in fences]}"
    )


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__.strip())
        return 2

    src = pathlib.Path(sys.argv[1])
    raw = src.read_text(encoding="utf-8")
    if "</textarea" in raw.lower():
        print("refusing: source contains a textarea terminator")
        return 1

    if len(sys.argv) > 2 and sys.argv[2]:
        out = pathlib.Path(sys.argv[2])
    else:
        out = src.with_suffix(".copy.html")
    hint = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_HINT

    page = (
        TEMPLATE.replace("__HINT__", html.escape(hint))
        .replace("__BODY__", html.escape(raw, quote=False))
    )
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")

    print(out.resolve())
    print(fence_report(raw))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
