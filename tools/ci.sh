#!/usr/bin/env bash
# What CI runs on every branch, inside the godot-ci image. Also runs locally:
#   GODOT=$(tools/get_godot.sh) tools/ci.sh
# Leaves results/results.jsonl and results/logs/ for the run's artifact.
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT="${GODOT:-godot}"
export GODOT

# Pinned version (rule 7): the Linux binary from the official 4.8-stable zip,
# whose SHA-512 tools/get_godot.sh checks against the release's SHA512-SUMS.txt.
EXPECTED_VERSION="4.8.stable.official.6b1d9928d"
EXPECTED_SHA512="6d85ecb672228d38d829077729121e6f353bc1fefba60009524afcb833093b4a1f73ff27de118998f82fc2ae1c5a718fbfce3493f61ff1ac277c3714dcee7ee7"
version="$("$GODOT" --version 2>/dev/null | tail -1)"
sha="$(sha512sum "$(command -v "$GODOT")" | cut -d' ' -f1)"
echo "Godot $version"
[ "$version" = "$EXPECTED_VERSION" ] || { echo "expected Godot $EXPECTED_VERSION" >&2; exit 1; }
[ "$sha" = "$EXPECTED_SHA512" ] || { echo "the Godot binary's SHA-512 does not match the official 4.8 build" >&2; exit 1; }
echo "Python $(python3 --version)"

echo "== The runner's own tests"
python3 -m unittest discover tests -v 2>&1 | grep -v '^{'

echo "== The probes and the demo, through the runner"
rm -f results/results.jsonl
status=0
python3 -m runner.run spikes/probe.gd || status=1
python3 -m runner.run spikes/input_probe.gd || status=1
python3 -m runner.run contract/demo_test.gd --project games/contract_demo || status=1
exit $status
