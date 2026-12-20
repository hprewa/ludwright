#!/usr/bin/env bash
# Publish build/web to the gh-pages branch under dev/<branch-slug>/, keeping the
# other branches' folders, and print the dev URL. Run from the game repo's root by CI,
# with GITHUB_TOKEN set to a token that can push; GitHub Pages serves the gh-pages branch.
#   GITHUB_TOKEN=... tools/deploy_pages.sh <branch> <owner/repo>
set -euo pipefail
BRANCH="${1:?usage: deploy_pages.sh <branch> <owner/repo>}"
REPO="${2:?usage: deploy_pages.sh <branch> <owner/repo>}"
SLUG="$(printf '%s' "$BRANCH" | tr -c 'A-Za-z0-9._-' '-')"
SRC="$PWD/build/web"
WORK="$(mktemp -d)"
[ -s "$SRC/index.html" ] || { echo "no build in $SRC" >&2; exit 1; }

URL="https://x-access-token:${GITHUB_TOKEN:?set GITHUB_TOKEN}@github.com/$REPO.git"
for attempt in 1 2 3 4; do
  rm -rf "$WORK" && mkdir -p "$WORK"
  if git ls-remote --exit-code --heads "$URL" gh-pages > /dev/null; then
    git clone -q --depth 1 --branch gh-pages "$URL" "$WORK"
  else
    git init -q -b gh-pages "$WORK" && git -C "$WORK" remote add origin "$URL"
  fi
  rm -rf "$WORK/dev/${SLUG:?}" && mkdir -p "$WORK/dev/$SLUG"
  cp -R "$SRC/." "$WORK/dev/$SLUG/"
  touch "$WORK/.nojekyll"
  links=""
  for d in "$WORK"/dev/*/; do
    name="$(basename "$d")"
    links="$links<li><a href=\"dev/$name/\">$name</a></li>"
  done
  cat > "$WORK/index.html" <<HTML
<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>${REPO#*/} dev builds</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:40rem;margin:3rem auto;padding:0 1rem}</style>
</head><body><h1>${REPO#*/} dev builds</h1><p>One per branch.</p><ul>$links</ul>
<p><a href="evaluator/">Every CI run, in the evaluator</a></p></body></html>
HTML
  git -C "$WORK" add -A
  git -C "$WORK" -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
    commit -q -m "Dev build of $BRANCH" || true
  # Another branch may have deployed meanwhile: start again from its result.
  if git -C "$WORK" push -q origin gh-pages; then
    echo "https://${REPO%%/*}.github.io/${REPO#*/}/dev/$SLUG/"
    exit 0
  fi
  sleep $((attempt * 5))
done
echo "could not push to gh-pages" >&2
exit 1
