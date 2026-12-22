#!/usr/bin/env bash
# Ludwright's own checks, which CI runs on every branch in the godot-ci image: the
# pinned Godot, the tests of the runner and the tools, then the probes through the
# runner, every module against its slot's contract (tools/modules.py), the failure
# fingerprints' schema against its lists (tools/fingerprints.py), and the scout's reports
# (tools/scout.py). Among the tests: the fixture game repo (tests/fixtures/game_repo), run
# the way the game workflow (.github/workflows/game.yml) runs a game's, and the check that
# this repo holds no game. Runs locally too:
#   GODOT=$(tools/get_godot.sh) tools/ci.sh
# Leaves results/results.jsonl and results/logs/ for the run's artifact.
set -euo pipefail
cd "$(dirname "$0")/.."
GODOT="${GODOT:-godot}"
export GODOT
tools/check_godot.sh
python3 --version

echo "== The tests of the runner and the tools"
# None of them shares a failure fingerprint: the games they make send nowhere, and those of
# tests/test_fingerprints.py, which turn sharing back on, send to a stand-in endpoint of its own.
LUDWRIGHT_TELEMETRY=off python3 -m unittest discover tests -v 2>&1 | grep -v '^{'

echo "== Every module against its slot's contract"
python3 tools/modules.py check

echo "== The failure fingerprints' schema, written from its lists"
python3 tools/fingerprints.py schema --check

echo "== The scout's reports"
python3 tools/scout.py check

echo "== DECISIONS.md only grows at the bottom"
python3 tools/gates.py decisions

echo "== The probes, through the runner"
rm -f results/results.jsonl
status=0
python3 -m runner.run spikes/probe.gd || status=1
python3 -m runner.run spikes/input_probe.gd || status=1
exit $status
