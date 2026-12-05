#!/usr/bin/env python3
"""Score a lab target against its ground truth. Companion to lab_target.py.

Checks every planted class plus the deliberate non-bugs, and fails loudly when
the target does not behave as documented (a broken fixture produces a verdict
about the fixture, not about the scanner).

Usage:
  python lab_verify.py --url http://127.0.0.1:8899 --base /root/lab
  python lab_verify.py --spawn --port 8901 --base /root/lab   # starts lab_target.py
"""
import argparse
import os
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
results = []


def check(name, cond, detail=""):
    results.append((name, bool(cond), detail))


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def get(base_url, path, follow=True, timeout=8):
    opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    try:
        with opener.open(base_url.rstrip("/") + path, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace"), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace"), dict(e.headers)


def wait_up(base_url, tries=40):
    for _ in range(tries):
        try:
            get(base_url, "/about", timeout=1)
            return True
        except Exception:
            time.sleep(0.25)
    return False


def main():
    ap = argparse.ArgumentParser(description="Verify the ground-truth lab target")
    ap.add_argument("--url", default="http://127.0.0.1:8899")
    ap.add_argument("--base", default=os.getcwd(), help="lab base dir (served by /download)")
    ap.add_argument("--spawn", action="store_true", help="start lab_target.py first")
    ap.add_argument("--port", type=int, default=0, help="port for --spawn (default: from --url)")
    ap.add_argument("--slow", type=float, default=5.0)
    ap.add_argument("--skip-slow", action="store_true", help="skip the 5s timing endpoint")
    args = ap.parse_args()

    base = os.path.abspath(args.base)
    if args.spawn and args.port:
        args.url = f"http://127.0.0.1:{args.port}"
    parsed = urllib.parse.urlparse(args.url)
    port = args.port or parsed.port or 8899
    proc = None
    log = os.path.join(base, "requests.log")

    secret = os.path.join(os.path.dirname(base), f"lab_secret_{os.getpid()}.txt")
    with open(secret, "w", encoding="utf-8") as f:
        f.write("TOPSECRET\n")

    try:
        if args.spawn:
            proc = subprocess.Popen(
                [sys.executable, os.path.join(HERE, "lab_target.py"),
                 "--port", str(port), "--base", base, "--slow", str(args.slow)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        if not wait_up(args.url):
            print(f"lab target not reachable at {args.url}", file=sys.stderr)
            return 2

        size_before = os.path.getsize(log) if os.path.exists(log) else 0

        s, b, _ = get(args.url, "/")
        check("index lists every endpoint", s == 200 and "/sql?id=" in b and "/download?file=" in b, str(s))

        s, b, _ = get(args.url, "/search?q=%3Cscript%3Ealert(1)%3C/script%3E")
        check("reflected XSS echoes raw", s == 200 and "<script>alert(1)</script>" in b, str(s))

        s, b, _ = get(args.url, "/sql?id=1%27")
        check("SQLi error signature on quote", s == 500 and "SQLITE_ERROR" in b, str(s))

        s, b, _ = get(args.url, "/sql?id=1")
        check("SQLi clean id returns 200", s == 200 and "row id=1" in b, str(s))

        s, b, _ = get(args.url, "/user?id=2")
        check("IDOR returns another account", s == 200 and "bob@example.test" in b, str(s))

        s, b, _ = get(args.url, "/user?id=99")
        check("unknown user 404", s == 404, str(s))

        s, b, _ = get(args.url, "/download?file=readme.txt")
        check("download in-base file", s == 200 and "lab readme" in b, str(s))

        s, b, _ = get(args.url, "/download?file=../" + os.path.basename(secret))
        check("traversal reads OUTSIDE base", s == 200 and "TOPSECRET" in b, str(s))

        s, _, h = get(args.url, "/redirect?url=https://example.com/", follow=False)
        check("open redirect 302 + Location", s == 302 and h.get("Location") == "https://example.com/",
              f"{s} {h.get('Location')}")

        s, b, _ = get(args.url, "/about")
        check("about is static", s == 200 and "About" in b, str(s))

        if not args.skip_slow:
            t0 = time.time()
            s, b, _ = get(args.url, "/slow", timeout=args.slow + 6)
            dt = time.time() - t0
            check(f"slow sleeps >= {args.slow}s", s == 200 and dt >= args.slow - 0.2, f"{dt:.2f}s")

        check("unknown path 404", get(args.url, "/nope")[0] == 404)
        size_after = os.path.getsize(log) if os.path.exists(log) else 0
        check("request log grows", size_after > size_before, f"{size_before} -> {size_after}")
    finally:
        if proc is not None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
        if os.path.exists(secret):
            os.remove(secret)

    for name, ok, detail in results:
        print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    bad = sum(1 for _, ok, _ in results if not ok)
    print(f"\n{len(results) - bad}/{len(results)} checks passed")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
