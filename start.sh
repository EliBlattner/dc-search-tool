#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

if [[ ! -x "./venv/bin/python" ]]; then
  echo "Error: venv python not found at ./venv/bin/python"
  echo "Create it with: python3 -m venv venv && ./venv/bin/pip install Flask"
  exit 1
fi

EXISTING_PID="$(ss -ltnp 2>/dev/null | awk '/:8000/ {print $NF}' | sed -E 's/.*pid=([0-9]+).*/\1/' | head -n1 || true)"
if [[ -n "$EXISTING_PID" ]]; then
  echo "Stopping existing server on port 8000 (pid $EXISTING_PID)..."
  kill "$EXISTING_PID" || true
  sleep 0.5
fi

LAN_IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
if [[ -z "$LAN_IP" ]]; then
  LAN_IP="127.0.0.1"
fi

echo "Starting Doctrine & Covenants search server..."
echo "Local:   http://127.0.0.1:8000"
echo "Network: http://$LAN_IP:8000"
echo "Press Ctrl+C to stop."

exec ./venv/bin/python app.py
