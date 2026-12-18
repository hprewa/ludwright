#!/usr/bin/env bash
# Push each game's web build (build/web/<game>/) to its itch.io page with butler,
# then wait until itch.io serves that build. A game opts in with a one-line file,
# games/<game>/itch_target, holding its page as <user>/<game> (from its URL,
# https://<user>.itch.io/<game>). Builds go to the html5 channel, tagged with the
# commit, so the live prod build can be traced to the merge that made it.
#   BUTLER_API_KEY=... tools/push_itch.sh <commit>   push and confirm (main only)
#   tools/push_itch.sh --check                       check the targets and builds, no network
set -euo pipefail
cd "$(dirname "$0")/.."
MODE="${1:?usage: tools/push_itch.sh <commit> | --check}"

targets=(games/*/itch_target)
[ -e "${targets[0]}" ] || { echo "no game has an itch_target file" >&2; exit 1; }

for file in "${targets[@]}"; do
  game="$(basename "$(dirname "$file")")"
  target="$(tr -d '[:space:]' < "$file")"
  [[ "$target" =~ ^[a-z0-9_-]+/[a-z0-9_-]+$ ]] || { echo "$file: expected <user>/<game>, got '$target'" >&2; exit 1; }
  [ -s "build/web/$game/index.html" ] || { echo "no web build for $game in build/web/$game" >&2; exit 1; }
  if [ "$MODE" = "--check" ]; then
    echo "$game -> https://${target%%/*}.itch.io/${target#*/} (html5)"
    continue
  fi

  [ -n "${BUTLER_API_KEY:-}" ] || { echo "BUTLER_API_KEY is not set: add it as a GitHub Actions secret" >&2; exit 1; }
  butler push "build/web/$game" "$target:html5" --userversion "$MODE"
  # itch.io processes a build after upload; wait until this commit is the live one.
  # butler status fills the VERSION column (our --userversion) only for a build
  # whose processing has completed, so the commit showing there means it is live.
  for i in $(seq 1 30); do
    status="$(butler status "$target:html5")"
    if echo "$status" | grep -Eq "\|[[:space:]]*$MODE[[:space:]]*\|"; then
      echo "$status"
      echo "prod: https://${target%%/*}.itch.io/${target#*/} serves $MODE"
      continue 2
    fi
    sleep 10
  done
  echo "$status" >&2
  echo "itch.io is not serving $MODE for $target" >&2
  exit 1
done
