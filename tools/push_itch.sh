#!/usr/bin/env bash
# Push the web build in build/web/ to the game's itch.io page with butler, then wait
# until itch.io serves it. The target is the page ludwright.json names, as
# <user>/<game> (python3 tools/game.py get itch). Builds go to the html5 channel,
# tagged with the commit, so the live prod build can be traced to the merge that
# made it. Run from the game repo's root, with BUTLER_API_KEY set.
#   BUTLER_API_KEY=... tools/push_itch.sh <user>/<game> <commit>
set -euo pipefail
TARGET="${1:?usage: push_itch.sh <user>/<game> <commit>}"
COMMIT="${2:?usage: push_itch.sh <user>/<game> <commit>}"
[[ "$TARGET" =~ ^[a-z0-9_-]+/[a-z0-9_-]+$ ]] || { echo "expected <user>/<game>, got '$TARGET'" >&2; exit 1; }
[ -s build/web/index.html ] || { echo "no web build in build/web" >&2; exit 1; }
[ -n "${BUTLER_API_KEY:-}" ] || { echo "BUTLER_API_KEY is not set: add it as a GitHub Actions secret" >&2; exit 1; }

butler push build/web "$TARGET:html5" --userversion "$COMMIT"
# itch.io processes a build after upload; wait until this commit is the live one.
# butler status fills the VERSION column (our --userversion) only for a build
# whose processing has completed, so the commit showing there means it is live.
for _ in $(seq 1 30); do
  status="$(butler status "$TARGET:html5")"
  if grep -Eq "\|[[:space:]]*${COMMIT}[[:space:]]*\|" <<< "$status"; then
    echo "$status"
    echo "prod: https://${TARGET%%/*}.itch.io/${TARGET#*/} serves $COMMIT"
    exit 0
  fi
  sleep 10
done
echo "$status" >&2
echo "itch.io is not serving $COMMIT for $TARGET" >&2
exit 1
