<div align="center">

# GHOST-TOOLS

**Cross-platform Desktop (Linux & Windows) and Android (Termux + PWA) media downloader powered by `yt-dlp`, `spotDL`, and `ffmpeg`.**

[![License: MIT](https://img.shields.io/badge/License-MIT-1DB954.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Platforms](https://img.shields.io/badge/Platforms-Linux%20%7C%20Windows%20%7C%20Android-242424)](#installation--usage)
[![UI](https://img.shields.io/badge/UI-CustomTkinter%20%7C%20FastAPI%20PWA-1DB954)](#features)

</div>

---

## Overview

**GHOST-TOOLS** is a fast, dark-themed graphical wrapper for **`yt-dlp`** and **`spotDL`**, designed for automated media archiving without touching the terminal. Paste any supported URL — the app detects the platform, routes it to the right engine, optionally trims a chosen time range, and saves the file with metadata and cover art.

---

## Features

| Feature | Description |
| :--- | :--- |
| **Smart Engine Routing** | **Spotify links** (`open.spotify.com`, `spotify.link`, `spoti.fi`) automatically use **`spotDL`** (with automatic fallback to the `youtube` provider if `music.youtube.com` hits an SSL error). **YouTube, YouTube Music, SoundCloud, TikTok, and 1,000+ sites** route directly to **`yt-dlp`**. |
| **Paste & Auto-Download** | Paste a URL (`Ctrl+V`, right-click context menu, or the **Paste** button) to immediately queue and start downloading. |
| **Clipboard Monitor** | Optional toggle that watches your clipboard and automatically queues copied URLs in the background. |
| **Segment Trimming (`From` / `To`)** | Built-in `ffmpeg` trimmer with a **Trim segment** toggle, `From` / `To` timestamps (`MM:SS`, `HH:MM:SS`, or seconds), range validation, **Clear** button, and cover-art/ID3 preservation. |
| **Multiple Formats** | Audio: `mp3`, `m4a`, `opus`, `flac` · Video (`yt-dlp`): `mp4` |
| **Bilingual Interface (`PL` / `EN`)** | Instant Polish / English language switcher in the top-right corner, saved automatically between sessions. |
| **Android Companion (`android/`)** | Lightweight FastAPI + PWA Web UI for **Termux** with native Android **Share -> Termux** integration (`termux-url-opener`). |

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

1. Install **Python 3.11+** and make sure **`ffmpeg.exe`** is in your `PATH` (or placed next to the `.exe`).
2. Clone the repository and run:
   ```bat
   build_windows.bat
   ```
   This builds a standalone windowed executable at `dist\GHOST-TOOLS.exe` (no console window).

---

### Android (Termux + Web UI / PWA)

> **Important:** On Android (Termux), dependencies and the server **must be installed and run inside a Python `.venv` virtual environment** with `--system-site-packages` to avoid system package conflicts and native Rust/C build issues (`pydantic-core`).

#### Step-by-Step Guide (Beginner Friendly)

1. **Install Termux:**
   - Download and install **Termux** from **F-Droid** or **GitHub Releases** (**do not** use the outdated Google Play Store version).
2. **Open Termux and paste these commands one by one (press Enter after each):**
   - Grant access to your phone's storage (tap **Allow** on the popup):
     ```bash
     termux-setup-storage
     ```
   - Update packages and install Git:
     ```bash
     pkg update -y && pkg install -y git
     ```
   - Download **GHOST-TOOLS**:
     ```bash
     git clone https://github.com/GH0ST-DLP/GH0ST-TOOLS.git
     ```
   - Enter the Android folder and make the scripts executable:
     ```bash
     cd GH0ST-TOOLS/android
     chmod +x install_termux.sh start_android.sh
     ```
   - Run the automatic installer (installs Python, FFmpeg, Rust/clang, creates `.venv`, and installs all dependencies — wait a few minutes until it finishes):
     ```bash
     ./install_termux.sh
     ```
3. **Start GHOST-TOOLS:**
   ```bash
   ./start_android.sh
   ```
   - Your browser will open `http://127.0.0.1:8765` automatically (if not, open Chrome and go to `http://127.0.0.1:8765`).
   - In Chrome, tap **⋮ -> Add to Home screen / Install app** to create a **GHOST-TOOLS** icon on your home screen.
   - Downloaded files are saved to **`Downloads/GH0ST-DLP`**.
4. **Next time you want to use it:**
   - Open Termux and run:
     ```bash
     ~/GH0ST-TOOLS/android/start_android.sh
     ```
   - Or share any link directly from Spotify / YouTube via **Share -> Termux**.

<details>
<summary>🇵🇱 Instrukcja krok po kroku po polsku (jak dla początkujących — kliknij, aby rozwinąć)</summary>

1. **Zainstaluj Termux:**
   - Pobierz i zainstaluj aplikację **Termux** ze sklepu **F-Droid** albo z **GitHub Releases** (**nie** instaluj starej wersji ze Sklepu Google Play, bo nie działa poprawnie).
2. **Otwórz Termux i wklejaj po kolei poniższe komendy (po każdej naciśnij Enter):**
   - Daj Termuxowi dostęp do pamięci telefonu (kliknij **Zezwól**, gdy wyskoczy okienko):
     ```bash
     termux-setup-storage
     ```
   - Zaktualizuj listę paczek i zainstaluj Git (jeśli zapyta o coś w trakcie, wpisz `Y` i naciśnij Enter):
     ```bash
     pkg update -y && pkg install -y git
     ```
   - Pobierz projekt **GHOST-TOOLS**:
     ```bash
     git clone https://github.com/GH0ST-DLP/GH0ST-TOOLS.git
     ```
   - Wejdź do folderu dla Androida i nadaj uprawnienia do uruchomienia:
     ```bash
     cd GH0ST-TOOLS/android
     chmod +x install_termux.sh start_android.sh
     ```
   - Uruchom automatyczny instalator (pobierze Pythona, FFmpeg, Rusta, utworzy środowisko `.venv` i zainstaluje wszystko za Ciebie — poczekaj cierpliwie kilka minut, aż skończy):
     ```bash
     ./install_termux.sh
     ```
3. **Uruchom aplikację:**
   ```bash
   ./start_android.sh
   ```
   - Przeglądarka sama otworzy stronę `http://127.0.0.1:8765` (jeśli nie, otwórz Chrome i wpisz ten adres ręcznie).
   - W Chrome kliknij **trzy kropki w rogu (⋮) -> Dodaj do ekranu głównego / Zainstaluj aplikację**, żeby mieć ikonę **GHOST-TOOLS** jak zwykłą apkę.
   - Pobrane piosenki i filmy znajdziesz w pamięci telefonu w folderze **`Pobrane / GH0ST-DLP`** (`Download/GH0ST-DLP`).
4. **Jak uruchomić następnym razem (już bez instalowania):**
   - Otwórz Termux i wpisz tylko jedną komendę:
     ```bash
     ~/GH0ST-TOOLS/android/start_android.sh
     ```
   - Możesz też w aplikacji Spotify lub YouTube kliknąć **Udostępnij -> Termux**, a link pobierze się automatycznie.
5. **Ręczne uruchamianie w `.venv` (opcjonalnie):**
   ```bash
   cd ~/GH0ST-TOOLS/android
   .venv/bin/python server.py
   ```

</details>

---

## Project Structure

```text
GH0ST-TOOLS/
├── app.py                  # Desktop GUI (CustomTkinter, PL/EN, clipboard & trim controls)
├── downloader_engine.py    # Unified spotDL + yt-dlp + ffmpeg trim engine
├── requirements.txt        # Desktop Python dependencies
├── build_linux.sh          # PyInstaller build script for Linux
├── build_windows.bat       # PyInstaller build script for Windows (.exe)
├── .github/workflows/      # Automated Windows .exe build workflow
└── android/
    ├── server.py           # FastAPI Web UI & queue API for Termux
    ├── downloader_engine.py# Android/Termux engine with Downloads/GH0ST-DLP routing
    ├── static/index.html   # Mobile PWA frontend (PL/EN, trim controls, live logs)
    ├── install_termux.sh   # Automated Termux installer (.venv + Share handler)
    └── start_android.sh    # Termux launcher
```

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
