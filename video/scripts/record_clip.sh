#!/usr/bin/env bash
# Capture a crisp 1080p 30fps Wayland screen clip into video/public/clips/<name>.mp4.
# Press Ctrl+C to stop recording cleanly.
# Usage: bash scripts/record_clip.sh clip-1-chaos
set -euo pipefail

NAME="${1:-clip-1-chaos}"
DIR="$(cd "$(dirname "$0")/.." && pwd)/public/clips"
mkdir -p "$DIR"
OUT="${DIR}/${NAME}.mp4"

echo "Recording Wayland screen -> ${OUT} (Press Ctrl+C to stop cleanly)..."
if command -v gpu-screen-recorder >/dev/null 2>&1; then
  gpu-screen-recorder -w screen -f 30 -o "$OUT"
elif command -v wf-recorder >/dev/null 2>&1; then
  wf-recorder -f "$OUT"
else
  echo "No Wayland screen recorder found (install gpu-screen-recorder or wf-recorder)." >&2
  exit 1
fi
