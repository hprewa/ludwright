"""Planted bugs: one per block that a game repo's CI can show failing, to see each block catch it.

Run from the root of a game repo laid out like the demo (hprewa/ludwright-demo) or Ludwright's
fixture (tests/fixtures/game_repo): ludwright.json names the game folder and its tests, and the
game is the contract demo's main.gd.

    python3 .ludwright/tools/plant.py --list      the plants: block, what breaks, what CI says
    python3 .ludwright/tools/plant.py <name>      plant one in the working tree; commit it on a
                                                  branch of its own, push, and open the run in
                                                  the evaluator. Never merge it.

A plant edits one file by exact text. If that text isn't there (the game has changed), it stops
and changes nothing. The block cards (blocks/) link one run of each, recorded in the demo's
evaluator; tests/test_plant.py checks each plant gives the verdict it promises.
"""

import argparse
import json
import sys
from pathlib import Path

# name: block, what it breaks, which file (a ludwright.json key or a path), old text, new text,
# and what CI says: the verdict and the start of its reason in the evaluator.
PLANTS = {
    "hang": {
        "block": "runner",
        "breaks": "the game freezes forever once play starts",
        "file": "game:main.gd",
        "old": "\tframes += 1\n",
        "new": "\tframes += 1\n\twhile frames > 40:\n\t\tpass\n",
        "verdict": "FAIL", "reason": "still running after",
    },
    "unknown-checkpoint": {
        "block": "verdicts",
        "breaks": "the test names a checkpoint the contract doesn't have",
        "file": "test",
        "old": 'checkpoint("COMPLETION"',
        "new": 'checkpoint("FINISHED"',
        "verdict": "REPLAN", "reason": "unknown checkpoint FINISHED",
    },
    "no-progress-state": {
        "block": "state contract",
        "breaks": "the game stops publishing its progress",
        "file": "game:main.gd",
        "old": '\t\t"progress": {"x": snappedf(x, 0.1), "goal_x": GOAL_X},\n',
        "new": "",
        "verdict": "FAIL", "reason": "START not reached",
    },
    "never-wins": {
        "block": "evaluator",
        "breaks": "the box reaches the goal but the game never says you won",
        "file": "game:main.gd",
        "old": '\t\t\tscreen = "won"\n',
        "new": "\t\t\tpass\n",
        "verdict": "FAIL", "reason": "COMPLETION not reached",
    },
    "web-only": {
        "block": "dev builds",
        "breaks": "input is ignored in the web export only; headless, the game still works",
        "file": "game:main.gd",
        "old": 'Input.is_action_pressed("move_right")',
        "new": 'Input.is_action_pressed("move_right") and not OS.has_feature("web")',
        "verdict": "FAIL", "reason": "web, local",
    },
    "old-decision-edited": {
        "block": "CI",
        "breaks": "an old line of DECISIONS.md is rewritten",
        "file": "DECISIONS.md",
        "old": "\n- 20",
        "new": "\n- (rewritten) 20",
        "verdict": "FAIL", "reason": "the tests job failure before any test ran",
    },
    "missing-test": {
        "block": "game repos",
        "breaks": "ludwright.json names a test file that isn't there",
        "file": "ludwright.json",
        "old": '"tests": [',
        "new": '"tests": ["tests/missing_test.gd", ',
        "verdict": "FAIL", "reason": "the tests job failure before any test ran",
    },
}


class PlantError(Exception):
    pass


def target(root, spec):
    """The file a plant edits, in the game repo at root."""
    if spec == "test":
        return root / json.loads((root / "ludwright.json").read_text())["tests"][0]
    if spec.startswith("game:"):
        return root / json.loads((root / "ludwright.json").read_text())["game"] / spec[5:]
    return root / spec


def plant(root, name):
    """Plant `name` in the game repo at root; returns the file it changed."""
    if name not in PLANTS:
        raise PlantError(f"no plant {name!r}: {', '.join(PLANTS)}")
    p = PLANTS[name]
    path = target(Path(root), p["file"])
    text = path.read_text()
    if text.count(p["old"]) < 1:
        raise PlantError(f"{path}: the text this plant changes isn't there, so the game has changed: {p['old']!r}")
    path.write_text(text.replace(p["old"], p["new"], 1))
    return path


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("name", nargs="?")
    a.add_argument("--list", action="store_true")
    args = a.parse_args(argv)
    if args.list or not args.name:
        for name, p in PLANTS.items():
            print(f"{name:20} {p['block']:15} {p['breaks']}; CI says {p['verdict']}: {p['reason']}...")
        return 0
    try:
        path = plant(Path.cwd(), args.name)
    except PlantError as e:
        sys.exit(str(e))
    print(f"planted {args.name} in {path.relative_to(Path.cwd())}: {PLANTS[args.name]['breaks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
