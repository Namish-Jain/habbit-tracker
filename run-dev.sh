#!/bin/sh

set -eu

ROOT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)

cleanup() {
    kill "$BACKEND_PID" "$FRONTEND_PID" 2>/dev/null || true
}

trap cleanup INT TERM EXIT

(
    cd "$ROOT_DIR/backend"
    .venv/bin/uvicorn app.main:app --reload
) &
BACKEND_PID=$!

(
    cd "$ROOT_DIR"
    python3 -m http.server 5500 --directory frontend
) &
FRONTEND_PID=$!

printf 'Backend:  http://localhost:8000/docs\n'
printf 'Frontend: http://localhost:5500\n'
printf 'Press Ctrl+C to stop both servers.\n'

wait