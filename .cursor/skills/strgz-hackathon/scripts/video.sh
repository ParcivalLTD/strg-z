#!/usr/bin/env bash
# Record, trim and check the 2-minute demo video.
#   video.sh record [out.mp4] [--dry-run]   3 s countdown, then records the screen + mic + system audio; Ctrl+C stops
#   video.sh finish <in.mp4> [from] [to]    cut (hh:mm:ss), level the audio (EBU R128, -16 LUFS) and re-encode
#                                           to <in>-final.mp4 (h264/yuv420p/AAC, faststart); then runs check
#   video.sh gif <in.mp4> [start] [secs]    8 s README preview GIF (800 px, 12 fps, palette) next to the input
#   video.sh check <file.mp4>               duration and size; exit 1 if longer than 120 s
# Env: STRGZ_MONITOR (default: first Hyprland monitor, else portal), STRGZ_AUDIO (default "default_output|default_input")
set -euo pipefail
export LC_ALL=C  # ffprobe prints "4.000000"; a comma-decimal locale (de_AT) breaks printf and awk
cmd="${1:-}"; shift || true

check() {
  local f="$1" d size
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
  size=$(du -h "$f" | cut -f1)
  printf '%s: %.1f s, %s\n' "$f" "$d" "$size"
  if awk -v d="$d" 'BEGIN{exit !(d > 120)}'; then echo "TOO LONG: the limit is 120 s"; return 1; fi
}

case "$cmd" in
  record)
    out=""; dry=0
    for a in "$@"; do [ "$a" = "--dry-run" ] && dry=1 || out="$a"; done
    mkdir -p ~/Videos
    out="${out:-$HOME/Videos/strgz-demo-$(date +%H%M%S).mp4}"
    mon="${STRGZ_MONITOR:-$(hyprctl monitors -j 2>/dev/null | jq -r '.[0].name' 2>/dev/null || true)}"
    mon="${mon:-portal}"
    audio="${STRGZ_AUDIO:-default_output|default_input}"
    rec=(gpu-screen-recorder -w "$mon" -f 60 -k h264 -ac aac -q very_high -cursor yes -a "$audio" -o "$out")
    if [ $dry -eq 1 ]; then printf '%q ' "${rec[@]}"; echo; exit 0; fi
    echo "Recording $mon with audio '$audio' to $out"
    for i in 3 2 1; do echo "  $i"; sleep 1; done
    echo "  REC (Ctrl+C to stop)"
    "${rec[@]}" || true
    echo "Saved $out. Next: $0 finish \"$out\" 00:00:02 00:02:00"
    ;;
  finish)
    in="$1"; from="${2:-00:00:00}"; to="${3:-}"
    out="${in%.mp4}-final.mp4"
    args=(-y -v error -i "$in" -ss "$from")
    [ -n "$to" ] && args+=(-to "$to")
    args+=(-c:v libx264 -preset veryfast -crf 22 -pix_fmt yuv420p)
    # Level the voice-over so it is neither too quiet on a laptop nor clipping on the venue speakers.
    if [ -n "$(ffprobe -v error -select_streams a -show_entries stream=codec_type -of csv=p=0 "$in" | head -1)" ]; then
      args+=(-af "loudnorm=I=-16:TP=-1.5:LRA=11" -c:a aac -b:a 160k -ar 48000)
    else
      args+=(-an)
    fi
    args+=(-movflags +faststart "$out")
    ffmpeg "${args[@]}"
    check "$out"
    ;;
  gif)
    in="$1"; start="${2:-00:00:05}"; secs="${3:-8}"
    out="${in%.mp4}-preview.gif"
    ffmpeg -y -v error -ss "$start" -t "$secs" -i "$in" \
      -vf "fps=12,scale=800:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer" "$out"
    echo "$out: $(du -h "$out" | cut -f1) (keep it under ~5 MB so the README loads fast)"
    ;;
  check)
    check "$1"
    ;;
  *)
    sed -n '2,10p' "$0"; exit 2
    ;;
esac
