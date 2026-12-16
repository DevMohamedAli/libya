#!/bin/sh
# By hand, when GitHub Actions is off: fresh data, build, put the pages on the gh-pages branch.
set -e
cd "$(dirname "$0")"
PY=$(command -v python3 >/dev/null 2>&1 && python3 -c 1 2>/dev/null && echo python3 || echo python)
[ "$1" = pages ] || $PY -X utf8 collect.py
$PY -X utf8 build.py
git add data/libya.sqlite
git diff --cached --quiet || git commit -qm "Data of $(date -u +%F)"
git push -q
U=$(git remote get-url origin); N=$(git config user.name); E=$(git config user.email)
cd public && rm -rf .git && touch .nojekyll && git init -q -b gh-pages && git config core.autocrlf false && git add -A
git -c user.name="$N" -c user.email="$E" commit -qm "Pages of $(date -u +%F)" && git push -qf "$U" gh-pages
rm -rf .git .nojekyll
