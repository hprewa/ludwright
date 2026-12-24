#!/usr/bin/env bash
# Push a folder to an itch.io page with butler, then wait until itch.io serves it: by
# default prod, the web build in build/web/, to the page ludwright.json names as "itch",
# as <user>/<game> (python3 tools/game.py get itch). The game workflow's devpage job
# pushes a private repo's dev page the same way: the site tools/record_pages.sh made, to
# the restricted page "dev_itch" names. Builds go to the html5 channel, tagged with the
# commit, so the live build can be traced to the commit that made it. Run from the game
# repo's root, with BUTLER_API_KEY set. It ends "<label>: <page> serves <commit>".
#   BUTLER_API_KEY=... tools/push_itch.sh <user>/<game> <commit> [<folder> <label>]
set -euo pipefail
USAGE="usage: push_itch.sh <user>/<game> <commit> [<folder> <label>]"
TARGET="${1:?$USAGE}"
COMMIT="${2:?$USAGE}"
FOLDER="${3:-build/web}"
LABEL="${4:-prod}"
[[ "$TARGET" =~ ^[a-z0-9_-]+/[a-z0-9_-]+$ ]] || { echo "expected <user>/<game>, got '$TARGET'" >&2; exit 1; }
[ -s "$FOLDER/index.html" ] || { echo "no index.html in $FOLDER" >&2; exit 1; }
[ -n "${BUTLER_API_KEY:-}" ] || { echo "BUTLER_API_KEY is not set: add it as a GitHub Actions secret" >&2; exit 1; }

butler push "$FOLDER" "$TARGET:html5" --userversion "$COMMIT"
# itch.io processes a build after upload; wait until this commit is the live one.
# butler status fills the VERSION column (our --userversion) only for a build
# whose processing has completed, so the commit showing there means it is live.
for _ in $(seq 1 30); do
  status="$(butler status "$TARGET:html5")"
  if grep -Eq "\|[[:space:]]*${COMMIT}[[:space:]]*\|" <<< "$status"; then
    echo "$status"
    echo "$LABEL: https://${TARGET%%/*}.itch.io/${TARGET#*/} serves $COMMIT"
    exit 0
  fi
  sleep 10
done
echo "$status" >&2
echo "itch.io is not serving $COMMIT for $TARGET" >&2
exit 1
