#!/usr/bin/env bash
# Record a screen region (e.g. the browser pane with a real app) at 30 fps CFR.
#   bash scripts/rec_region.sh <name> <x> <y> <w> <h>     # runs until: pkill -INT -f "rec-<name>"
# Writes out/raw/<name>.mp4 and out/raw/<name>.start (ms epoch when recording began).
set -euo pipefail
NAME="$1"; X="$2"; Y="$3"; W="$4"; H="$5"
RAW="$(cd "$(dirname "$0")/.." && pwd)/out/raw"
mkdir -p "$RAW"
date +%s%3N > "$RAW/$NAME.start"
exec -a "rec-$NAME" gpu-screen-recorder -w region -region "${W}x${H}+${X}+${Y}" -f 30 -fm cfr -k h264 -q very_high -cursor no -o "$RAW/$NAME.mp4"
