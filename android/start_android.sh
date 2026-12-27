#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
echo "Uruchamiam GH0ST-DLP na http://127.0.0.1:8765 ..."
if command -v termux-open-url >/dev/null 2>&1; then
  (sleep 1.5 && termux-open-url "http://127.0.0.1:8765") &
fi
exec python3 server.py
