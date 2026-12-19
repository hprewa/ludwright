#!/usr/bin/env bash
# Ludwright's own checks, which CI runs on every branch in the godot-ci image: the
# pinned Godot, the tests of the runner and the tools, then the probes through the
# runner. The demo is checked like any game, by the game workflow
# (.github/workflows/game.yml). Both run locally:
#   GODOT=$(tools/get_godot.sh) tools/ci.sh
#   GODOT=$(tools/get_godot.sh) python3 tools/game.py test
# Leaves results/results.jsonl and results/logs/ for the run's artifact.
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT="${GODOT:-godot}"
export GODOT
tools/check_godot.sh
python3 --version

echo "== The tests of the runner and the tools"
python3 -m unittest discover tests -v 2>&1 | grep -v '^{'

echo "== The probes, through the runner"
rm -f results/results.jsonl
status=0
python3 -m runner.run spikes/probe.gd || status=1
python3 -m runner.run spikes/input_probe.gd || status=1
exit $status
