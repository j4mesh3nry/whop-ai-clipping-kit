#!/usr/bin/env python3
"""Environment checker for Whop AI Clipping Kit."""

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def check_cmd(name: str, args: list[str]) -> tuple[bool, str]:
    exe = shutil.which(name)
    if not exe:
        return False, "Not found in PATH"
    try:
        r = subprocess.run([exe] + args, capture_output=True, text=True, timeout=10)
        line = (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr).strip() else "OK"
        return r.returncode == 0, f"{exe} ({line[:60]})"
    except Exception as exc:
        return False, f"Error running {name}: {exc}"


def check_python_pkg(pkg: str, import_name: str | None = None) -> tuple[bool, str]:
    mod = import_name or pkg.replace("-", "_")
    try:
        __import__(mod)
        return True, "Installed"
    except ImportError:
        return False, f"Missing (run: python -m pip install {pkg})"


def find_concat() -> tuple[bool, str]:
    exe = shutil.which("concat")
    if exe:
        return True, exe
    system = platform.system()
    candidates: list[Path] = []
    if system == "Windows":
        local_app = Path(os.environ.get("LOCALAPPDATA", ""))
        prog_files = Path(os.environ.get("ProgramFiles", r"C:\Program Files"))
        candidates = [
            local_app / "Programs" / "Concat" / "concat.exe",
            prog_files / "Concat" / "concat.exe",
            local_app / "Concat" / "concat.exe",
        ]
    elif system == "Darwin":
        candidates = [Path("/Applications/Concat.app/Contents/MacOS/concat")]
    else:
        candidates = [Path.home() / ".local" / "bin" / "concat", Path("/usr/local/bin/concat")]
    for c in candidates:
        if c.exists():
            return True, str(c)
    return False, "Not installed (get latest release from https://github.com/jub0t/Concat/releases)"


def check_mcp_config() -> tuple[bool, str]:
    home = Path.home()
    candidates = [
        home / ".gemini" / "config" / "mcp_config.json",
        home / ".codex" / "config.toml",
        home / ".claude.json",
    ]
    found = []
    for p in candidates:
        if p.exists():
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
                if "concat" in text.lower():
                    found.append(str(p))
            except Exception:
                pass
    if found:
        return True, f"Configured in {', '.join(found)}"
    return False, "Concat MCP not detected yet (see SETUP.md Step 3)"


def check_fonts(root: Path) -> tuple[bool, str]:
    fonts_dir = root / "assets" / "fonts"
    needed = ["BebasNeue-Regular.ttf", "Montserrat-Black.ttf"]
    missing = [f for f in needed if not (fonts_dir / f).exists()]
    if not missing:
        return True, f"Core fonts ready in {fonts_dir}"
    return False, f"Missing {', '.join(missing)} (run: python scripts/install_fonts.py)"


def count_media(folder: Path) -> int:
    if not folder.exists():
        return 0
    exts = {".mp3", ".wav", ".m4a", ".ogg", ".flac", ".mp4", ".mov"}
    return sum(1 for p in folder.rglob("*") if p.is_file() and p.suffix.lower() in exts)


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    print("\n=== Whop AI Clipping Kit — Environment Check ===\n")

    checks: list[tuple[str, bool, str, bool]] = [
        ("Python", sys.version_info >= (3, 10), f"{sys.version.split()[0]} ({sys.executable})", True),
        ("FFmpeg", *check_cmd("ffmpeg", ["-version"]), True),
        ("yt-dlp", *check_python_pkg("yt-dlp", "yt_dlp"), True),
        ("faster-whisper", *check_python_pkg("faster-whisper", "faster_whisper"), True),
        ("numpy", *check_python_pkg("numpy", "numpy"), True),
        ("scipy", *check_python_pkg("scipy", "scipy"), True),
        ("pillow", *check_python_pkg("pillow", "PIL"), True),
        ("Concat Editor", *find_concat(), True),
        ("Concat MCP", *check_mcp_config(), True),
        (
            "Universal Skill",
            (root / ".agents" / "skills" / "whop-clipping" / "SKILL.md").exists(),
            str(root / ".agents" / "skills" / "whop-clipping" / "SKILL.md"),
            True,
        ),
        ("Core Fonts", *check_fonts(root), True),
        (
            "Personal Profile",
            (root / "MY_PROFILE.md").exists(),
            "MY_PROFILE.md ready" if (root / "MY_PROFILE.md").exists() else "Pending onboarding (SETUP.md Step 6)",
            False,
        ),
    ]

    required_dirs = ["projects", "raw", "post", "done", "assets/music", "assets/sfx", "assets/fonts", "assets/transitions"]
    missing_dirs = [d for d in required_dirs if not (root / d).exists()]
    checks.append(
        (
            "Workspace Folders",
            len(missing_dirs) == 0,
            "All folders ready" if not missing_dirs else f"Missing: {', '.join(missing_dirs)}",
            True,
        )
    )

    sfx_n = count_media(root / "assets" / "sfx")
    bgm_n = count_media(root / "assets" / "music")
    checks.append(
        (
            "Local SFX / BGM",
            (sfx_n + bgm_n) > 0,
            f"{sfx_n} SFX, {bgm_n} BGM tracks" if (sfx_n + bgm_n) > 0 else "Empty (drop your own free SFX/BGM into assets/sfx & assets/music anytime)",
            False,
        )
    )

    all_ok = True
    for label, ok, detail, required in checks:
        icon = "[OK]  " if ok else ("[MISS]" if required else "[INFO]")
        print(f" {icon} {label:<18} {detail}")
        if not ok and required:
            all_ok = False

    print("\nStatus:", "READY TO CLIP!" if all_ok else "Some required items need setup (see SETUP.md).")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
