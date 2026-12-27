@echo off
python -m venv .venv
call .venv\Scripts\activate.bat
pip install --upgrade pip
pip install -r requirements.txt pyinstaller

pyinstaller ^
  --noconfirm ^
  --onefile ^
  --windowed ^
  --name "GHOST-TOOLS" ^
  --collect-all customtkinter ^
  --collect-all spotdl ^
  --collect-all pykakasi ^
  --collect-all ytmusicapi ^
  --collect-all spotapi ^
  --collect-all yt_dlp ^
  app.py

echo Gotowe! Plik EXE znajduje sie w: dist\GHOST-TOOLS.exe
pause
