#!/usr/bin/env bash
# Export one game for Windows and Linux, 64-bit, to build/desktop/windows/<name>.exe and
# build/desktop/linux/<name>.x86_64, the builds Steam and itch.io's downloads take, with
# build/desktop/build.txt naming the branch and commit. <name> is the project's name, as a
# file name. A game with its own "Linux" or "Windows Desktop" preset in export_presets.cfg
# is exported with it; for each it lacks, Ludwright's (tools/desktop_presets.cfg) is added
# for the export only, and the game's file is put back as it was. Then the Linux build boots
# headless for 300 frames: it must exit cleanly, report no error or warning, and publish
# the state contract's START fields (contract/CONTRACT.md). Run from the game repo's root.
# Needs Godot 4.8 with its Linux and Windows release templates (the godot-ci image has them).
#   tools/export_desktop.sh <game folder> [branch] [commit]
set -euo pipefail
GAME="${1:?usage: export_desktop.sh <game folder> [branch] [commit]}"
BRANCH="${2:-$(git rev-parse --abbrev-ref HEAD)}"
COMMIT="${3:-$(git rev-parse --short HEAD)}"
GODOT="${GODOT:-godot}"
HERE="$(cd "$(dirname "$0")" && pwd)"
OUT="$PWD/build/desktop"
PRESETS="$GAME/export_presets.cfg"
rm -rf "$OUT" && mkdir -p "$OUT/windows" "$OUT/linux"
[ -f "$PRESETS" ] || { echo "no export_presets.cfg in $GAME" >&2; exit 1; }

cp "$PRESETS" "$OUT/presets.orig"
trap 'cp "$OUT/presets.orig" "$PRESETS"; rm -f "$OUT/presets.orig"' EXIT
# Add Ludwright's preset for each platform the game has none for, numbered after the game's own.
python3 - "$PRESETS" "$HERE/desktop_presets.cfg" <<'PY'
import re, sys
path, ours = sys.argv[1], open(sys.argv[2]).read()
text = open(path).read()
have = set(re.findall(r'^platform="([^"]+)"', text, re.M))
n = max([int(i) for i in re.findall(r"^\[preset\.(\d+)\]", text, re.M)] or [-1])
blocks = re.split(r"\n(?=\[preset\.N\d\]\n)", ours)[1:]
for block in blocks:
    if re.search(r'^platform="([^"]+)"', block, re.M)[1] in have:
        continue
    n += 1
    key = re.search(r"\[preset\.(N\d)\]", block)[1]
    text = text.rstrip("\n") + "\n\n" + block.replace(f"preset.{key}", f"preset.{n}").rstrip("\n") + "\n"
open(path, "w").write(text)
PY
name_of() {  # the game's preset name for a platform
  python3 - "$PRESETS" "$1" <<'PY'
import re, sys
text, platform = open(sys.argv[1]).read(), sys.argv[2]
for block in re.split(r"\n(?=\[preset\.\d+\]\n)", text):
    if re.search(rf'^platform="{re.escape(platform)}"', block, re.M):
        print(re.search(r'^name="([^"]*)"', block, re.M)[1]); break
PY
}
NAME="$(sed -n 's/^config\/name="\(.*\)"$/\1/p' "$GAME/project.godot" | head -1 | tr -c 'A-Za-z0-9._-' '-' | sed 's/-*$//')"
NAME="${NAME:-game}"

# Godot reports a missing fontconfig as an error in the godot-ci image; exports don't use it.
errors_in() { grep -E "ERROR|WARNING" "$1" | grep -v "Unable to load fontconfig" || true; }
"$GODOT" --headless --path "$GAME" --import > "$OUT/import.log" 2>&1
for target in "Windows Desktop:windows/$NAME.exe" "Linux:linux/$NAME.x86_64"; do
  platform="${target%%:*}" file="$OUT/${target#*:}"
  log="$OUT/export-${platform%% *}.log"
  code=0
  "$GODOT" --headless --path "$GAME" --export-release "$(name_of "$platform")" "$file" > "$log" 2>&1 || code=$?
  if [ "$code" -ne 0 ] || [ -n "$(errors_in "$log")" ] || [ ! -s "$file" ]; then
    cat "$log" >&2
    echo "the $platform export of $GAME failed" >&2
    exit 1
  fi
done

# Boot the Linux build headless and read the state it publishes.
state="$OUT/boot-state.json"
rm -f "$state"
code=0
WRIGHT_STATE="$state" timeout 120 "$OUT/linux/$NAME.x86_64" --headless --quit-after 300 > "$OUT/boot.log" 2>&1 || code=$?
if [ "$code" -ne 0 ] || [ -n "$(errors_in "$OUT/boot.log")" ]; then
  cat "$OUT/boot.log" >&2
  echo "the Linux build of $GAME did not boot cleanly (exit $code)" >&2
  exit 1
fi
python3 - "$state" <<'PY' || { echo "the Linux build of $GAME published no START state" >&2; exit 1; }
import json, sys
s = json.load(open(sys.argv[1]))
types = {"contract": (int, float), "frame": (int, float), "screen": str, "session_active": bool,
         "input_enabled": bool, "progress": dict, "controls": dict}
missing = [k for k, t in types.items() if not isinstance(s.get(k), t)]
if missing:
    sys.exit(f"wrong or missing: {', '.join(missing)}")
PY
rm -f "$OUT"/*.log "$state"
printf 'branch %s\ncommit %s\nbuilt %s\n' "$BRANCH" "$COMMIT" "$(date -u +"%Y-%m-%d %H:%M UTC")" > "$OUT/build.txt"
echo "exported $GAME for Windows and Linux to build/desktop, commit $COMMIT"
echo "the Linux build boots and publishes START"
