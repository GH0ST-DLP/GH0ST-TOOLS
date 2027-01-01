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
- **Format Selection & Trimming**
  - Audio: `mp3`, `m4a`, `opus`, `flac`
  - Video (`yt-dlp` sources): `mp4`
  - Optional **Trim (`From` / `To`)** timestamps (e.g. `00:30` to `01:45`) powered by `ffmpeg` for both Spotify and `yt-dlp` downloads.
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

> **Important:** On Android (Termux), dependencies and the server **must be installed and run inside a Python `.venv` virtual environment** with `--system-site-packages` to avoid system package conflicts and native build issues.

#### Step-by-Step Guide (Beginner Friendly)

1. **Install Termux:**
   - Download and install **Termux** from **F-Droid** or **GitHub Releases** (do **not** use the outdated Google Play Store version).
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
   - Run the automatic installer (this installs Python, FFmpeg, Rust, creates `.venv`, and installs all dependencies — wait a few minutes until it finishes):
     ```bash
     ./install_termux.sh
     ```
3. **Start GHOST-TOOLS:**
   ```bash
   ./start_android.sh
   ```
   - Your browser will open `http://127.0.0.1:8765` automatically (if not, open Chrome and go to `http://127.0.0.1:8765`).
   - In Chrome, tap the **three dots menu (⋮) -> Add to Home screen / Install app** to get a **GHOST-TOOLS** icon on your phone.
   - Downloaded files are saved in your phone's **`Downloads/GH0ST-DLP`** folder.
4. **Next time you want to use it:**
   - Just open Termux and type:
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
5. **Ręczne uruchamianie w `.venv` (opcjonalnie, gdybyś chciał wpisywać ręcznie):**
   ```bash
   cd ~/GH0ST-TOOLS/android
   .venv/bin/python server.py
   ```

</details>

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
