#!/usr/bin/env bash
# Check that $GODOT (default: godot on PATH) is the pinned Godot (rule 7): the Linux
# binary from the official 4.8-stable zip, by version and by the SHA-512 that
# tools/get_godot.sh checks against the release's SHA512-SUMS.txt. CI runs it before
# any test: in Ludwright's own job, and in every game's (.github/workflows/game.yml).
#   tools/check_godot.sh
set -euo pipefail
GODOT="${GODOT:-godot}"
EXPECTED_VERSION="4.8.stable.official.6b1d9928d"
EXPECTED_SHA512="6d85ecb672228d38d829077729121e6f353bc1fefba60009524afcb833093b4a1f73ff27de118998f82fc2ae1c5a718fbfce3493f61ff1ac277c3714dcee7ee7"
version="$("$GODOT" --version 2>/dev/null | tail -1)"
sha="$(sha512sum "$(command -v "$GODOT")" | cut -d' ' -f1)"
echo "Godot $version"
[ "$version" = "$EXPECTED_VERSION" ] || { echo "expected Godot $EXPECTED_VERSION" >&2; exit 1; }
[ "$sha" = "$EXPECTED_SHA512" ] || { echo "the Godot binary's SHA-512 does not match the official 4.8 build" >&2; exit 1; }
