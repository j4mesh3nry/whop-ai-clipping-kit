#!/usr/bin/env python3
"""
Instant 1080p60 VOD slicer for Twitch HLS and YouTube VODs.
For Twitch VODs, parses the 1080p60 .m3u8 directly and downloads ONLY the
exact 3-6 .ts segments covering [start - pad, end + pad] in parallel (~3-5s).
NEVER runs slow `ffmpeg -ss` on a remote multi-hour .m3u8 URL.

Usage:
    python scripts/slice_vod.py --vod <url> --start 1015 --end 1045 --out raw/clip.mp4
"""

import argparse
import concurrent.futures
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request


def parse_time(val: str) -> float:
    if ":" not in val:
        return float(val)
    parts = [float(p) for p in val.split(":")]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0]


def fmt_ts(sec: float) -> str:
    s = max(0.0, sec)
    h = int(s // 3600)
    m = int((s % 3600) // 60)
    rem = s - h * 3600 - m * 60
    return f"{h:02d}:{m:02d}:{rem:06.3f}"


def get_best_hls_url(vod_url: str) -> str | None:
    out = subprocess.check_output(
        [sys.executable, "-m", "yt_dlp", "-J", "--no-warnings", vod_url],
        text=True,
        stderr=subprocess.DEVNULL,
    )
    info = json.loads(out)
    fmts = info.get("formats") or []
    hls = [
        f
        for f in fmts
        if ".m3u8" in (f.get("url") or "")
        and (f.get("vcodec") or "none") != "none"
    ]
    if not hls:
        return None

    def score(f):
        h = f.get("height") or 0
        fps = f.get("fps") or 0
        fid = (f.get("format_id") or "").lower()
        is_1080 = 1 if h == 1080 else 0
        is_chunked = 1 if ("chunked" in fid or "1080p60" in fid) else 0
        return (is_1080, is_chunked, min(h, 1080), fps, f.get("tbr") or 0)

    hls.sort(key=score, reverse=True)
    return hls[0]["url"]


def slice_twitch_hls(vod_url: str, start: float, end: float, out_path: str, pad: float = 3.0):
    m3u8_url = get_best_hls_url(vod_url)
    if not m3u8_url:
        raise RuntimeError("No HLS video stream found")

    text = urllib.request.urlopen(m3u8_url, timeout=15).read().decode("utf-8", "ignore")
    segs = []
    cur_t = 0.0
    cur_dur = 10.0
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("#EXTINF:"):
            try:
                cur_dur = float(line.split(":")[1].split(",")[0])
            except Exception:
                cur_dur = 10.0
        elif line and not line.startswith("#"):
            segs.append((cur_t, cur_dur, urllib.parse.urljoin(m3u8_url, line)))
            cur_t += cur_dur

    req_s = max(0.0, start - pad)
    req_e = end + pad
    chosen = [s for s in segs if (s[0] + s[1]) >= req_s and s[0] <= req_e]
    if not chosen:
        raise RuntimeError(f"No segments found for range {start}-{end}")

    first_seg_start = chosen[0][0]
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)

    with tempfile.TemporaryDirectory() as tmpdir:
        def dl(idx_seg):
            i, (_, _, u) = idx_seg
            p = os.path.join(tmpdir, f"seg_{i:04d}.ts")
            urllib.request.urlretrieve(u, p)
            return p

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            paths = list(ex.map(dl, enumerate(chosen)))

        concat_list = os.path.join(tmpdir, "concat.txt")
        with open(concat_list, "w", encoding="utf-8") as fp:
            for p in paths:
                fp.write(f"file '{p}'\n")

        rel_start = max(0.0, start - first_seg_start)
        dur = max(1.0, end - start)
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "concat", "-safe", "0", "-i", concat_list,
            "-ss", f"{rel_start:.3f}", "-t", f"{dur:.3f}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            out_path,
        ]
        subprocess.check_call(cmd)
        return len(chosen)


def slice_youtube(vod_url: str, start: float, end: float, out_path: str):
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    section = f"*{fmt_ts(start)}-{fmt_ts(end)}"
    cmd = [
        sys.executable, "-m", "yt_dlp",
        "-f", "bestvideo[height<=1080][height>=720]+bestaudio/best[height<=1080]",
        "--download-sections", section,
        "--force-keyframes-at-cuts",
        "--merge-output-format", "mp4",
        "-o", out_path,
        "--no-warnings",
        vod_url,
    ]
    subprocess.check_call(cmd)


def main():
    t0 = time.time()
    ap = argparse.ArgumentParser(description="Instant Twitch HLS / YouTube VOD slicer")
    ap.add_argument("--vod", required=True, help="Twitch or YouTube VOD URL")
    ap.add_argument("--start", required=True, help="Start time (seconds or HH:MM:SS)")
    ap.add_argument("--end", required=True, help="End time (seconds or HH:MM:SS)")
    ap.add_argument("--out", required=True, help="Output .mp4 path")
    args = ap.parse_args()

    s = parse_time(args.start)
    e = parse_time(args.end)
    if "twitch.tv" in args.vod.lower():
        n_segs = slice_twitch_hls(args.vod, s, e, args.out)
        print(json.dumps({"ok": True, "mode": "twitch_hls_parallel", "segments": n_segs, "out": args.out, "elapsed_sec": round(time.time() - t0, 2)}))
    else:
        slice_youtube(args.vod, s, e, args.out)
        print(json.dumps({"ok": True, "mode": "yt_dlp_sections", "out": args.out, "elapsed_sec": round(time.time() - t0, 2)}))


if __name__ == "__main__":
    main()
