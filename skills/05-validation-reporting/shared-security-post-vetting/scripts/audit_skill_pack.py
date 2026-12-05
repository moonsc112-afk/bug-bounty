#!/usr/bin/env python3
"""Audit a Markdown skill pack: counts, loader limits, size, hidden chars.

Usage: python3 audit_skill_pack.py <repo-root> [--cap 1024]

Stdlib only, read-only. Run it on a clone, then read the interesting rows by
hand; the numbers are leads, the verdict needs the file content.
"""
import os
import re
import sys
import unicodedata

CAP = 1024
FM = re.compile(r'^---\r?\n(.*?)\r?\n---\r?\n', re.S)


def field(fm, key):
    m = re.search(r'^' + key + r':[ \t]*(.*)$', fm, re.M)
    if not m:
        return None
    v = m.group(1).strip()
    if v in ('>-', '>', '|', '|-'):
        out = []
        for line in fm[m.end():].splitlines():
            if line.strip() and not line.startswith((' ', '\t')):
                break
            out.append(line.strip())
        return ' '.join(x for x in out if x)
    return v.strip('"').strip()


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else '.'
    cap = int(sys.argv[sys.argv.index('--cap') + 1]) if '--cap' in sys.argv else CAP

    rows, cats, broken, over, hidden = [], set(), [], [], []
    for dirpath, _dirs, files in os.walk(root):
        if '.git' in dirpath.replace('\\', '/').split('/'):
            continue
        if 'SKILL.md' not in files:
            continue
        path = os.path.join(dirpath, 'SKILL.md')
        text = open(path, encoding='utf-8', errors='replace').read()
        rel = os.path.relpath(dirpath, root)
        cats.add(rel.split(os.sep)[0])
        m = FM.match(text)
        if not m:
            broken.append(rel + ' (no frontmatter)')
            fm = ''
        else:
            fm = m.group(1)
        name = field(fm, 'name')
        if name != os.path.basename(dirpath):
            broken.append(rel + ' (name != dir)')
        desc = field(fm, 'description') or ''
        if len(desc) > cap:
            over.append((len(desc), rel))
        cc = sorted({ch for ch in text if unicodedata.category(ch) in ('Cf', 'Cc')
                     and ch not in '\n\t\r'})
        if cc:
            hidden.append((rel, [hex(ord(c)) for c in cc]))
        body = text[m.end():] if m else text
        rows.append((len(body.split()), rel))

    total = sum(w for w, _ in rows)
    print('skills: %d' % len(rows))
    print('top-level dirs: %d' % len([c for c in cats if c not in ('.', '')]))
    print('words: %d  approx tokens: %d' % (total, int(total * 1.35)))
    print('\nlargest files:')
    for w, rel in sorted(rows, reverse=True)[:10]:
        print('  %7d  %s' % (w, rel))
    print('\ndescription over %d chars: %d' % (cap, len(over)))
    for n, rel in sorted(over, reverse=True):
        print('  %5d  %s' % (n, rel))
    print('\nfrontmatter problems: %d' % len(broken))
    for rel in broken[:10]:
        print('  ' + rel)
    print('\nfiles with Cf/Cc chars: %d' % len(hidden))
    for rel, codes in hidden[:10]:
        print('  %s %s' % (rel, ' '.join(codes)))


if __name__ == '__main__':
    main()
