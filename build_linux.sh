#!/usr/bin/env bash
set -euo pipefail

python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt pyinstaller

.venv/bin/pyinstaller \
  --noconfirm \
  --onefile \
  --windowed \
  --name "GHOST-TOOLS" \
  --collect-all customtkinter \
  --collect-all spotdl \
  --collect-all pykakasi \
  --collect-all ytmusicapi \
  --collect-all spotapi \
  --collect-all yt_dlp \
  app.py

echo "Gotowe! Plik binarny znajduje się w: dist/GHOST-TOOLS"
