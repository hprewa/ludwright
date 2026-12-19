#!/usr/bin/env bash
# Export one game with Godot's single-threaded Web preset to build/web/index.html,
# and write build/web/build.txt with the branch and commit, so a deploy can be traced
# to the commit that made it. Run from the game repo's root. Needs Godot 4.8 with its
# export templates (the godot-ci image has them).
#   tools/export_web.sh <game folder> [branch] [commit]
set -euo pipefail
GAME="${1:?usage: export_web.sh <game folder> [branch] [commit]}"
BRANCH="${2:-$(git rev-parse --abbrev-ref HEAD)}"
COMMIT="${3:-$(git rev-parse --short HEAD)}"
GODOT="${GODOT:-godot}"
OUT="$PWD/build/web"
rm -rf "$OUT" && mkdir -p "$OUT"

"$GODOT" --headless --path "$GAME" --import > build/import.log 2>&1
code=0
"$GODOT" --headless --path "$GAME" --export-release "Web" "$OUT/index.html" > build/export.log 2>&1 || code=$?
# The godot-ci image has no fontconfig; Godot reports that as an error, but a web
# export does not use system fonts.
errors="$(grep "ERROR" build/export.log | grep -v "Unable to load fontconfig" || true)"
if [ "$code" -ne 0 ] || [ -n "$errors" ] || [ ! -s "$OUT/index.pck" ] || [ ! -s "$OUT/index.wasm" ]; then
  cat build/export.log >&2
  echo "the web export of $GAME failed" >&2
  exit 1
fi
printf 'branch %s\ncommit %s\nbuilt %s\n' "$BRANCH" "$COMMIT" "$(date -u +"%Y-%m-%d %H:%M UTC")" > "$OUT/build.txt"
echo "exported $GAME to build/web, commit $COMMIT"
