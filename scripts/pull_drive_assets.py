#!/usr/bin/env python3
"""
Generic zero-dependency Google Drive clipping-assets indexer & downloader.
Works with ANY public Google Drive folder link (SFX, Music, Transitions).

Usage:
    # Index a public Google Drive folder & download Most Used SFX + Music + 4 hero Transitions:
    python scripts/pull_drive_assets.py --url "<GOOGLE_DRIVE_FOLDER_URL>" --starter

    # Search indexed assets offline later:
    python scripts/pull_drive_assets.py --search "whoosh"
    python scripts/pull_drive_assets.py --search "slowed" --category music

    # Download a specific file ID or subfolder on demand:
    python scripts/pull_drive_assets.py --id "<DRIVE_FILE_ID>"
    python scripts/pull_drive_assets.py --subfolder "2. Phonk" --all
"""

from __future__ import annotations

import argparse
import concurrent.futures
import html as html_lib
import json
import re
import sys
import urllib.request
from pathlib import Path

HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
AUDIO_EXTS = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"}
VIDEO_EXTS = {".mov", ".mp4", ".webm", ".mkv"}
SKIP_EXTS = {".prfpset", ".mogrt", ".aep", ".prproj", ".zip", ".rar"}

ROOT = Path(__file__).resolve().parent.parent
ASSETS_ROOT = ROOT / "assets"
CATALOG_PATH = ASSETS_ROOT / "catalog.json"


def safe_part(part: str) -> str:
    return "".join(c if c not in '<>:"/\\|?*' else "_" for c in part).strip()


def extract_folder_id(url_or_id: str) -> str:
    s = url_or_id.strip()
    m = re.search(r"/folders/([A-Za-z0-9_-]{10,})", s)
    if m:
        return m.group(1)
    m = re.search(r"[?&]id=([A-Za-z0-9_-]{10,})", s)
    if m:
        return m.group(1)
    if re.fullmatch(r"[A-Za-z0-9_-]{10,}", s):
        return s
    raise ValueError(f"Could not extract a Google Drive folder ID from: {url_or_id}")


def list_drive_folder(folder_id: str) -> list[tuple[str, str, str]]:
    """Return list of (kind: 'folder'|'file', id, name) for a public Drive folder."""
    url = f"https://drive.google.com/embeddedfolderview?id={folder_id}#list"
    req = urllib.request.Request(url, headers=HEADERS)
    body = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    out: list[tuple[str, str, str]] = []
    for m in re.finditer(r'id="entry-([^"]+)"(.*?)(?=id="entry-|</body>)', body, re.S):
        eid, blk = m.group(1), m.group(2)
        hm = re.search(r'href="([^"]+)"', blk)
        tm = re.search(r'class="flip-entry-title">([^<]+)<', blk)
        if hm and tm:
            kind = "folder" if "/folders/" in hm.group(1) else "file"
            name = html_lib.unescape(tm.group(1)).strip()
            out.append((kind, eid, name))
    return out


def infer_category(path_parts: list[str], filename: str) -> str | None:
    joined = "/".join(p.lower() for p in path_parts)
    ext = Path(filename).suffix.lower()
    if ext in SKIP_EXTS:
        return None
    if "preset" in joined or "font" in joined:
        return None
    if "sfx" in joined or "sound effect" in joined:
        return "sfx"
    if "music" in joined or "bgm" in joined or "song" in joined or "track" in joined:
        return "music"
    if "transition" in joined or "overlay" in joined or "leak" in joined:
        return "transitions"
    if ext in AUDIO_EXTS:
        return "sfx"
    if ext in VIDEO_EXTS:
        return "transitions"
    return None


def index_drive_tree(root_id: str, max_depth: int = 3) -> list[dict]:
    items: list[dict] = []

    def walk(fid: str, rel_parts: list[str], depth: int) -> None:
        if depth > max_depth:
            return
        try:
            entries = list_drive_folder(fid)
        except Exception as exc:
            print(f"[WARN] Could not read folder {'/'.join(rel_parts) or fid}: {exc}")
            return
        subfolders = []
        for kind, eid, name in entries:
            low = name.lower()
            if kind == "folder":
                if "preset" in low or "premiere" in low or "font" in low:
                    continue
                subfolders.append((eid, rel_parts + [name]))
            else:
                cat = infer_category(rel_parts, name)
                if not cat:
                    continue
                # Strip leading category folder name if duplicated
                sub_parts = [p for p in rel_parts if p.lower() not in {"sfx", "music", "transitions", "bgm", "sound effects"}]
                subfolder = "/".join(sub_parts)
                local_rel = f"{cat}/{subfolder}/{name}" if subfolder else f"{cat}/{name}"
                items.append(
                    {
                        "id": eid,
                        "name": name,
                        "category": cat,
                        "subfolder": subfolder,
                        "localPath": local_rel,
                    }
                )
        if subfolders and depth < max_depth:
            with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
                futs = [ex.submit(walk, sid, sparts, depth + 1) for sid, sparts in subfolders]
                for f in futs:
                    f.result()

    walk(root_id, [], 0)
    return items


def target_path_for(item: dict) -> Path:
    parts = [safe_part(p) for p in item["localPath"].split("/") if p]
    return ASSETS_ROOT.joinpath(*parts)


def download_item(item: dict, force: bool = False) -> tuple[bool, str]:
    out_path = target_path_for(item)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists() and out_path.stat().st_size > 1024 and not force:
        return True, f"[SKIP] {out_path.relative_to(ASSETS_ROOT)}"

    url = f"https://drive.usercontent.google.com/download?id={item['id']}&export=download&confirm=t"
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        data = urllib.request.urlopen(req, timeout=60).read()
        if len(data) < 512 or data[:15].lstrip().lower().startswith((b"<!doctype", b"<html")):
            return False, f"[FAIL] {item['name']} (Drive returned HTML/quota page)"
        out_path.write_bytes(data)
        return True, f"[OK]   {out_path.relative_to(ASSETS_ROOT)} ({len(data):,} bytes)"
    except Exception as exc:
        return False, f"[FAIL] {item['name']} ({exc})"


def pick_starter_items(items: list[dict]) -> list[dict]:
    chosen: list[dict] = []

    for cat, limit in [("sfx", 25), ("music", 32)]:
        cat_items = [x for x in items if x["category"] == cat]
        most_used = [x for x in cat_items if "most used" in x.get("subfolder", "").lower()]
        chosen.extend(most_used if most_used else cat_items[:limit])

    trans = [x for x in items if x["category"] == "transitions"]
    hero_kw = ("flash cut", "flash burn", "burn + dust", "dual prism")
    heroes = [x for x in trans if any(k in x["name"].lower() for k in hero_kw)]
    chosen.extend(heroes[:4] if heroes else trans[:4])

    # Deduplicate by id
    seen = set()
    uniq = []
    for it in chosen:
        if it["id"] not in seen:
            seen.add(it["id"])
            uniq.append(it)
    return uniq


def main() -> int:
    ap = argparse.ArgumentParser(description="Index and pull clipping assets from any public Google Drive folder")
    ap.add_argument("--url", help="Public Google Drive folder URL (indexes into assets/catalog.json)")
    ap.add_argument("--starter", action="store_true", help="Download Most Used SFX + Music + 4 hero Transitions")
    ap.add_argument("--search", help="Search local assets/catalog.json offline by keyword")
    ap.add_argument("--category", choices=["sfx", "music", "transitions"], help="Filter by category")
    ap.add_argument("--subfolder", help="Filter by subfolder name (case-insensitive substring)")
    ap.add_argument("--id", help="Download a single asset by Google Drive file ID from catalog.json")
    ap.add_argument("--all", action="store_true", help="Download all items matching --category / --subfolder / --search")
    ap.add_argument("--force", action="store_true", help="Re-download existing files")
    args = ap.parse_args()

    items: list[dict] = []
    if args.url:
        fid = extract_folder_id(args.url)
        print(f"Indexing public Google Drive folder ({fid})...")
        items = index_drive_tree(fid)
        ASSETS_ROOT.mkdir(parents=True, exist_ok=True)
        CATALOG_PATH.write_text(
            json.dumps({"source_url": args.url, "folder_id": fid, "count": len(items), "items": items}, indent=2),
            encoding="utf-8",
        )
        by_cat = {c: sum(1 for x in items if x["category"] == c) for c in ("sfx", "music", "transitions")}
        print(f"Indexed {len(items)} assets -> {CATALOG_PATH} (SFX: {by_cat['sfx']}, Music: {by_cat['music']}, Transitions: {by_cat['transitions']})")
    elif CATALOG_PATH.exists():
        items = json.loads(CATALOG_PATH.read_text(encoding="utf-8")).get("items", [])
    else:
        print("No assets/catalog.json yet. Run with --url <GOOGLE_DRIVE_FOLDER_URL> --starter first.")
        return 1

    if args.starter:
        batch = pick_starter_items(items)
        print(f"\nDownloading starter pack ({len(batch)} items: Most Used SFX, Most Used Music, hero Transitions)...")
        ok_n = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            for ok, msg in ex.map(lambda it: download_item(it, force=args.force), batch):
                print(" ", msg)
                if ok:
                    ok_n += 1
        print(f"\nStarter pack ready: {ok_n}/{len(batch)} files available locally.")
        return 0

    if args.id:
        matches = [x for x in items if x["id"] == args.id]
        if not matches:
            print(f"ID {args.id} not found in catalog.json.")
            return 1
        ok, msg = download_item(matches[0], force=args.force)
        print(msg)
        return 0 if ok else 1

    filtered = items
    if args.category:
        filtered = [x for x in filtered if x["category"] == args.category]
    if args.subfolder:
        sub = args.subfolder.lower()
        filtered = [x for x in filtered if sub in x.get("subfolder", "").lower()]
    if args.search:
        q = args.search.lower()
        filtered = [x for x in filtered if q in x["name"].lower() or q in x.get("subfolder", "").lower()]

    if args.all:
        print(f"Downloading {len(filtered)} matching items...")
        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
            for _, msg in ex.map(lambda it: download_item(it, force=args.force), filtered):
                print(" ", msg)
        return 0

    print(f"Found {len(filtered)} matching asset(s):")
    for it in filtered[:40]:
        local = "LOCAL" if target_path_for(it).exists() else "DRIVE"
        print(f"  [{local:5s}] {it['category']:11s} | {it['id']} | {it['localPath']}")
    if len(filtered) > 40:
        print(f"  ... and {len(filtered) - 40} more (narrow with --search or --category)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
