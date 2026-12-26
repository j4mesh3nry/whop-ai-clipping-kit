#!/usr/bin/env python3
"""
Download and install the free open-source core fonts (Bebas Neue & Montserrat)
used by Whop AI Clipping Kit into assets/fonts/ and the user's OS font folder.
"""

import os
import platform
import shutil
import subprocess
import urllib.request
from pathlib import Path

FONTS = [
    (
        "BebasNeue-Regular.ttf",
        "Bebas Neue Regular (TrueType)",
        "https://raw.githubusercontent.com/google/fonts/main/ofl/bebasneue/BebasNeue-Regular.ttf",
    ),
    (
        "Montserrat-Black.ttf",
        "Montserrat Black (TrueType)",
        "https://raw.githubusercontent.com/JulietaUla/Montserrat/master/fonts/ttf/Montserrat-Black.ttf",
    ),
    (
        "Montserrat-ExtraBold.ttf",
        "Montserrat ExtraBold (TrueType)",
        "https://raw.githubusercontent.com/JulietaUla/Montserrat/master/fonts/ttf/Montserrat-ExtraBold.ttf",
    ),
    (
        "Montserrat-BlackItalic.ttf",
        "Montserrat Black Italic (TrueType)",
        "https://raw.githubusercontent.com/JulietaUla/Montserrat/master/fonts/ttf/Montserrat-BlackItalic.ttf",
    ),
]


def install_to_os(src: Path, reg_name: str) -> str:
    system = platform.system()
    if system == "Windows":
        local_app = Path(os.environ.get("LOCALAPPDATA", ""))
        dest_dir = local_app / "Microsoft" / "Windows" / "Fonts"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / src.name
        if not dest.exists():
            shutil.copy2(src, dest)
        try:
            import winreg  # type: ignore

            key_path = r"Software\Microsoft\Windows NT\CurrentVersion\Fonts"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE) as key:
                winreg.SetValueEx(key, reg_name, 0, winreg.REG_SZ, str(dest))
        except Exception:
            pass
        return str(dest)

    if system == "Darwin":
        dest_dir = Path.home() / "Library" / "Fonts"
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / src.name
        if not dest.exists():
            shutil.copy2(src, dest)
        return str(dest)

    dest_dir = Path.home() / ".local" / "share" / "fonts"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    if not dest.exists():
        shutil.copy2(src, dest)
    return str(dest)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    fonts_dir = root / "assets" / "fonts"
    fonts_dir.mkdir(parents=True, exist_ok=True)

    print("\n=== Installing Free Core Fonts (SIL Open Font License) ===\n")
    ok_all = True
    for filename, reg_name, url in FONTS:
        dest = fonts_dir / filename
        try:
            if not dest.exists() or dest.stat().st_size < 10_000:
                req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
                with urllib.request.urlopen(req, timeout=20) as resp:
                    dest.write_bytes(resp.read())
            os_path = install_to_os(dest, reg_name)
            print(f" [OK]   {filename:<28} -> {os_path}")
        except Exception as exc:
            ok_all = False
            print(f" [FAIL] {filename:<28} ({exc})")

    if platform.system() == "Linux" and shutil.which("fc-cache"):
        subprocess.run(["fc-cache", "-f"], check=False, capture_output=True)

    print("\nDone! Restart Concat if it was already open so the new fonts appear.")
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())
