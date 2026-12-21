#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [[ -f .env ]]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

# Stop the detached container launched by start_mac.sh.
if command -v docker >/dev/null 2>&1; then
  # Stop the named container from the SPEC run command...
  docker stop finally >/dev/null 2>&1 || true
  docker rm finally >/dev/null 2>&1 || true
  # Fallback: stop any container running the 'finally' image.
  docker ps -q --filter "ancestor=finally" | while IFS= read -r cid; do
    [[ -n "$cid" ]] && docker stop "$cid" >/dev/null 2>&1 || true
  done
fi

# Also clean up any host process still listening on the app port.
PORT="${BACKEND_PORT:-8010}"
PIDS="$(lsof -ti "tcp:${PORT}" -sTCP:LISTEN 2>/dev/null || true)"

if [[ -n "$PIDS" ]]; then
  kill $PIDS 2>/dev/null || true
fi