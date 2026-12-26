#!/usr/bin/env python3
"""
Fast exact scene timestamp finder for multi-hour Twitch or YouTube VODs.
Uses lightweight parallel Audio_Only HLS download + scipy FFT cross-correlation
(stops early on first strong match). NEVER runs Whisper on hours of full VOD audio.

Usage:
    python scripts/find_scene.py --ref <ref_short_url_or_mp4> --vod <twitch_or_yt_vod_url> [--start-sec 0] [--max-sec 14400]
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
import numpy as np
from scipy import signal


def run_ytdlp_json(url: str) -> dict:
    cmd = [sys.executable, "-m", "yt_dlp", "-J", "--no-warnings", url]
    out = subprocess.check_output(cmd, text=True, stderr=subprocess.DEVNULL)
    return json.loads(out)


def decode_audio_2khz(path: str) -> np.ndarray:
    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-i", path, "-ac", "1", "-ar", "2000", "-f", "f32le", "pipe:1",
    ]
    raw = subprocess.check_output(cmd)
    arr = np.frombuffer(raw, dtype=np.float32).copy()
    arr -= np.mean(arr) if len(arr) else 0.0
    std = np.std(arr)
    if std > 1e-6:
        arr /= std
    return arr


def download_ref_audio(ref: str, tmpdir: str) -> np.ndarray:
    if os.path.exists(ref):
        return decode_audio_2khz(ref)
    out_tpl = os.path.join(tmpdir, "ref.%(ext)s")
    subprocess.check_call(
        [
            sys.executable, "-m", "yt_dlp", "-f", "bestaudio/best",
            "-o", out_tpl, "--no-warnings", "--quiet", ref,
        ]
    )
    for fn in os.listdir(tmpdir):
        if fn.startswith("ref."):
            return decode_audio_2khz(os.path.join(tmpdir, fn))
    raise RuntimeError("Failed to download reference audio")


def parse_m3u8_segments(m3u8_url: str) -> list[tuple[float, float, str]]:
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
            seg_url = urllib.parse.urljoin(m3u8_url, line)
            segs.append((cur_t, cur_dur, seg_url))
            cur_t += cur_dur
    return segs


def pick_audio_m3u8(info: dict) -> str | None:
    fmts = info.get("formats") or []
    for f in fmts:
        fid = (f.get("format_id") or "").lower()
        url = f.get("url") or ""
        if "audio" in fid and (".m3u8" in url or "m3u8" in (f.get("protocol") or "")):
            return url
    hls = [f for f in fmts if ".m3u8" in (f.get("url") or "")]
    if hls:
        hls.sort(key=lambda x: (x.get("height") or 9999, x.get("tbr") or 99999))
        return hls[0]["url"]
    return None


def download_chunk_and_correlate(
    chunk_idx: int,
    seg_slice: list[tuple[float, float, str]],
    ref_arr: np.ndarray,
    tmpdir: str,
) -> tuple[int, float, float]:
    chunk_start = seg_slice[0][0]
    chunk_dir = os.path.join(tmpdir, f"c_{chunk_idx}")
    os.makedirs(chunk_dir, exist_ok=True)

    def dl_seg(idx_seg):
        j, (_, _, u) = idx_seg
        p = os.path.join(chunk_dir, f"{j:04d}.ts")
        urllib.request.urlretrieve(u, p)
        return p

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
        ts_files = list(ex.map(dl_seg, enumerate(seg_slice)))

    list_path = os.path.join(chunk_dir, "list.txt")
    with open(list_path, "w", encoding="utf-8") as fp:
        for p in ts_files:
            fp.write(f"file '{p.replace(chr(39), '')}'\n")

    cmd = [
        "ffmpeg", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", list_path,
        "-ac", "1", "-ar", "2000", "-f", "f32le", "pipe:1",
    ]
    raw = subprocess.check_output(cmd)
    arr = np.frombuffer(raw, dtype=np.float32).copy()
    if len(arr) <= len(ref_arr):
        return (chunk_idx, 0.0, chunk_start)

    arr -= np.mean(arr)
    sr = 2000
    sub_len = min(len(ref_arr), 8 * sr)
    sub_off = max(0, min(len(ref_arr) - sub_len, 2 * sr))
    q = ref_arr[sub_off : sub_off + sub_len]
    q = q - np.mean(q)
    q_norm = np.linalg.norm(q)
    if q_norm < 1e-6:
        return (chunk_idx, 0.0, chunk_start)

    corr = signal.correlate(arr, q, mode="valid", method="fft")
    cs = np.concatenate(([0.0], np.cumsum(arr.astype(np.float64) ** 2)))
    win_energy = np.sqrt(np.maximum(cs[sub_len:] - cs[:-sub_len], 1e-9))
    norm_corr = corr / (win_energy * q_norm)

    best_i = int(np.argmax(norm_corr))
    best_score = float(norm_corr[best_i])
    match_sec = chunk_start + (best_i - sub_off) / sr
    return (chunk_idx, best_score, max(0.0, match_sec))


def fmt_ts(sec: float) -> str:
    s = int(max(0, sec))
    return f"{s // 3600:02d}:{(s % 3600) // 60:02d}:{s % 60:02d}"


def main():
    t0 = time.time()
    ap = argparse.ArgumentParser(description="Fast audio cross-correlation scene finder")
    ap.add_argument("--ref", required=True, help="Reference Short URL or local video/audio file")
    ap.add_argument("--vod", required=True, help="Twitch or YouTube VOD URL")
    ap.add_argument("--start-sec", type=float, default=0.0, help="Start search offset in seconds")
    ap.add_argument("--max-sec", type=float, default=18000.0, help="Max search offset in seconds")
    ap.add_argument("--chunk-sec", type=float, default=900.0, help="Seconds per parallel audio chunk (default 900s = 15m)")
    ap.add_argument("--threshold", type=float, default=0.35, help="Early-exit correlation threshold")
    args = ap.parse_args()

    with tempfile.TemporaryDirectory() as tmpdir:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as ex:
            f_ref = ex.submit(download_ref_audio, args.ref, tmpdir)
            f_info = ex.submit(run_ytdlp_json, args.vod)
            ref_arr = f_ref.result()
            info = f_info.result()

        m3u8 = pick_audio_m3u8(info)
        if not m3u8:
            print(json.dumps({"error": "No HLS audio playlist found for VOD"}))
            sys.exit(1)

        segs = parse_m3u8_segments(m3u8)
        segs = [s for s in segs if args.start_sec <= s[0] <= args.max_sec]
        if not segs:
            print(json.dumps({"error": "No segments in requested range"}))
            sys.exit(1)

        chunks = []
        i = 0
        while i < len(segs):
            c_start = segs[i][0]
            j = i
            while j < len(segs) and (segs[j][0] - c_start) < args.chunk_sec:
                j += 1
            chunks.append(segs[i : min(len(segs), j + 2)])
            i = j

        best = (0.0, 0.0)
        for b in range(0, len(chunks), 3):
            batch = chunks[b : b + 3]
            with concurrent.futures.ThreadPoolExecutor(max_workers=3) as ex:
                futs = [
                    ex.submit(download_chunk_and_correlate, b + k, ch, ref_arr, tmpdir)
                    for k, ch in enumerate(batch)
                ]
                for fut in concurrent.futures.as_completed(futs):
                    _, score, match_sec = fut.result()
                    if score > best[0]:
                        best = (score, match_sec)
            if best[0] >= args.threshold:
                break

        elapsed = time.time() - t0
        result = {
            "vod_id": info.get("id"),
            "vod_title": info.get("title"),
            "match_sec": round(best[1], 2),
            "match_ts": fmt_ts(best[1]),
            "correlation": round(best[0], 4),
            "confident": best[0] >= args.threshold,
            "elapsed_sec": round(elapsed, 2),
        }
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
