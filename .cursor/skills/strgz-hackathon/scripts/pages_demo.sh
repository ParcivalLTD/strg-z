#!/usr/bin/env bash
# Hosted demo: build the UI's in-browser mock mode as a static site and (optionally) publish it on GitHub Pages.
#   pages_demo.sh             build only, into .scratch/pages (gitignored)
#   pages_demo.sh --publish   also force-push it to the gh-pages branch and switch Pages on (PUBLIC: ask first)
# The site has no backend and no secrets: it is the simulated world from web/src/mock.ts.
set -euo pipefail
ROOT="$(git -C "$(dirname "$0")" rev-parse --show-toplevel)"
cd "$ROOT"
REPO=$(gh repo view --json nameWithOwner -q .nameWithOwner)
NAME=${REPO#*/}; OWNER=${REPO%/*}
OUT="$ROOT/.scratch/pages"

(cd web && pnpm exec vite build --base "/$NAME/" --outDir "$OUT" --emptyOutDir >/dev/null)
touch "$OUT/.nojekyll"
grep -q "/$NAME/assets/" "$OUT/index.html" || { echo "build did not pick up base /$NAME/"; exit 1; }
URL="https://$(echo "$OWNER" | tr '[:upper:]' '[:lower:]').github.io/$NAME/?mock=1&dev=1"
echo "Built $OUT ($(du -sh "$OUT" | cut -f1)). Will be served at: $URL"

[ "${1:-}" = "--publish" ] || { echo "Build only. Re-run with --publish to put it online."; exit 0; }

vis=$(gh repo view --json visibility -q .visibility)
[ "$vis" = PUBLIC ] || { echo "Repo is $vis: on a free plan GitHub Pages needs a public repo. Go public first."; exit 1; }

REMOTE=$(git remote get-url origin)
(
  cd "$OUT"
  rm -rf .git
  git init -q -b gh-pages
  git add -A
  git -c commit.gpgsign=false commit -qm "Hosted mock demo of Strg+Z (simulated world, no backend)"
  git push -qf "$REMOTE" gh-pages
  rm -rf .git
)
gh api -X POST "repos/$REPO/pages" -f 'source[branch]=gh-pages' -f 'source[path]=/' >/dev/null 2>&1 \
  || gh api -X PUT "repos/$REPO/pages" -f 'source[branch]=gh-pages' -f 'source[path]=/' >/dev/null
echo "Published. GitHub takes about a minute to serve it: $URL"
