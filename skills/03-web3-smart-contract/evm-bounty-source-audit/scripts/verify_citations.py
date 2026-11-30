#!/usr/bin/env python3
"""Verify file:line citations in review artifacts against a source tree.

Usage:
  python scripts/verify_citations.py \
      --artifacts 'E:/audit/<target>/findings/*/result.json' \
      --roots E:/audit/<target>/repos/<repo1> E:/audit/<target>/repos/<repo2> \
      [--check-text]

Exit code 1 means at least one citation did not resolve or exceeded the file
length. --check-text additionally rejects em-dash and CJK/Korean fragments in
Indonesian deliverables.
"""
from __future__ import annotations

import argparse
import glob
import os
import re
import sys

CITE = re.compile(r"([A-Za-z0-9_./\\-]+\.sol):(\d+)(?:-(\d+))?")
CJK = re.compile(r"[\u4e00-\u9fff\uac00-\ud7af]")
EM_DASH = "\u2014"


def build_index(roots):
    paths = []
    by_name = {}
    for root in roots:
        for dirpath, _dirs, files in os.walk(root):
            for name in files:
                if not name.endswith(".sol"):
                    continue
                path = os.path.join(dirpath, name).replace("\\", "/")
                paths.append(path)
                by_name.setdefault(name, []).append(path)
    return paths, by_name


def resolve(candidate, paths, by_name):
    text = candidate.replace("\\", "/")
    exact = [p for p in paths if p == text or p.endswith("/" + text)]
    if exact:
        return exact
    return by_name.get(text.rsplit("/", 1)[-1], [])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifacts", nargs="+", required=True, help="files or globs")
    ap.add_argument("--roots", nargs="+", required=True, help="source roots to index")
    ap.add_argument("--check-text", action="store_true")
    args = ap.parse_args()

    paths, by_name = build_index(args.roots)
    files = []
    for pattern in args.artifacts:
        files.extend(glob.glob(pattern))
    if not files:
        print("no artifacts matched")
        return 1

    length_cache = {}

    def line_count(path):
        if path not in length_cache:
            with open(path, encoding="utf-8", errors="replace") as fh:
                length_cache[path] = sum(1 for _ in fh)
        return length_cache[path]

    total = 0
    invalid = []
    for artifact in files:
        with open(artifact, encoding="utf-8") as fh:
            text = fh.read()
        if args.check_text:
            if EM_DASH in text:
                invalid.append((artifact, "-", "em-dash in artifact"))
            for match in CJK.finditer(text):
                invalid.append((artifact, "-", "CJK fragment at offset %d" % match.start()))
        for match in CITE.finditer(text):
            total += 1
            path = match.group(1)
            last = int(match.group(3) or match.group(2))
            candidates = resolve(path, paths, by_name)
            if not candidates:
                invalid.append((artifact, path, "no file"))
            elif not any(last <= line_count(p) for p in candidates):
                invalid.append((artifact, path, "line out of range"))

    print("artifacts=%d indexed_sources=%d citations=%d invalid=%d" % (
        len(files), len(paths), total, len(invalid)))
    for row in invalid[:100]:
        print("INVALID", *row)
    return 1 if invalid else 0


if __name__ == "__main__":
    sys.exit(main())
