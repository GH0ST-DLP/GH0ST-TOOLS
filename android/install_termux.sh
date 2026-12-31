#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "$0")" && pwd)"

echo "=== Instalacja GHOST-TOOLS dla Androida (Termux) ==="
termux-setup-storage || true

pkg update -y && pkg upgrade -y
pkg install -y python ffmpeg git curl clang make binutils rust pkg-config
# Prebuilt Termux packages (if available) to avoid compiling pydantic-core / pillow from source:
pkg install -y python-pydantic python-pillow 2>/dev/null || true

python -m venv --system-site-packages "$APP_DIR/.venv"
"$APP_DIR/.venv/bin/pip" install --upgrade pip
"$APP_DIR/.venv/bin/pip" install -r "$APP_DIR/requirements.txt"

# Integracja z systemowym menu "Udostępnij" (Share -> Termux)
mkdir -p "$HOME/bin"
cat > "$HOME/bin/termux-url-opener" <<EOF
#!/data/data/com.termux/files/usr/bin/bash
URL="\$1"

# Jeśli serwer GHOST-TOOLS działa, wyślij link do kolejki:
if curl -sf -X POST http://127.0.0.1:8765/api/download \
  -H "Content-Type: application/json" \
  -d "{\"url\":\"\$URL\",\"fmt\":\"mp3\"}" >/dev/null 2>&1; then
  echo "Dodano do kolejki GHOST-TOOLS: \$URL"
  sleep 1
else
  # W przeciwnym razie pobierz bezpośrednio w trybie CLI przez .venv:
  "$APP_DIR/.venv/bin/python" "$APP_DIR/server.py" --cli "\$URL" mp3
fi
EOF
chmod +x "$HOME/bin/termux-url-opener"

echo ""
echo "Gotowe! Aby uruchomić GH0ST-DLP, wpisz:"
echo "  ./start_android.sh"
