#!/usr/bin/env python3
"""Fetch an X post via fxtwitter, download its media, sample video frames, and OCR them.

Stdlib only. ffmpeg must be on PATH for video. On Windows, pass --ocr to run the
bundled windows_ocr.ps1 on every sampled frame.
"""
import argparse
import json
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

STATUS_RE = re.compile(r"/status/(\d+)")


def status_id(raw):
    m = STATUS_RE.search(raw)
    if m:
        return m.group(1)
    if raw.strip().isdigit():
        return raw.strip()
    raise SystemExit("Need a status URL or numeric status id")


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def download(url, dest):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=240) as r, open(dest, "wb") as f:
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("post", help="status URL or numeric status id")
    ap.add_argument("--out", required=True, help="output directory (native path)")
    ap.add_argument("--fps", default="2/3", help="ffmpeg fps filter (default 2/3)")
    ap.add_argument("--scale", type=int, default=360, help="frame width (default 360)")
    ap.add_argument("--max-frames", type=int, default=0, help="cap sampled frames, 0 = all")
    ap.add_argument("--ocr", action="store_true", help="run Windows OCR on sampled frames")
    ap.add_argument("--no-video", action="store_true", help="skip video download and sampling")
    a = ap.parse_args()

    sid = status_id(a.post)
    data = fetch_json(f"https://api.fxtwitter.com/status/{sid}")
    tw = data.get("tweet") or {}
    if str(tw.get("id")) != sid:
        raise SystemExit(f"mirror id mismatch: requested {sid}, got {tw.get('id')}")

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "post.json").write_text(
        json.dumps(tw, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (out / "post.txt").write_text(tw.get("text", ""), encoding="utf-8")

    media = tw.get("media") or {}
    photos = []
    for item in media.get("all", []):
        if item.get("type") == "photo" and item.get("url"):
            photos.append(item["url"].split("?")[0] + "?name=orig")
    card = tw.get("card") or {}
    card_img = (card.get("image") or {}).get("url")
    if card_img:
        photos.append(card_img)

    videos = media.get("videos") or []
    for i, u in enumerate(photos, 1):
        try:
            download(u, out / f"photo_{i}.jpg")
        except Exception as exc:
            print(f"photo {i} failed: {exc}", file=sys.stderr)

    frames = []
    if videos and not a.no_video:
        vurl = videos[0].get("url")
        if vurl:
            mp4 = out / "video.mp4"
            download(vurl, mp4)
            fdir = out / "frames"
            fdir.mkdir(exist_ok=True)
            cmd = [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(mp4),
                "-vf", f"fps={a.fps},scale={a.scale}:-1", "-q:v", "2",
            ]
            if a.max_frames:
                cmd += ["-frames:v", str(a.max_frames)]
            cmd += [str(fdir / "f_%03d.png")]
            rr = run(cmd)
            if rr.returncode:
                print(f"ffmpeg failed: {rr.stderr[-500:]}", file=sys.stderr)
            frames = sorted(fdir.glob("f_*.png"))

    ocr_lines = []
    if a.ocr and frames:
        if sys.platform != "win32":
            print("OCR fallback is Windows-only", file=sys.stderr)
        else:
            ps = Path(__file__).resolve().parent / "windows_ocr.ps1"
            seen = set()
            for f in frames:
                rr = run([
                    "powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                    "-File", str(ps), "-Path", str(f),
                ])
                for line in rr.stdout.splitlines():
                    m = re.search(r":: (.*?) :: \[", line)
                    if m and len(m.group(1).strip()) > 3:
                        text = re.sub(r"\s+", " ", m.group(1)).strip()
                        if text not in seen:
                            seen.add(text)
                            ocr_lines.append(text)
            (out / "ocr.txt").write_text("\n".join(ocr_lines), encoding="utf-8")

    info = {
        "id": sid,
        "author": (tw.get("author") or {}).get("screen_name"),
        "created_at": tw.get("created_at"),
        "text_chars": len(tw.get("text", "")),
        "photos": len(photos),
        "videos": len(videos),
        "frames": len(frames),
        "ocr_unique_lines": len(ocr_lines),
        "output": str(out),
    }
    (out / "summary.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info, indent=2))


if __name__ == "__main__":
    main()
