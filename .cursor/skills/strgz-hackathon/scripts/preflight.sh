#!/usr/bin/env bash
# One look at everything that decides whether Strg+Z is ready: clock, git, .env, secrets, tests, build,
# running stack, README, video. Never prints secret values.
#   preflight.sh           full run (tests + build take about 30 s)
#   preflight.sh --quick   skip tests and build
set -uo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$(git -C "$HERE" rev-parse --show-toplevel)" || exit 2
QUICK=0; [ "${1:-}" = "--quick" ] && QUICK=1
fails=0; warns=0
line() { printf '%-5s %-10s %s\n' "$1" "$2" "$3"; [ "$1" = FAIL ] && fails=$((fails+1)); [ "$1" = WARN ] && warns=$((warns+1)); return 0; }

# Clock (submission closes 18:00 CET; aim for 17:45)
now=$(TZ=Europe/Vienna date +%H:%M); mins=$(( ( $(TZ=Europe/Vienna date -d 17:45 +%s) - $(date +%s) ) / 60 ))
if [ $mins -lt 0 ]; then line FAIL clock "$now: past the 17:45 submit target (form closes 18:00)"
elif [ $mins -lt 75 ]; then line WARN clock "$now: $mins min to submit; feature freeze was 16:30"
else line ok clock "$now: $mins min to the 17:45 submit target"; fi

# Git
dirty=$(git status --porcelain | wc -l)
[ "$dirty" -eq 0 ] && line ok git "working tree clean" || line WARN git "$dirty uncommitted change(s)"
ahead=$(git rev-list --count @{u}..HEAD 2>/dev/null || echo "?")
[ "$ahead" = 0 ] && line ok git "pushed" || line WARN git "$ahead commit(s) not pushed"
vis=$(gh repo view --json visibility -q .visibility 2>/dev/null || echo unknown)
[ "$vis" = PUBLIC ] && line ok repo "public" || line WARN repo "$vis: the submission needs a public repo"

# .env completeness (names only)
if [ -f .env ]; then
  empty=$(grep -E '^[A-Z_]+=$' .env | cut -d= -f1 | grep -vE '^STRGZ_PUBLIC_URL$' | tr '\n' ' ')
  [ -z "$empty" ] && line ok env "all settings filled" || line WARN env "empty: $empty"
  grep -qE '^STRIPE_SECRET_KEY=sk_live' .env && line FAIL env "STRIPE_SECRET_KEY is a LIVE key: use test mode only"
  [ -f secrets/google_token.json ] && line ok google "token present" || line WARN google "no secrets/google_token.json (Calendar/Gmail won't mount)"
else line FAIL env "no .env"; fi

# Secrets in git
if "$HERE/secrets_scan.sh" >/dev/null 2>&1; then line ok secrets "nothing secret in tracked files or history"
else line FAIL secrets "run $HERE/secrets_scan.sh for details"; fi

# Tests, lint, build
if [ $QUICK -eq 0 ]; then
  t=$(cd backend && uv run pytest -q 2>&1 | tail -1)
  echo "$t" | grep -qE '[0-9]+ passed' && ! echo "$t" | grep -qE 'failed|error' && line ok tests "$t" || line FAIL tests "$t"
  (cd backend && uv run ruff check strgz tests >/dev/null 2>&1) && line ok lint "ruff clean" || line FAIL lint "ruff check strgz tests"
  (cd web && pnpm build >/dev/null 2>&1) && line ok build "web builds" || line FAIL build "cd web && pnpm build"
fi

# Running stack
h=$(curl -fsS --max-time 2 localhost:8000/api/health 2>/dev/null)
if [ -n "$h" ]; then line ok stack "up; services: $(echo "$h" | jq -r '.services | join(", ")' 2>/dev/null)"
else line WARN stack "backend not running (scripts/dev.sh)"; fi

# README and video
todo=$(grep -c '_fill in' README.md 2>/dev/null || echo 0)
[ "$todo" -eq 0 ] && line ok readme "no placeholders left" || line WARN readme "$todo '_fill in_' placeholder line(s) in README"
grep -q '```mermaid' README.md 2>/dev/null && line ok readme "architecture diagram present" || line WARN readme "no Mermaid architecture diagram (see references/delivery.md)"
grep -qiE 'youtu|drive\.google|\.mp4' README.md 2>/dev/null && line ok readme "video link present" || line WARN readme "no video link in README yet"
vid=$(ls -t ~/Videos/strgz-demo-*-final.mp4 2>/dev/null | head -1)
if [ -n "$vid" ]; then
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$vid" 2>/dev/null | cut -d. -f1)
  [ "${d:-999}" -le 120 ] && line ok video "$(basename "$vid") ${d}s" || line FAIL video "$(basename "$vid") is ${d}s (max 120)"
else line WARN video "no ~/Videos/strgz-demo-*-final.mp4 yet"; fi

echo "---- $fails fail, $warns warn"
exit $(( fails > 0 ))
