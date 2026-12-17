#!/usr/bin/env bash
# Single-command start of the 2E-VRPLDTW dashboard (UI-1).
#   dashboard/run.sh            install if needed, build the frontend, serve on http://127.0.0.1:8765
#   PORT=9000 dashboard/run.sh  other port
# Everything it creates stays in dashboard/ (.venv, frontend/node_modules, frontend/dist, .cache).
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO="$(cd "$HERE/.." && pwd)"
PORT="${PORT:-8765}"
PY="${PYTHON:-python3}"

if [ ! -x "$HERE/.venv/bin/python" ]; then
  echo "[run] creating dashboard/.venv"
  "$PY" -m venv "$HERE/.venv"
  "$HERE/.venv/bin/pip" install -q -r "$HERE/backend/requirements.txt"
fi
if [ ! -d "$HERE/frontend/node_modules" ]; then
  echo "[run] npm install"
  (cd "$HERE/frontend" && npm install --no-audit --no-fund)
fi
if [ ! -f "$HERE/frontend/dist/index.html" ] || [ -n "$(find "$HERE/frontend/src" "$HERE/frontend/index.html" -newer "$HERE/frontend/dist/index.html" -print -quit)" ]; then
  echo "[run] building frontend"
  (cd "$HERE/frontend" && npm run build --silent)
fi
echo "[run] serving on http://127.0.0.1:$PORT"
cd "$REPO"
PYTHONPATH="$REPO:$HERE/backend" exec "$HERE/.venv/bin/python" -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT"
