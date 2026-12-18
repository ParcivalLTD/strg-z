#!/usr/bin/env bash
# Record studio-normalized (-16 LUFS) mono founder voiceover via PipeWire -> public/audio/voiceover.wav.
# Press Ctrl+C when finished speaking.
set -euo pipefail

AUDIO_DIR="$(cd "$(dirname "$0")/.." && pwd)/public/audio"
mkdir -p "$AUDIO_DIR"
RAW="${AUDIO_DIR}/voiceover_raw.wav"
OUT="${AUDIO_DIR}/voiceover.wav"

echo "Recording voiceover on default PipeWire mic (Ctrl+C to finish)..."
echo "Tip: read video/storyboard.json VO lines calmly (~145 wpm) with a 1.2s pause before 'Wrong client.'"
pw-record --rate 48000 --channels 1 "$RAW" || true

if [[ ! -s "$RAW" ]]; then
  echo "No audio recorded." >&2
  exit 1
fi

echo "==> Normalizing voiceover to -16 LUFS (highpass 80Hz + gentle noise floor)..."
ffmpeg -hide_banner -loglevel warning -y -i "$RAW" \
  -af "highpass=f=80,loudnorm=I=-16:TP=-1.5:LRA=11" \
  -ar 48000 -ac 1 "$OUT"
rm -f "$RAW"

DUR="$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "$OUT")"
echo "Saved: ${OUT} (${DUR}s)"
