#!/usr/bin/env bash
# Between judges. Kept as an alias: the full reset rewinds the real apps first, then clears the journal.
exec "$(dirname "$0")/demo_reset.sh" "$@"
