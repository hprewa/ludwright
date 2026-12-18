#!/usr/bin/env bash
# Export every game that has an export_presets.cfg with Godot's single-threaded
# Web preset, to build/web/<game>/index.html, plus build/web/index.html listing
# them. Needs Godot 4.8 with its export templates (the godot-ci image has them).
#   tools/export_web.sh [branch] [commit]
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT="${GODOT:-godot}"
BRANCH="${1:-$(git rev-parse --abbrev-ref HEAD)}"
COMMIT="${2:-$(git rev-parse --short HEAD)}"
OUT="$PWD/build/web"
rm -rf "$OUT" && mkdir -p "$OUT"

links=""
for preset in games/*/export_presets.cfg; do
  game="$(basename "$(dirname "$preset")")"
  dir="$(dirname "$preset")"
  mkdir -p "$OUT/$game"
  "$GODOT" --headless --path "$dir" --import > "$OUT/$game.import.log" 2>&1
  code=0
  "$GODOT" --headless --path "$dir" --export-release "Web" "$OUT/$game/index.html" > "$OUT/$game.export.log" 2>&1 || code=$?
  # The godot-ci image has no fontconfig; Godot reports that as an error, but a
  # web export does not use system fonts.
  errors="$(grep "ERROR" "$OUT/$game.export.log" | grep -v "Unable to load fontconfig" || true)"
  if [ "$code" -ne 0 ] || [ -n "$errors" ] || [ ! -s "$OUT/$game/index.pck" ] || [ ! -s "$OUT/$game/index.wasm" ]; then
    cat "$OUT/$game.export.log" >&2
    echo "export of $game failed" >&2
    exit 1
  fi
  rm "$OUT/$game.import.log" "$OUT/$game.export.log"
  echo "exported $game"
  links="$links<li><a href=\"$game/\">$game</a></li>"
done

cat > "$OUT/index.html" <<HTML
<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Ludwright dev build: $BRANCH</title>
<style>body{font:16px/1.5 system-ui,sans-serif;max-width:40rem;margin:3rem auto;padding:0 1rem}code{background:#eee;padding:0 .3em}</style>
</head><body>
<h1>Ludwright dev build</h1>
<p>Branch <code>$BRANCH</code>, commit <code>$COMMIT</code>, built $(date -u +"%Y-%m-%d %H:%M UTC").</p>
<ul>$links</ul>
</body></html>
HTML
