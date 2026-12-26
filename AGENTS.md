# Whop AI Clipping Workspace (`AGENTS.md`)

When working inside this workspace, load and follow the **`whop-clipping`** skill (`.agents/skills/whop-clipping/SKILL.md`) and read `MY_PROFILE.md` (if present) for the user's personal channels, handles, strict niches, platforms, Drive assets link, and style preferences.

If the user says `"continue setup"`, or if `MY_PROFILE.md` does not exist yet or the workspace tools aren't installed yet, follow `SETUP.md` automatically from wherever they left off (skipping already-completed steps).

## Workspace Folder Map
- `projects/` — Editable **Concat** project folders.
- `raw/` — Temporary downloaded VOD slices, transcripts, and working media for the current clip.
- `post/` — Ready-to-post exported `.mp4` clips (auto-registered as each new Concat project's default export folder).
- `done/` — Archive of already-posted clips.
- `scripts/` — Pre-built fast CLI utilities (**ALWAYS use these instead of writing scrapers/slicers from scratch**):
  - `scripts/scan_shorts.py` — `~12s` YouTube Shorts viral campaign scanner (`>10K` verified).
  - `scripts/find_scene.py` — Fast parallel `Audio_Only` + `scipy` audio cross-correlation VOD scene matcher.
  - `scripts/slice_vod.py` — `~4–8s` parallel Twitch `.ts` / YouTube section 1080p60 VOD slicer.
  - `scripts/pull_drive_assets.py` — Indexes any public Google Drive assets folder into `assets/catalog.json` and downloads `Most Used` SFX/Music/Transitions (plus on-demand `--search` / `--id`).
  - `scripts/install_fonts.py` — Downloads & installs free core fonts (`Bebas Neue`, `Montserrat Black/ExtraBold`).
  - `scripts/check_env.py` — Verifies Concat, MCP, FFmpeg, Python packages, fonts, and folders.
- `assets/` — Reusable clipping library:
  - `assets/music/` — Royalty-free / approved BGM tracks (`1. Most Used/` checked first).
  - `assets/sfx/` — Whooshes, pops, booms, dings, risers (`1. Most Used/` auto-preloaded into every new Concat project).
  - `assets/fonts/` — Caption & hook fonts (`Bebas Neue`, `Montserrat Black/ExtraBold`).
  - `assets/transitions/` — Optional light leaks / flash burn overlays.

## Core Rules (Always Enforce)
1. **No AI-Generated Video Slop:** Always source 100% real, official creator VODs or approved campaign footage. AI is used strictly for research, auditing, transcription, and timeline editing inside Concat.
2. **Audit Before Editing:** Always check live campaign budget, platform sub-budgets, payout rate, MVR, geo rules, required hashtags/mentions, submission deadline, and explicit bans before downloading or cutting anything.
3. **Viral-First Research (`>10K` Floor):** Before building a clip, find up to the **Top 5** highest-viewed distinct scenes on YouTube Shorts verified to belong to the **same campaign** (`>10,000` views minimum; never pad with weak clips).
4. **Ask Before Building:** Always confirm the user's BGM choice, layout, and hook direction before rendering a Concat project.
5. **Concat Hygiene & Pre-Loaded SFX:** Always pre-load the user's `assets/sfx/1. Most Used/` (or top SFX in `assets/sfx/`) + hero transitions into every new Concat project's Media bin so the user never has to re-upload common SFX; auto-register the project's export folder to `post/`; visually QA rendered preview frames; verify zero timeline warnings; and run `project_save` + `project_close` before handing off.
6. **Posting Details On Request Only:** Never spam titles/captions automatically after building a project. Only provide them when asked — returning **1 universal copy-paste caption (`≤100` chars)** + **short YouTube Description** + **YouTube Tags (`≤500` chars)**.
