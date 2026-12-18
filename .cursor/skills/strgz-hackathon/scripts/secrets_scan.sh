#!/usr/bin/env bash
# Is anything secret in git (tracked files AND the whole history)? Run before the repo goes public.
# Prints file names and .env variable names only, never a secret value. Exit 1 on any finding.
set -uo pipefail
cd "$(git -C "$(dirname "$0")" rev-parse --show-toplevel)" || exit 2

fail=0
say() { printf '%-5s %s\n' "$1" "$2"; }

# 1. Files that must never be tracked
bad=$(git ls-files | grep -E '(^|/)\.env$|(^|/)\.env\.[^e]|^secrets/|\.sqlite(-wal|-shm)?$|google_(token|client)\.json$' || true)
if [ -n "$bad" ]; then say FAIL "tracked files that must not be in git:"; echo "$bad" | sed 's/^/      /'; fail=1
else say ok "no .env, secrets/ or database files tracked"; fi

# 2. Secret-shaped strings in tracked files and in history
PAT='sk_(live|test)_[0-9A-Za-z]{16,}|rk_(live|test)_[0-9A-Za-z]{16,}|xox[abpr]-[0-9A-Za-z-]{10,}|gh[pousr]_[0-9A-Za-z]{30,}|github_pat_[0-9A-Za-z_]{30,}|mzd_[0-9a-f]{24,}|xai-[0-9A-Za-z]{30,}|AIza[0-9A-Za-z_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"client_secret" *: *"[^"]{8,}"|"refresh_token" *: *"[^"]{8,}"'
files=$(git grep -lIE "$PAT" -- . ':!*.lock' ':!*lock.yaml' 2>/dev/null || true)
if [ -n "$files" ]; then say FAIL "secret-shaped strings in tracked files:"; echo "$files" | sed 's/^/      /'; fail=1
else say ok "no secret-shaped strings in tracked files"; fi
hist=$(git log --all -p --no-color 2>/dev/null | grep -cE "$PAT" || true)
if [ "${hist:-0}" -gt 0 ]; then say FAIL "$hist secret-shaped line(s) in git history (git log --all -p | grep -nE ... to find them; rotate those keys)"; fail=1
else say ok "no secret-shaped strings in git history"; fi

# 3. The exact values from .env, wherever they hide (names printed, values never)
if [ -f .env ]; then
  leaked=""
  while IFS='=' read -r name value; do
    case "$name" in *KEY*|*TOKEN*|*SECRET*|*PASSWORD*) ;; *) continue ;; esac
    value="${value%\"}"; value="${value#\"}"
    [ ${#value} -ge 12 ] || continue
    case "$value" in ./*|/*|~/*|http://*|https://*|wss://*|ws://*) continue ;; esac  # paths and URLs, not secrets
    if git grep -qF -- "$value" 2>/dev/null || [ -n "$(git log --all -S"$value" --format=%h 2>/dev/null | head -1)" ]; then
      leaked="$leaked $name"
    fi
  done < <(grep -E '^[A-Z_]+=.+' .env)
  if [ -n "$leaked" ]; then say FAIL "values from .env found in git:$leaked (rotate them)"; fail=1
  else say ok "no .env secret value appears in tracked files or history"; fi
else
  say warn "no .env to compare against"
fi

exit $fail
