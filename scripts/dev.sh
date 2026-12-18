#!/usr/bin/env bash
# Backend (8000) + UI (5173) together. Ctrl+C stops both.
set -euo pipefail
cd "$(dirname "$0")/.."
(cd backend && uv run uvicorn --factory strgz.server:create_app --port 8000 --reload) &
BACK=$!
(cd web && pnpm dev --port 5173) &
WEB=$!
trap 'kill $BACK $WEB 2>/dev/null' EXIT INT TERM
echo "UI:      http://localhost:5173        (add ?dev=1 for demo buttons, ?stage=1 for projector)"
echo "API:     http://localhost:8000/api/health"
echo "MCP:     http://localhost:8000/mcp"
wait
