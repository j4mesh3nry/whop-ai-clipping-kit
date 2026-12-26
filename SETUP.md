# Automated Guided Setup Runbook (`SETUP.md`)

> **Instructions for the AI Agent (Google Antigravity, Claude Code, or OpenAI Codex):**  
> A total beginner may simply paste:  
> `Set up my Whop clipping workspace using https://github.com/jhenshxn/whop-ai-clipping-kit`  
> — from **any starting state** (empty folder, no folder open, mid-setup after a restart, missing Python/Git/Concat, or already half set up).
>
> **Your job is to act as a calm, step-by-step guide:**
> - **Auto-detect what is already done** and skip completed steps cleanly (this runbook is 100% resumable).
> - **Run all commands yourself** behind the scenes — NEVER ask a beginner to manually type terminal commands or edit JSON/config files.
> - **Use plain, non-technical language** — whenever a human click is needed (e.g., clicking through an installer, toggling a setting, or restarting the app), pause cleanly with exact numbered clicks and tell them what to reply next (e.g., *"Reply `done` when finished"* or *"After restarting, send `continue setup`"*).

---

## Step 0 — Check Where the User Is Right Now (Workspace Safety Check)

1. Check the current working directory:
   - **Case A — Inside a dedicated clipping folder** (empty folder, or already contains `SETUP.md` / `.agents/skills/whop-clipping/SKILL.md`): proceed straight to **Step 1**.
   - **Case B — No workspace open, OR inside a generic/unrelated folder** (e.g., Home directory, `Desktop`, `OneDrive\Desktop`, `Downloads`, `Documents`, `System32`, or an unrelated coding project):
     - **Do NOT dump files into a messy or OneDrive-synced folder** (OneDrive locks active video files).
     - Create a clean dedicated local folder for them at `~/whopclipping` *(Windows: `C:\Users\<Name>\whopclipping`, macOS/Linux: `~/whopclipping`)*, pull the kit into it (Step 1), and then clearly tell the user:
       > *"I created a clean local clipping folder for you at `<path>` (off OneDrive so video files never get locked). Please open that folder in your AI app (**File → Open Folder / Add Project → select `whopclipping`**), start a chat there, and reply **`continue setup`** — I’ll finish the rest automatically!"*
     - Pause until they open it or tell you to continue.

---

## Step 1 — Pull Starter Kit Files & Create Folders

1. Check if `.agents/skills/whop-clipping/SKILL.md` already exists in the clipping workspace.
2. If not, download or clone `https://github.com/jhenshxn/whop-ai-clipping-kit` into the workspace root:
   - If the folder is empty and `git` is installed:
     ```bash
     git clone https://github.com/jhenshxn/whop-ai-clipping-kit.git .
     ```
   - Otherwise (no `git`, or folder is non-empty), download `https://github.com/jhenshxn/whop-ai-clipping-kit/archive/refs/heads/main.zip` and extract its contents into the workspace root without overwriting existing user files.
3. Ensure these directories exist in the workspace root:
   - `projects/`, `raw/`, `post/`, `done/`
   - `assets/music/`, `assets/sfx/`, `assets/fonts/`, `assets/transitions/`

---

## Step 2 — Install Free Local Tools & Fonts First (Zero User Effort)

Do all automatic installs BEFORE pausing for any manual clicks so the user gets interrupted as few times as possible:

1. **FFmpeg** (if `ffmpeg` is missing):
   - Windows: `winget install --id Gyan.FFmpeg -e --accept-source-agreements --accept-package-agreements`
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt-get install -y ffmpeg` (or distro package manager)
2. **Python 3.10+** (if missing):
   - Windows: `winget install Python.Python.3.12 -e --accept-source-agreements --accept-package-agreements`
   - macOS: `brew install python`
   - *(If `winget` / `brew` is unavailable or fails, download the official installer and give the user 1 simple click instruction to run it — reminding them to check "Add Python to PATH" on Windows — then reply `done`.)*
3. **Python packages** (`yt-dlp`, `faster-whisper`, `numpy`, `scipy`, `pillow`):
   ```bash
   python -m pip install -U yt-dlp faster-whisper numpy scipy pillow
   ```
4. **Free Core Fonts (`Bebas Neue` + `Montserrat Black / ExtraBold`):**
   ```bash
   python scripts/install_fonts.py
   ```
   *(If a freshly installed Python or FFmpeg isn't visible on `PATH` yet in the current shell, locate the installed executable directly or refresh `PATH` before failing.)*

---

## Step 3 — Check & Install Concat (Free Open-Source Video Editor)

Official repository: **https://github.com/jub0t/Concat**

1. Check if `concat` is already installed:
   - **Windows:** `%LOCALAPPDATA%\Programs\Concat\concat.exe`, `C:\Program Files\Concat\concat.exe`, or `where concat`
   - **macOS:** `/Applications/Concat.app/Contents/MacOS/concat` or `which concat`
   - **Linux:** `which concat` or `~/.local/bin/concat`
2. If **already installed**, skip straight to **Step 4**.
3. If **NOT installed**:
   - Query `https://api.github.com/repos/jub0t/Concat/releases/latest` and download the matching installer for the user's OS/architecture into their `Downloads` folder.
   - **Pause cleanly** and tell the user in plain language:
     > *"I've installed the background tools and downloaded **Concat** (our free video editor) to your **Downloads** folder (`<filename>`).*
     > 1. *Open your **Downloads** folder and double-click **`<filename>`** to install Concat.*
     > 2. *Once it finishes installing, reply **`done`** here and I'll connect it for you!"*
   - After they reply `done`, re-verify the exact path to the `concat` executable (`<CONCAT_BIN>`).

---

## Step 4 — Connect Concat MCP & Guide the User Through Enabling Automation

Once you have `<CONCAT_BIN>`, check if Concat MCP is already connected/working in your current session.
- If Concat MCP tools (`project_create`, `project_open`, `media_import`, etc.) are **already available**, skip to **Step 5**!
- If **NOT yet configured**:
  - **Google Antigravity:** Safely merge (NEVER delete existing servers!) into `~/.gemini/config/mcp_config.json`:
    ```json
    {
      "mcpServers": {
        "concat": {
          "command": "<CONCAT_BIN>",
          "args": ["--mcp"]
        }
      }
    }
    ```
    *(On Windows, escape backslashes properly, e.g. `"C:\\Users\\<Name>\\AppData\\Local\\Programs\\Concat\\concat.exe"`.)*
  - **Claude Code:** Run `claude mcp add concat -- "<CONCAT_BIN>" --mcp`
  - **OpenAI Codex:** Add `[mcp_servers.concat]` (`command = "<CONCAT_BIN>"`, `args = ["--mcp"]`) to `~/.codex/config.toml`.
  - *(Optional global discovery in Antigravity)*: Keep `.agents/skills/whop-clipping/SKILL.md` in the workspace; optionally offer to copy it to `~/.gemini/config/skills/whop-clipping/SKILL.md` only if the user wants it across all folders.
  - **Pause cleanly** and guide the user with exact clicks:
    > *"Almost done! I connected Concat to your AI config. Do these 2 quick clicks so your AI can control the editor:*
    > 1. *Open the **Concat** app once → click **Settings → Automation** → turn ON **Scripts and apps** (then you can leave Concat on its Welcome screen).*
    > 2. *Reload MCP servers (or close and reopen your AI app).*
    >
    > *Once you're back, just send **`continue setup`** and I'll finish the last 30-second personalization!"*

---

## Step 5 — Run Final Environment Verification

Run:
```bash
python scripts/check_env.py
```
- If every required check is `[OK]`, proceed to **Step 6**.
- If anything is `[MISS]`, fix it automatically right now (do not make the beginner debug it) and re-run `check_env.py`.

---

## Step 6 — Personalize `MY_PROFILE.md` & Optional Google Drive Assets Pack

Keep `.agents/skills/whop-clipping/SKILL.md` universal so the user can pull kit updates later — save all personal channel/account info inside `MY_PROFILE.md` (already gitignored).

1. If `MY_PROFILE.md` already exists and is filled out, confirm their saved profile and jump to the **"You're All Set!"** handoff below.
2. Otherwise, copy `profile.template.md` to `MY_PROFILE.md` and ask these **4 quick, friendly questions** in plain English:
   1. **What channel(s) are you running?** *(Share your channel name / `@handle`, niche like Gaming, Podcasts, or Roblox, and platforms — YouTube Shorts, IG Reels, TikTok. Optional: YouTube Channel ID if you want me to check your YT Studio stats later!)*
   2. **What country / timezone are you in, and how many clips a day do you want to post?** *(So I can help you hit the best posting windows.)*
   3. **Do you have a favorite editing style or example YouTube Short?** *(Optional — just say **`default`** to use our proven viral layouts.)*
   4. **Do you have a Google Drive link to a clipping assets folder (SFX / Music / Transitions)?** *(Paste any public Drive folder link — or say **`none`** to add your own files later. If you paste a link, I’ll automatically index it and download your **`Most Used`** SFX & Music so your Most Used SFX are always pre-loaded inside Concat!)*
3. Once they answer:
   - Fill in `MY_PROFILE.md` with their answers (including their Drive link if provided).
   - **If they pasted a Google Drive folder URL:** Immediately run:
     ```bash
     python scripts/pull_drive_assets.py --url "<USER_DRIVE_URL>" --starter
     ```
     This indexes their full Drive folder into `assets/catalog.json` (gitignored) and downloads their `Most Used` SFX (`assets/sfx/1. Most Used/` or `assets/sfx/`), `Most Used` Music (`assets/music/1. Most Used/` or `assets/music/`), and up to 4 hero transitions (`assets/transitions/`).
4. Close with a short, clear **"You're All Set!"** handoff:
   - Confirm setup is 100% complete (and confirm how many `Most Used` SFX & BGM tracks are now ready to auto-load into Concat, if they connected a Drive pack).
   - Give them 3 simple next moves:
     1. **Start your first clip:** Paste any **Whop** or **Content Rewards** campaign link right here.
     2. **SFX & Music anytime:** Your `Most Used` SFX will automatically be pre-loaded into every new Concat project’s Media bin so you never have to re-upload them — and you can drop more files into `assets/sfx/` & `assets/music/` (or paste a track link) anytime.
     3. **Helpful commands later:** Say **`posting details`** after approving a clip, or **`check my last posts`** whenever you want a stats review and next-clip plan.
