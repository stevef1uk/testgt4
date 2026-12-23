#!/usr/bin/env bash
# FinAlly start script for macOS/Linux.
# Idempotent: builds the frontend export and Docker image if needed, then runs
# the SPEC `docker run` command, forwarding caller-exported env overrides.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# Preserve non-empty variables exported by the caller so `.env` never
# overwrites them (environment precedence rule). `-e` forwarding below makes
# these overrides win inside the container too.
USER_OPENROUTER_KEY="${OPENROUTER_API_KEY:-}"
USER_MASSIVE_KEY="${MASSIVE_API_KEY:-}"
USER_LLM_MOCK="${LLM_MOCK:-}"
USER_START_MARKET_TASK="${START_MARKET_TASK:-1}"

if [[ ! -f .env ]]; then
  if [[ -f .env.example ]]; then
    cp .env.example .env
    echo "Created .env from .env.example"
  else
    echo "Missing .env (and .env.example); cannot start." >&2
    exit 1
  fi
fi

# Build the frontend static export when index.html is missing.
if [[ ! -f "frontend/out/index.html" ]]; then
  echo "Building frontend static export (next build)..."
  (cd frontend && npm install --ignore-scripts && npm run build)
fi

# Build the image if it does not yet exist.
if ! docker image inspect finally >/dev/null 2>&1; then
  echo "Building Docker image 'finally'..."
  docker build -t finally -f Dockerfile .. >/dev/null
fi

# Forward caller-exported (non-empty) variables via -e overrides.
DOCKER_ENV_ARGS=()
if [[ -n "$USER_OPENROUTER_KEY" ]]; then
  DOCKER_ENV_ARGS+=(-e "OPENROUTER_API_KEY=${USER_OPENROUTER_KEY}")
fi
if [[ -n "$USER_MASSIVE_KEY" ]]; then
  DOCKER_ENV_ARGS+=(-e "MASSIVE_API_KEY=${USER_MASSIVE_KEY}")
fi
if [[ -n "$USER_LLM_MOCK" ]]; then
  DOCKER_ENV_ARGS+=(-e "LLM_MOCK=${USER_LLM_MOCK}")
fi
if [[ -n "$USER_START_MARKET_TASK" ]]; then
  DOCKER_ENV_ARGS+=(-e "START_MARKET_TASK=${USER_START_MARKET_TASK}")
fi

# SPEC run command (with any -e overrides injected before the image name).
docker run -d \
  --name finally \
  -v finally-data:/app/db \
  -p 8010:8010 \
  --env-file .env \
  ${DOCKER_ENV_ARGS[@]+"${DOCKER_ENV_ARGS[@]}"} \
  finally

echo "FinAlly is starting at http://localhost:8010"