#!/usr/bin/env bash
# Install voice extras + the private Mazed Percept-1 LiveKit plugin wheel.
# Usage: scripts/install_mazed.sh [wheel-path-or-url]
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WHEEL="${1:-https://percept.mazed.ai/downloads/livekit_plugins_mazed-0.1.0-py3-none-any.whl}"
cd "$ROOT/backend"
uv sync --extra voice
uv pip install "livekit-plugins-mazed @ ${WHEEL}"
