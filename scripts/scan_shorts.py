#!/usr/bin/env python3
"""
Fast YouTube Shorts viral scanner for Whop / Content Rewards campaigns.
Uses direct ytInitialData + concurrent ytInitialPlayerResponse verification.
Finishes in ~8-15 seconds (never runs slow yt-dlp across hundreds of Shorts).

Usage:
    python scripts/scan_shorts.py "#GirliesCup" "Girlies Cup Clix" "Girlies Cup Fortnite"
    python scripts/scan_shorts.py --min-views 10000 --tag "#GirliesCup" "Girlies Cup" "Girlies Cup Clix"
"""

import argparse
import concurrent.futures
import json
import re
import sys
import time
import urllib.parse
import urllib.request

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}


def parse_views(txt: str) -> int:
    if not txt:
        return 0
    m = re.search(
        r"(\d+(?:[.,]\d+)?)\s*(thousand|million|billion|[KMB])?\s+views?",
        txt,
        re.I,
    )
    if not m:
        return 0
    raw_num = m.group(1)
    unit = (m.group(2) or "").lower()
    if "," in raw_num and not unit:
        raw_num = raw_num.replace(",", "")
    else:
        raw_num = raw_num.replace(",", ".")
    try:
        val = float(raw_num)
    except ValueError:
        return 0
    mult = {
        "": 1,
        "k": 1_000,
        "thousand": 1_000,
        "m": 1_000_000,
        "million": 1_000_000,
        "b": 1_000_000_000,
        "billion": 1_000_000_000,
    }.get(unit, 1)
    return int(val * mult)


def walk_shorts(obj, found: dict):
    if isinstance(obj, dict):
        if "shortsLockupViewModel" in obj:
            vm = obj["shortsLockupViewModel"]
            try:
                vid = vm["onTap"]["innertubeCommand"]["reelWatchEndpoint"]["videoId"]
            except Exception:
                vid = None
            title = ""
            vtxt = ""
            try:
                title = vm["overlayMetadata"]["primaryText"]["content"]
            except Exception:
                pass
            try:
                vtxt = vm["overlayMetadata"]["secondaryText"]["content"]
            except Exception:
                pass
            acc = vm.get("accessibilityText", "")
            v = parse_views(vtxt) or parse_views(acc)
            if not title and acc:
                title = acc.split(",")[0]
            if vid and len(vid) == 11:
                if vid not in found or v > found[vid]["views"]:
                    found[vid] = {"id": vid, "title": title, "views": v}
        elif "reelItemRenderer" in obj:
            r = obj["reelItemRenderer"]
            vid = r.get("videoId")
            title = r.get("headline", {}).get("simpleText", "")
            vtxt = r.get("viewCountText", {}).get("simpleText", "")
            v = parse_views(vtxt)
            if vid and len(vid) == 11:
                if vid not in found or v > found[vid]["views"]:
                    found[vid] = {"id": vid, "title": title, "views": v}
        for val in obj.values():
            walk_shorts(val, found)
    elif isinstance(obj, list):
        for item in obj:
            walk_shorts(item, found)


def fetch_page_shorts(url: str) -> dict:
    local = {}
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        html = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore")
        m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});\s*</script>", html, re.S)
        if not m:
            m = re.search(r'window\["ytInitialData"\]\s*=\s*(\{.*?\});', html, re.S)
        if m:
            walk_shorts(json.loads(m.group(1)), local)
    except Exception:
        pass
    return local


def verify_short(vid: str, required_tag: str = "") -> dict | None:
    try:
        req = urllib.request.Request(
            f"https://www.youtube.com/watch?v={vid}", headers=HEADERS
        )
        html = urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore")
        m = re.search(
            r"var ytInitialPlayerResponse\s*=\s*(\{.*?\});\s*(?:var|</script>)",
            html,
            re.S,
        )
        if not m:
            return None
        pr = json.loads(m.group(1))
        vd = pr.get("videoDetails", {})
        mf = pr.get("microformat", {}).get("playerMicroformatRenderer", {})
        title = vd.get("title", "")
        desc = vd.get("shortDescription", "")
        views = int(vd.get("viewCount", 0) or 0)
        dur = int(vd.get("lengthSeconds", 0) or 0)
        author = vd.get("author", "")
        pub = (mf.get("publishDate") or mf.get("uploadDate") or "")[:10]
        blob = (title + " " + desc).lower()
        tag_ok = True
        if required_tag:
            tag_ok = required_tag.lower() in blob
        return {
            "id": vid,
            "url": f"https://www.youtube.com/shorts/{vid}",
            "views": views,
            "duration": dur,
            "published": pub,
            "channel": author,
            "tag_match": tag_ok,
            "title": title,
        }
    except Exception:
        return None


def main():
    t0 = time.time()
    ap = argparse.ArgumentParser(description="Fast YouTube Shorts viral campaign scanner")
    ap.add_argument("queries", nargs="+", help="Hashtag (e.g. #GirliesCup) and/or search queries")
    ap.add_argument("--tag", default="", help="Required hashtag/keyword to verify in title or description")
    ap.add_argument("--min-views", type=int, default=10000, help="Minimum view floor (default: 10000)")
    ap.add_argument("--limit", type=int, default=25, help="Max top candidates to verify (default: 25)")
    ap.add_argument("--json", action="store_true", help="Output JSON instead of table")
    args = ap.parse_args()

    urls = []
    req_tag = args.tag
    for q in args.queries:
        q = q.strip()
        if not q:
            continue
        if q.startswith("#"):
            clean_tag = q.lstrip("#").lower()
            if not req_tag:
                req_tag = "#" + clean_tag
            urls.append(f"https://www.youtube.com/hashtag/{urllib.parse.quote(clean_tag)}/shorts")
            urls.append(f"https://www.youtube.com/results?search_query={urllib.parse.quote(q)}")
        elif q.startswith("http://") or q.startswith("https://"):
            urls.append(q)
        else:
            urls.append(f"https://www.youtube.com/results?search_query={urllib.parse.quote(q + ' shorts')}")

    urls = list(dict.fromkeys(urls))

    found = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, max(1, len(urls)))) as ex:
        for res in ex.map(fetch_page_shorts, urls):
            for vid, item in res.items():
                if vid not in found or item["views"] > found[vid]["views"]:
                    found[vid] = item

    pre_floor = max(1, int(args.min_views * 0.85))
    cands = [x for x in found.values() if x["views"] >= pre_floor]
    cands.sort(key=lambda x: x["views"], reverse=True)
    cands = cands[: args.limit]

    verified = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(verify_short, c["id"], req_tag) for c in cands]
        for fut in concurrent.futures.as_completed(futs):
            r = fut.result()
            if r and r["views"] > args.min_views and r["duration"] <= 185:
                verified.append(r)

    verified.sort(key=lambda x: x["views"], reverse=True)
    elapsed = time.time() - t0

    if args.json:
        print(json.dumps({"elapsed_sec": round(elapsed, 2), "total_scanned": len(found), "results": verified}, indent=2))
        return

    print(f"Scanned {len(found)} unique Shorts in {elapsed:.1f}s | Verified > {args.min_views:,} views: {len(verified)}")
    print("-" * 115)
    for idx, v in enumerate(verified, 1):
        tag_flag = "TAG_OK" if v["tag_match"] else "NO_TAG"
        print(
            f"{idx:2d}. {v['views']:>9,} | {v['duration']:>3}s | {v['published']:<10} | "
            f"{tag_flag:<6} | {v['channel'][:20]:<20} | {v['url']} | {v['title']}"
        )


if __name__ == "__main__":
    main()
