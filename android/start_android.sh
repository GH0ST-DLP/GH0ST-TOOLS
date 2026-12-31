#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
if [ ! -x ".venv/bin/python" ]; then
  echo "Brak środowiska .venv — uruchom najpierw ./install_termux.sh"
  exit 1
fi
echo "Uruchamiam GHOST-TOOLS na http://127.0.0.1:8765 ..."
if command -v termux-open-url >/dev/null 2>&1; then
  (sleep 1.5 && termux-open-url "http://127.0.0.1:8765") &
fi
exec .venv/bin/python server.py
