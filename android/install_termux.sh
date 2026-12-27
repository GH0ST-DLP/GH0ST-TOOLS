#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

echo "=== Instalacja GH0ST-DLP dla Androida (Termux) ==="
termux-setup-storage || true

pkg update -y && pkg upgrade -y
pkg install -y python ffmpeg git curl

pip install --upgrade pip
pip install -r requirements.txt

# Integracja z systemowym menu "Udostępnij" (Share -> Termux)
mkdir -p "$HOME/bin"
cat > "$HOME/bin/termux-url-opener" <<'EOF'
#!/data/data/com.termux/files/usr/bin/bash
URL="$1"
SCRIPT_DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
APP_DIR="$HOME/gh0st-dlp-android"

# Jeśli serwer GH0ST-DLP działa, wyślij link do kolejki:
if curl -sf -X POST http://127.0.0.1:8765/api/download \
  -H "Content-Type: application/json" \
  -d "{\"url\":\"$URL\",\"fmt\":\"mp3\"}" >/dev/null 2>&1; then
  echo "Dodano do kolejki GH0ST-DLP: $URL"
  sleep 1
else
  # W przeciwnym razie pobierz bezpośrednio w trybie CLI:
  python "$APP_DIR/server.py" --cli "$URL" mp3
fi
EOF
chmod +x "$HOME/bin/termux-url-opener"

echo ""
echo "Gotowe! Aby uruchomić GH0ST-DLP, wpisz:"
echo "  ./start_android.sh"
