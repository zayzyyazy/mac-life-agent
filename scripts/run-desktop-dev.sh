#!/usr/bin/env bash
# Start FastAPI backend + Tauri dev window (paths relative to this repo).
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ -f "$ROOT/.venv/bin/activate" ]]; then
  # shellcheck source=/dev/null
  source "$ROOT/.venv/bin/activate"
fi

echo "Starting API at http://127.0.0.1:8787 ..."
uvicorn api_server:app --host 127.0.0.1 --port 8787 &
BACKEND_PID=$!
trap 'kill "$BACKEND_PID" 2>/dev/null || true' EXIT INT TERM

sleep 1
cd "$ROOT/frontend"
export VITE_API_URL="${VITE_API_URL:-http://127.0.0.1:8787}"
npm run tauri:dev
