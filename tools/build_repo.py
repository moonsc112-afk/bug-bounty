#!/usr/bin/env python3
"""Build or refresh the published bug-bounty tree.

Two modes:

    python tools/build_repo.py            # sync every manifest skill from the
                                          # local Hermes library into skills/
    python tools/build_repo.py --index    # rebuild README.md,
                                          # BUG_BOUNTY_SKILLS.md and manifest
                                          # from the tree already in this repo

The manifest is the source of truth for which skills are published and in
which category. --index never touches skill content, so a targeted fix can be
published without dragging unrelated library edits along.
"""
import argparse
import json
import os
import re
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.expanduser("~/AppData/Local/hermes/skills")
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".mypy_cache", "node_modules"}

CATS = [
    ("01-web-api-hunting", "Web/API, XSS, SSRF, SQLi, OAuth, JWT, GraphQL, business logic, deserialization"),
    ("02-recon-targeting", "Pemilihan target, scope watch, OSINT, writeup intel, negosiasi payout"),
    ("03-web3-smart-contract", "EVM, Solana, Sui, Starknet, NEAR, DeFi, bridges, Foundry harness"),
    ("04-security-auditing", "Audit kode, agent/MCP, mobile, desktop, cloud, redteam, native"),
    ("05-validation-reporting", "Validasi finding, PoC, evidence hygiene, Bugcrowd/Sherlock reporting"),
    ("06-supporting", "QA, debugging, offload, scraping, tooling pendukung"),
]
DESC_LIMIT = 300


def find_skill(name):
    for base, _, files in os.walk(LIB):
        if "SKILL.md" in files and os.path.basename(base) == name:
            return base
    return None


def parse_meta(path):
    text = open(path, encoding="utf-8", errors="replace").read().replace("\r\n", "\n")
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    name = desc = ""
    if not m:
        return name, desc
    lines = m.group(1).splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("name:"):
            name = line.split(":", 1)[1].strip().strip('"').strip("'")
        elif line.startswith("description:"):
            raw = line.split(":", 1)[1].strip()
            if raw in (">-", ">", "|", "|-"):
                block = []
                i += 1
                while i < len(lines) and (not lines[i].strip() or lines[i].startswith((" ", "\t"))):
                    block.append(lines[i].strip())
                    i += 1
                desc = " ".join(x for x in block if x)
                continue
            if raw[:1] in ('"', "'") and raw[-1:] == raw[:1]:
                raw = raw[1:-1]
            desc = raw
        i += 1
    return name, desc


def clip(desc, limit=DESC_LIMIT):
    desc = " ".join(desc.split())
    return desc[:limit]


def copy_skill(src, dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    os.makedirs(dst, exist_ok=True)
    count = 0
    for base, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        rel = os.path.relpath(base, src)
        target = dst if rel == "." else os.path.join(dst, rel)
        os.makedirs(target, exist_ok=True)
        for f in files:
            shutil.copy2(os.path.join(base, f), os.path.join(target, f))
            count += 1
    return count


def count_files():
    return sum(len(files) for _, _, files in os.walk(os.path.join(ROOT, "skills")))


def write_doc(path, text):
    """Write a generated doc with the line ending the file already uses."""
    eol = "\n"
    if os.path.exists(path) and b"\r\n" in open(path, "rb").read(4096):
        eol = "\r\n"
    open(path, "w", encoding="utf-8", newline=eol).write(text)


def existing_order():
    """Keep the order a previous build published, so reruns stay byte-stable."""
    path = os.path.join(ROOT, "README.md")
    order = {}
    if os.path.exists(path):
        for name, cat in re.findall(r"\[`([^`]+)`\]\(skills/([^/)]+)/", open(path, encoding="utf-8").read()):
            order.setdefault(cat, []).append(name)
    return order


def write_indexes(entries, src_map):
    by_cat = {c: [] for c, _ in CATS}
    for e in entries:
        cat, name = e["cat"], e["name"]
        _, desc = parse_meta(os.path.join(ROOT, "skills", cat, name, "SKILL.md"))
        by_cat[cat].append((name, desc))
    order = existing_order()
    for cat in by_cat:
        rank = {n: i for i, n in enumerate(order.get(cat, []))}
        by_cat[cat].sort(key=lambda x: (rank.get(x[0], len(rank)), x[0]))

    n_skills = sum(len(v) for v in by_cat.values())
    total_files = count_files()

    out = [
        "# Bug Bounty Skills",
        "",
        "Kumpulan skill untuk perburuan bug, audit smart contract, validasi PoC, dan pelaporan. "
        "Disusun dari library skill Hermes dan disinkronkan ulang.",
        "",
        f"**{n_skills} skill**, **{total_files} file**. File pendukung (references, scripts, templates) ikut disalin.",
        "",
        "## Struktur",
        "",
        "- `BUG_BOUNTY_SKILLS.md` - seluruh isi skill dalam satu file.",
        "- `skills/<kategori>/<nama>/SKILL.md` - skill per file.",
        "",
        "## Kategori",
        "",
        "| Kategori | Jumlah | Fokus |",
        "|---|---:|---|",
    ]
    for cat, focus in CATS:
        out.append(f"| [{cat}](skills/{cat}/) | {len(by_cat[cat])} | {focus} |")
    out += ["", "## Daftar Skill", ""]
    for cat, _ in CATS:
        out += [f"### {cat}", "", "| Skill | Deskripsi |", "|---|---|"]
        for name, desc in by_cat[cat]:
            cell = clip(desc).replace("|", "\\|")
            out.append(f"| [`{name}`](skills/{cat}/{name}/SKILL.md) | {cell} |")
        out.append("")
    out += [
        "## Catatan",
        "",
        "Konten skill bersifat generik dan tidak berisi kredensial. "
        "Gunakan sesuai scope program bounty masing-masing.",
    ]
    write_doc(os.path.join(ROOT, "README.md"), "\n".join(out) + "\n")

    buf = [
        "# Bug Bounty Skills - Kompilasi Lengkap",
        "",
        f"{n_skills} skill bug bounty / security, disinkronkan dari library skill Hermes.",
        "",
        "## Daftar Isi",
        "",
    ]
    for cat, _ in CATS:
        buf += [f"### {cat}", ""]
        for name, desc in by_cat[cat]:
            buf.append(f"- [`{name}`](#{cat}-{name}) - {clip(desc)}")
        buf.append("")
    buf += ["", "---", ""]
    for cat, _ in CATS:
        buf += [f"## {cat}", ""]
        for name, desc in by_cat[cat]:
            body = open(os.path.join(ROOT, "skills", cat, name, "SKILL.md"), encoding="utf-8").read().replace("\r\n", "\n")
            m = re.match(r"---\n.*?\n---\n", body, re.S)
            if m:
                body = body[m.end():]
            buf += [
                f"### {name}",
                "",
                f"*Sumber: `skills/{cat}/{name}/SKILL.md`*",
                "",
                f"> {clip(desc)}",
                "",
                body.lstrip("\n").rstrip(),
                "",
                "---",
                "",
            ]
    buf.append("")
    write_doc(os.path.join(ROOT, "BUG_BOUNTY_SKILLS.md"), "\n".join(buf))

    skills_out = []
    for c, _ in CATS:
        for n, _ in sorted(by_cat[c]):
            skills_out.append({"name": n, "cat": c, "source": src_map.get((c, n), "live")})
    manifest = {"count": n_skills, "files": total_files, "skills": skills_out}
    write_doc(os.path.join(ROOT, "manifest.json"), json.dumps(manifest, indent=2) + "\n")
    return n_skills, total_files


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--index", action="store_true", help="rebuild indexes from this repo only")
    args = ap.parse_args()

    manifest = json.load(open(os.path.join(ROOT, "manifest.json"), encoding="utf-8"))
    entries = manifest["skills"]
    src_map = {(e["cat"], e["name"]): e.get("source", "live") for e in entries}

    if not args.index:
        for e in entries:
            name, cat = e["name"], e["cat"]
            src = find_skill(name)
            if not src:
                print(f"MISSING in library: {name}", file=sys.stderr)
                continue
            copy_skill(src, os.path.join(ROOT, "skills", cat, name))

    n, f = write_indexes(entries, src_map)
    print(f"indexed {n} skills, {f} files")


if __name__ == "__main__":
    main()
