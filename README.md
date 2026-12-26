# Whop AI Clipping Kit 🎬⚡

> **Free, open-source AI clipping starter kit for Whop & Content Rewards.**  
> Zero paid editing apps. Zero paid courses. Works for **any niche** (Gaming, Podcasts, Roblox, IRL, Sports, Anime, Music, Finance, and more).

Turn your AI coding agent (**Google Antigravity**, **Claude Code**, or **OpenAI Codex**) into your personal **campaign auditor, viral researcher, and video editor** — powered by **[Concat](https://github.com/jub0t/Concat)** (100% free, local, open-source GPU video editor with native MCP support).

---

## ⚠️ Read This First (Important!)

- **We do NOT generate AI slop or fake videos.** Most Whop / Content Rewards campaigns (like Reach) strictly ban AI-generated footage or fake voices.
- In this workflow, **AI is only your research assistant and video editor** — cutting **100% real, official creator VODs and approved campaign footage** into clean, high-retention vertical clips inside a real timeline editor (**Concat**) that you can inspect, tweak, and export yourself.
- **You are the Creative Director.** AI handles the heavy lifting (auditing rules, scanning viral references, slicing VODs, transcribing exact word timestamps, laying out tracks/captions/SFX); you pick the clip, approve the vibe, and post.

---

## 🚀 1-Prompt Quickstart (Zero Tech Experience Needed)

Open **[Google Antigravity](https://antigravity.google/)** *(or Claude Code / OpenAI Codex)* and paste this **single prompt** — no matter where you're starting from:

```text
Set up my Whop clipping workspace using https://github.com/jhenshxn/whop-ai-clipping-kit
```

**Then just follow whatever your AI tells you next.**

Your AI agent will automatically read [`SETUP.md`](./SETUP.md), detect where you're starting from, create/check your local clipping folder (off OneDrive), install all free open-source tools (**Concat + MCP**, `yt-dlp`, `FFmpeg`, `faster-whisper`, `scipy`, `pillow`) and core fonts (**Bebas Neue** + **Montserrat Black**), guide you through any quick click (like running the Concat installer or turning on automation), and ask 4 quick questions to personalize `MY_PROFILE.md` — including an optional **Google Drive assets folder link** to auto-download your `Most Used` SFX & Music so they’re always pre-loaded inside Concat.

---

## 🧠 What the Workflow Does (5-Step Loop)

1. **Campaign Audit First** — Drop any Whop / Content Rewards campaign link. Your AI checks live remaining budget, platform sub-budgets, payout rate (CPM), minimum views (MVR), geo rules, required hashtags, submission deadlines, and disqualification traps *before* you waste time editing.
2. **Viral-First Research (`10K+` Floor)** — Runs `scripts/scan_shorts.py` (`~12s`) to surface up to the **Top 5 distinct viral scenes** verified to belong to the **same campaign**, ranked strictly by highest views first (never weak `<10K` filler).
3. **Pre-Edit Check-In** — Asks for your preferred BGM, layout, and 2-line hook before touching the timeline.
4. **Native Timeline Edit in Concat + Visual QA** — Finds the exact moment in multi-hour VODs (`scripts/find_scene.py`), slices 1080p60 (`scripts/slice_vod.py`), transcribes word-level vocal onsets, frames it cleanly (no logos/clutter), pre-loads your `Most Used` SFX into Concat’s Media bin, adds a steady 2-line psychological hook, 1-word-per-beat animated captions, SFX, and BGM inside an editable **Concat** project so you can review, tweak, and export straight to `post/`.
5. **Posting Details on Request** — When you ask for `posting details`, gives you 1 universal copy-paste caption (`≤100` chars), a short YouTube Description, and ready-to-paste YouTube Tags — plus a reminder to submit within the campaign's deadline.

---

## 🛠️ 100% Free Open-Source Stack Used

| Tool | Purpose | Cost |
| :--- | :--- | :---: |
| **[Concat](https://github.com/jub0t/Concat)** | Local open-source GPU video editor with built-in MCP server | **$0** |
| **[yt-dlp](https://github.com/yt-dlp/yt-dlp)** | Download official VOD slices & research viral Shorts | **$0** |
| **[FFmpeg](https://ffmpeg.org/)** | High-speed 60fps video prep, audio loudness (`-14 LUFS`), background blur | **$0** |
| **[faster-whisper](https://github.com/SYSTRAN/faster-whisper)** | Local word-level speech timestamps for frame-accurate 1-word captions | **$0** |
| **Bebas Neue & Montserrat** | Free open-source fonts auto-installed by `scripts/install_fonts.py` | **$0** |

> **Bring Your Own Google Drive Assets Pack (Optional):** During onboarding, you can paste **any** public Google Drive folder link containing SFX/Music/Transitions (or say `none`). `scripts/pull_drive_assets.py` indexes the folder locally (`assets/catalog.json`, gitignored) and downloads your `Most Used` SFX & Music so every new Concat project opens with your core SFX pre-loaded in the Media bin.

---

## 💬 Example Daily Prompts Once Set Up

- **Start a campaign:**
  > `Audit this campaign and find the top 5 viral Shorts: [paste Content Rewards / Whop URL]`
- **Copy a proven editing style:**
  > `Find this exact moment in the campaign VOD and use a similar layout/pacing to this Short: [paste YouTube Short URL]`
- **Check stats & plan your next post:**
  > `Check how my last posts performed on YouTube Studio and Content Rewards, and tell me what we should clip next`
- **Get captions & tags after reviewing in Concat:**
  > `posting details`

---

## 📁 Workspace Structure

```text
whopclipping/
├── AGENTS.md                        # Auto-loaded workspace rules for your AI agent
├── SETUP.md                         # Guided, resumable 1-prompt installer instructions
├── MY_PROFILE.md                    # Your personal channels, niche & Drive link (gitignored)
├── profile.template.md              # Blank template used during onboarding
├── .agents/
│   └── skills/
│       └── whop-clipping/
│           └── SKILL.md             # Universal, niche-neutral clipping workflow skill
├── scripts/
│   ├── check_env.py                 # Verifies Concat, MCP, FFmpeg, Python pkgs, fonts & folders
│   ├── install_fonts.py             # Auto-downloads & installs Bebas Neue + Montserrat (free OFL)
│   ├── pull_drive_assets.py         # Indexes any public Drive pack & pulls Most Used SFX/Music
│   ├── scan_shorts.py               # ~12s YouTube Shorts viral campaign scanner (>10K floor)
│   ├── find_scene.py                # Fast parallel audio cross-correlation VOD scene matcher
│   └── slice_vod.py                 # ~4-8s parallel 1080p60 Twitch/YouTube VOD slicer
├── assets/
│   ├── music/                       # Your BGM tracks (auto-filled from Drive pack or manual drop)
│   ├── sfx/                         # Your SFX (1. Most Used/ auto-preloaded into Concat!)
│   ├── fonts/                       # Auto-populated with Bebas Neue + Montserrat Black/ExtraBold
│   └── transitions/                 # Optional light leaks / flash cuts
├── projects/                        # Editable Concat project folders
├── raw/                             # Temporary VOD slices & transcripts
├── post/                            # Exported .mp4 clips ready to upload
└── done/                            # Archive of already-posted clips
```

---

## 📜 Credits & License

- Built for beginners who want to learn AI-assisted clipping without paying for overpriced courses or subscription editors.
- Video editing powered by the open-source **[Concat](https://github.com/jub0t/Concat)** project.
- Starter kit templates, scripts & skill released under the **MIT License**.
