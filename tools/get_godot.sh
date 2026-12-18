#!/usr/bin/env bash
# Download Godot 4.8 stable for Linux x86_64 into .godot-bin/, verify it against the
# release's SHA512-SUMS.txt, and print the binary's path. Safe to run again.
set -euo pipefail
VERSION=4.8-stable
FILE=Godot_v${VERSION}_linux.x86_64.zip
URL=https://github.com/godotengine/godot/releases/download/${VERSION}
DIR="$(cd "$(dirname "$0")/.." && pwd)/.godot-bin"
BIN="$DIR/Godot_v${VERSION}_linux.x86_64"

if [ ! -x "$BIN" ]; then
  mkdir -p "$DIR" && cd "$DIR"
  curl -fsSL -o SHA512-SUMS.txt "$URL/SHA512-SUMS.txt"
  curl -fsSL -o "$FILE" "$URL/$FILE"
  # Match the exact file name: the mono build has its own line.
  grep "  ${FILE}\$" SHA512-SUMS.txt | sha512sum -c - >&2
  unzip -o -q "$FILE" && rm "$FILE"
fi
echo "$BIN"
