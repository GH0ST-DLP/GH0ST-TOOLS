# GHOST-TOOLS

A modern, cross-platform **Desktop (Linux & Windows)** and **Android (Termux + PWA)** graphical wrapper for **`yt-dlp`** and **`spotDL`**, designed for fast, automated media archiving with zero terminal friction.

---

## Features

- **Automatic Engine Routing**
  - **Spotify URLs** (`open.spotify.com`, `spotify.link`, `spoti.fi`) are automatically routed to **`spotDL`** (fetches public metadata and matches audio via `yt-dlp`).
  - **YouTube, YouTube Music, SoundCloud, TikTok, and 1,000+ other sites** are automatically routed directly to **`yt-dlp`**.
- **Paste & Download**
  - Simply paste a URL (`Ctrl+V`, right-click menu, or the **Paste** button) — downloads start automatically and queue cleanly.
  - Optional **Clipboard Monitor** toggle for hands-free queueing whenever you copy a supported link.
- **Format Selection**
  - Audio: `mp3`, `m4a`, `opus`, `flac`
  - Video (`yt-dlp` sources): `mp4`
- **Bilingual UI (`PL` / `EN`)**
  - Instant Polish / English language switcher in the top-right corner, persisted across sessions.
- **Android Companion (`android/`)**
  - Lightweight FastAPI + PWA Web UI for **Termux** with native Android **Share** intent integration (`termux-url-opener`).

---

## Installation & Usage

### Linux (Debian / Ubuntu / Kali)

#### Prerequisites
```bash
sudo apt update && sudo apt install -y ffmpeg python3-venv python3-tk
```

#### Run from Source
```bash
git clone https://github.com/GH0ST-DLP/GH0ST-TOOLS.git
cd GH0ST-TOOLS
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python app.py
```

#### Build Standalone Binary (No Terminal)
```bash
chmod +x build_linux.sh
./build_linux.sh
# Output: dist/GHOST-TOOLS
```
> **Note:** Some YouTube extractions require **Deno** (`spotdl --download-deno` or system-wide `deno`) in addition to `ffmpeg`.

---

### Windows

1. Install **Python 3.11+** and ensure **`ffmpeg.exe`** is available in your `PATH` (or placed alongside the `.exe`).
2. Clone the repository and run:
   ```bat
   build_windows.bat
   ```
   This generates a standalone windowed executable at `dist\GHOST-TOOLS.exe` (no console window).

---

### Android (Termux + Web UI / PWA)

> **Important:** On Android (Termux), dependencies and the server **must be installed and run inside a Python `.venv` virtual environment** to avoid system package conflicts (`externally-managed-environment`).

1. Install **Termux** (recommended from F-Droid or GitHub Releases).
2. Inside Termux:
   ```bash
   git clone https://github.com/GH0ST-DLP/GH0ST-TOOLS.git
   cd GH0ST-TOOLS/android
   chmod +x install_termux.sh start_android.sh
   ./install_termux.sh
   ./start_android.sh
   ```
   *(If you prefer manual setup/launch inside `.venv`:)*
   ```bash
   pkg install -y python ffmpeg clang make binutils rust pkg-config
   pkg install -y python-pydantic python-pillow 2>/dev/null || true
   python -m venv --system-site-packages .venv
   .venv/bin/pip install -r requirements.txt
   .venv/bin/python server.py
   ```
3. Open `http://127.0.0.1:8765` in Chrome and tap **Add to Home Screen / Install App** to use **GHOST-TOOLS** like a native app, or share links directly from other apps via **Share -> Termux**.

---

## Legal Disclaimer

**GHOST-TOOLS** is an open-source graphical frontend for `yt-dlp` and `spotDL`.
- This software **does not** circumvent, crack, or bypass any Digital Rights Management (DRM) protection.
- This repository **does not** host, distribute, or provide access to any copyrighted media files.
- This tool is intended strictly for **personal, educational, and archival use** of content you own or have explicit permission to download.
- Users are solely responsible for complying with applicable copyright laws and the Terms of Service of any third-party platforms.

---

## License

Released under the [MIT License](LICENSE).
