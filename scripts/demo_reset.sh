#!/usr/bin/env bash
# Between judges: rewind real apps to empty, then clear the journal.
# Rewind first (undo engine empties Calendar/Slack/Stripe/…); reset only clears the log.
# Requires: curl, jq. Base URL: STRGZ_URL (default http://localhost:8000).
set -euo pipefail

BASE="${STRGZ_URL:-http://localhost:8000}"
MAX_ROUNDS=3

json() {
  curl -fsS -H 'content-type: application/json' "$@"
}

rewind_all() {
  json -X POST "$BASE/api/rewind" -d '{"to_id": 0}'
}

resolve_conflicts() {
  local actions id
  actions="$(json "$BASE/api/actions")"
  while read -r id; do
    [[ -n "$id" ]] || continue
    json -X POST "$BASE/api/conflict/$id" -d '{"choice":"overwrite"}' >/dev/null
  done < <(jq -r '.actions[] | select(.status == "conflict") | .id' <<<"$actions")
}

echo "demo_reset → $BASE"

round=1
while (( round <= MAX_ROUNDS )); do
  echo "rewind round $round…"
  rewind_all >/dev/null
  actions="$(json "$BASE/api/actions")"
  conflicts="$(jq '[.actions[] | select(.status == "conflict")] | length' <<<"$actions")"
  if [[ "$conflicts" -eq 0 ]]; then
    break
  fi
  echo "  $conflicts conflict(s) → overwrite"
  resolve_conflicts
  # overwrite undoes that row; another rewind catches anything still in effect
  round=$((round + 1))
done

actions="$(json "$BASE/api/actions")"

# One line per status still on the timeline (operator checklist before the next judge).
if [[ "$(jq '.actions | length' <<<"$actions")" -eq 0 ]]; then
  echo "(empty timeline)"
else
  jq -r '
    .actions
    | group_by(.status)
    | sort_by(.[0].status)
    | .[]
    | "\(.[0].status): \(length)"
  ' <<<"$actions"
fi

bad="$(jq -r '
  [.actions[] | select(.status == "done" or .status == "held" or .status == "pending" or .status == "failed")]
  | length
' <<<"$actions")"
if [[ "$bad" -gt 0 ]]; then
  echo "error: $bad row(s) still in effect or failed — not clearing the journal" >&2
  exit 1
fi

json -X POST "$BASE/api/reset" >/dev/null
echo "journal cleared"

if [[ -n "${MAILPIT_API_URL:-}" ]]; then
  curl -fsS -X DELETE "${MAILPIT_API_URL%/}/api/v1/messages" >/dev/null
  echo "mailpit inbox cleared"
fi

echo "demo_reset: clean"
exit 0
