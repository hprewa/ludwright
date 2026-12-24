#!/usr/bin/env bash
# Record this CI run for the evaluator. Run from the game repo's root by the game workflow's
# record job, after every run, passed or not, with results/ and web/ as the tests and dev jobs
# left them, and build/web/ when the dev job passed:
#   GITHUB_TOKEN=... tools/record_pages.sh <deploy: true|itch|false> <owner/repo> <branch> <record_run.py args...>
# true: publish it on the gh-pages branch under runs/<run id>/, keeping every other run and the
# dev builds. itch: a private repo's; record it into a new site of its own, with its dev build
# beside it and a front page (record_run.py --dev-build), left in build/dev-page/ for the
# workflow's devpage job to push to the restricted itch.io page. false: the same new site, only
# checked. Before anything is published it plays the evaluator on the recorded site
# (tools/check_evaluator.js): a page that doesn't show this run as recorded is never published.
set -euo pipefail
USAGE="usage: record_pages.sh <deploy: true|itch|false> <owner/repo> <branch> <record_run.py args...>"
DEPLOY="${1:?$USAGE}"
REPO="${2:?$USAGE}"
BRANCH="${3:?$USAGE}"
shift 3
HERE="$(cd "$(dirname "$0")" && pwd)"
SLUG="$(printf '%s' "$BRANCH" | tr -c 'A-Za-z0-9._-' '-')"
DEV_URL="https://${REPO%%/*}.github.io/${REPO#*/}/dev/$SLUG/"
SITE="$(mktemp -d)"
PORT=8001

check() {
  python3 -m http.server "$PORT" --directory "$SITE" > /dev/null 2>&1 &
  local server=$!
  sleep 1
  local verdict
  verdict="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["verdict"])' "$SITE/runs/$RUN_ID/run.json")"
  local code=0
  node "$HERE/check_evaluator.js" "http://localhost:$PORT/evaluator/" "$RUN_ID" "$verdict" || code=$?
  kill "$server"
  return "$code"
}

RUN_ID=""
args=("$@")
for i in "${!args[@]}"; do
  [ "${args[$i]}" = "--run-id" ] && RUN_ID="${args[$((i + 1))]}"
done
[ -n "$RUN_ID" ] || { echo "pass --run-id" >&2; exit 1; }

if [ "$DEPLOY" != "true" ]; then
  python3 "$HERE/record_run.py" "$SITE" --repo "$REPO" --branch "$BRANCH" --dev-build build/web "$@"
  check
  if [ "$DEPLOY" = "itch" ]; then
    rm -rf build/dev-page && mkdir -p build && cp -r "$SITE" build/dev-page
    echo "Run $RUN_ID recorded and checked, in build/dev-page/ for the restricted itch.io page."
  else
    echo "Not deploying: run $RUN_ID recorded and checked, not published."
  fi
  exit 0
fi

URL="https://x-access-token:${GITHUB_TOKEN:?set GITHUB_TOKEN}@github.com/$REPO.git"
for attempt in 1 2 3 4; do
  rm -rf "$SITE" && mkdir -p "$SITE"
  if git ls-remote --exit-code --heads "$URL" gh-pages > /dev/null; then
    git clone -q --depth 1 --branch gh-pages "$URL" "$SITE"
  else
    git init -q -b gh-pages "$SITE" && git -C "$SITE" remote add origin "$URL"
  fi
  python3 "$HERE/record_run.py" "$SITE" --repo "$REPO" --branch "$BRANCH" --dev-url "$DEV_URL" "$@"
  touch "$SITE/.nojekyll"
  check
  git -C "$SITE" add -A
  git -C "$SITE" -c user.name="github-actions[bot]" -c user.email="41898282+github-actions[bot]@users.noreply.github.com" \
    commit -q -m "Run $RUN_ID of $BRANCH, for the evaluator" || true
  # Another run may have pushed meanwhile: start again from its result.
  if git -C "$SITE" push -q origin gh-pages; then
    echo "https://${REPO%%/*}.github.io/${REPO#*/}/evaluator/#run=$RUN_ID"
    exit 0
  fi
  sleep $((attempt * 5))
done
echo "could not push to gh-pages" >&2
exit 1
