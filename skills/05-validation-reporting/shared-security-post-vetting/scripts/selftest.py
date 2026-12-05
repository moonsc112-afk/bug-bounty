#!/usr/bin/env python3
"""Self-test for the lab harness in this directory.

Exercises the three helpers end to end so a broken fixture is caught before a
tool verdict is written from it:

  * lab_target.py     starts, resolves, logs requests
  * lab_verify.py     scores the fixture (13 checks) against a running lab,
                      and again through --spawn on a fresh port
  * score_scan_report.py  counts, noise ratio, duplicates, raw-evidence
                          coverage, JSONL input, clean error on a missing file

Deterministic and network-free: one free local port, one temp dir, one sleep
of one second. Exit 0 means the harness is usable.

Usage:  python scripts/selftest.py [-v]
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def run(*args, timeout=180):
    return subprocess.run([sys.executable, *args], capture_output=True, text=True, timeout=timeout)


def wait_up(url, tries=60):
    for _ in range(tries):
        try:
            urllib.request.urlopen(url + "/about", timeout=1)
            return True
        except Exception:
            time.sleep(0.2)
    return False


def compiles(path):
    try:
        compile(open(path, encoding="utf-8").read(), path, "exec")
        return True, ""
    except SyntaxError as e:
        return False, f"{e.msg} line {e.lineno}"


def main():
    ap = argparse.ArgumentParser(description="Self-test for the scanner lab harness")
    ap.add_argument("-v", "--verbose", action="store_true", help="show child process output")
    args = ap.parse_args()

    tmp = tempfile.mkdtemp(prefix="lab-selftest-")
    lab_dir = os.path.join(tmp, "lab")
    os.makedirs(lab_dir, exist_ok=True)
    lab = None
    try:
        for name in ("lab_target.py", "lab_verify.py", "score_scan_report.py"):
            ok, err = compiles(os.path.join(HERE, name))
            check(f"syntax: {name}", ok, err)

        port = free_port()
        base = f"http://127.0.0.1:{port}"
        lab = subprocess.Popen([sys.executable, os.path.join(HERE, "lab_target.py"),
                                "--port", str(port), "--base", lab_dir, "--slow", "1"],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        check("lab_target answers /about", wait_up(base), base)

        v = run(os.path.join(HERE, "lab_verify.py"), "--url", base, "--base", lab_dir, "--slow", "1")
        if args.verbose:
            print(v.stdout)
        check("lab_verify 13/13 on live target",
              "13/13 checks passed" in v.stdout and v.returncode == 0,
              (v.stdout.strip().splitlines() or ["no output"])[-1])
        check("lab_verify proves traversal outside base",
              "PASS traversal reads OUTSIDE base" in v.stdout)

        port2 = free_port()
        lab2_dir = os.path.join(tmp, "lab2")
        os.makedirs(lab2_dir, exist_ok=True)
        sp = run(os.path.join(HERE, "lab_verify.py"), "--spawn", "--port", str(port2),
                 "--base", lab2_dir, "--slow", "1")
        check("lab_verify --spawn 13/13", "13/13 checks passed" in sp.stdout and sp.returncode == 0,
              (sp.stdout.strip().splitlines() or ["no output"])[-1])

        report = {"vulnerabilities": [
            {"type": "Security Misconfiguration", "severity": "low", "url": "http://t/a", "parameter": None},
            {"type": "Missing Header", "severity": "low", "url": "http://t/b"},
            {"type": "Cross-Site Scripting (XSS)", "severity": "high", "url": "http://t/s", "parameter": "q"},
            {"type": "SQL Injection", "severity": "critical", "url": "http://t/sql", "parameter": "id"},
            {"type": "SQL Injection", "severity": "critical", "url": "http://t/sql", "parameter": "id"},
            {"type": "Path Traversal", "severity": "high", "url": "http://t/d", "parameter": "file",
             "request": "GET /d?file=../x HTTP/1.1", "response": "HTTP/1.1 200 OK"},
        ]}
        rp = os.path.join(tmp, "report.json")
        with open(rp, "w", encoding="utf-8") as f:
            json.dump(report, f)

        s = run(os.path.join(HERE, "score_scan_report.py"), rp)
        check("scorer reads 6 findings", "findings: 6" in s.stdout, s.stderr[-100:])
        check("scorer noise 2/6 (33%)", "noise: 2/6 (33%)" in s.stdout)
        check("scorer flags 1 duplicate", "duplicate findings after noise filter: 1 extra" in s.stdout)
        check("scorer raw evidence 1/6", "findings with raw request AND response: 1/6" in s.stdout)
        check("scorer exit 0", s.returncode == 0, s.stderr[-100:])

        jl = os.path.join(tmp, "report.jsonl")
        with open(jl, "w", encoding="utf-8") as f:
            for v_ in report["vulnerabilities"][:2]:
                f.write(json.dumps(v_) + "\n")
        j = run(os.path.join(HERE, "score_scan_report.py"), jl, "--jsonl")
        check("scorer reads JSONL", "findings: 2" in j.stdout and j.returncode == 0, j.stderr[-100:])

        m = run(os.path.join(HERE, "score_scan_report.py"), os.path.join(tmp, "nope.json"))
        check("missing report exits 2", m.returncode == 2 and "no report matched" in m.stderr,
              m.stderr[-60:])
    finally:
        if lab is not None:
            lab.terminate()
            try:
                lab.wait(timeout=10)
            except subprocess.TimeoutExpired:
                lab.kill()
        shutil.rmtree(tmp, ignore_errors=True)

    for name, ok, detail in results:
        print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    bad = sum(1 for _, ok, _ in results if not ok)
    print(f"\n{len(results) - bad}/{len(results)} checks passed "
          f"(python {sys.version.split()[0]}, {sys.platform})")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
