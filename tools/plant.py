"""Planted bugs: known mistakes put in a game on purpose, to show its tests (and Ludwright's other
blocks) catch them. Rule 6: a test must fail first.

Each game repo lists its plants in plants.json, at its root, next to ludwright.json:

    {
      "never-wins": {
        "breaks": "the box reaches the goal but the game never says you won",
        "file": "game/main.gd",              the file it edits, from the repo's root
        "old": "\\t\\t\\tscreen = \\"won\\"\\n",     exact text, replaced once
        "new": "\\t\\t\\tpass\\n",
        "caught_by": "tests",                tests (the default), config, web or gates
        "expect": {"verdict": "FAIL", "reason": "COMPLETION not reached"},   optional
        "block": "evaluator"                 optional: the Ludwright block card that shows it
      }
    }

caught_by says what catches it: the hidden tests, the ludwright.json check, the browser plays
of the dev job, or the DECISIONS.md gate. `expect` is what the first hidden test that doesn't
pass says: its verdict, and the start of its reason.

Run from the game repo's root:

    python3 .ludwright/tools/plant.py --list           the plants
    python3 .ludwright/tools/plant.py <name>           plant one in the working tree; commit it on a
                                                       branch of its own and never merge it
    python3 .ludwright/tools/plant.py check            every plant against the hidden tests, each
                                                       on a fresh copy of the repo; needs Godot

`check` passes when the hidden tests all pass on the game as it is, every plant caught by the
tests or the config check is caught (and says what it expects), and every hidden test fails on
at least one plant, so no test is one that never fails. Plants caught by the web plays or the
DECISIONS.md gate are listed, not run: CI catches those on a branch of their own.
"""

import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
PLANTS = "plants.json"
CAUGHT_BY = ("tests", "config", "web", "gates")
SKIP = {".git", ".godot", ".ludwright", "results", "build", "web", "node_modules"}


class PlantError(Exception):
    pass


def load(repo="."):
    """The game repo's plants, checked: {name: plant}."""
    path = Path(repo) / PLANTS
    if not path.is_file():
        raise PlantError(f"no {PLANTS} in {Path(repo).resolve()}: a game repo lists its planted bugs there")
    try:
        plants = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        raise PlantError(f"{PLANTS} is not valid JSON: {e}") from None
    if not isinstance(plants, dict) or not plants:
        raise PlantError(f"{PLANTS} must be a JSON object of plants, by name")
    for name, p in plants.items():
        missing = [k for k in ("breaks", "file", "old", "new") if not isinstance(p.get(k), str)]
        if missing:
            raise PlantError(f"{PLANTS}: {name} needs {', '.join(missing)}")
        if p.setdefault("caught_by", "tests") not in CAUGHT_BY:
            raise PlantError(f"{PLANTS}: {name}'s caught_by is {p['caught_by']!r}, not one of {', '.join(CAUGHT_BY)}")
        if p.get("expect") and p["expect"].get("verdict") not in ("FAIL", "REPLAN", "BLOCKED"):
            raise PlantError(f"{PLANTS}: {name}'s expected verdict must be FAIL, REPLAN or BLOCKED")
    return plants


def plant(repo, name, plants=None):
    """Plant `name` in the game repo at repo; returns the file it changed."""
    plants = plants or load(repo)
    if name not in plants:
        raise PlantError(f"no plant {name!r}: {', '.join(plants)}")
    p = plants[name]
    path = Path(repo) / p["file"]
    text = path.read_text() if path.is_file() else ""
    if p["old"] not in text:
        raise PlantError(f"{p['file']}: the text this plant changes isn't there, so the game has changed: {p['old']!r}")
    path.write_text(text.replace(p["old"], p["new"], 1))
    return path


def _copy(repo):
    """A fresh copy of the game repo, with Ludwright beside it as its tests expect."""
    root = Path(tempfile.mkdtemp(prefix="ludwright-plant-")) / "repo"
    shutil.copytree(repo, root, ignore=lambda d, names: [n for n in names if n in SKIP])
    (root / ".ludwright").symlink_to(LUDWRIGHT)
    return root


def _run(root, timeout, godot):
    """Every hidden test of the repo at root, or the config error that stops them: (records, error)."""
    sys.path.insert(0, str(LUDWRIGHT))
    from runner.run import run_test
    from tools.game import ConfigError, load as load_config
    try:
        config = load_config(root)
    except ConfigError as e:
        return [], str(e)
    # Each record named by its path in ludwright.json: the copies live in different folders.
    return [{**run_test(root / t, root / config["game"], timeout=timeout, godot=godot, logs_dir=root / "results" / "logs"),
             "test": t} for t in config["tests"]], None


def check(repo=".", timeout=60, godot=None, out=print):
    """Run every plant; returns the problems, empty when the tests catch what they should."""
    repo = Path(repo)
    plants = load(repo)
    problems, failed_on = [], {}

    root = _copy(repo)
    try:
        records, error = _run(root, timeout, godot)
    finally:
        shutil.rmtree(root.parent, ignore_errors=True)
    if error or not records:
        return [f"the game as it is: {error or 'no hidden tests'}"]
    for r in records:
        failed_on[r["test"]] = []
        if r["verdict"] != "PASS":
            problems.append(f"the game as it is: {r['test']} is {r['verdict']}, {r['reason']}: every test must pass before plants mean anything")
    out(f"as it is: {len(records)} tests, {sum(r['verdict'] == 'PASS' for r in records)} pass")
    if problems:
        return problems

    for name, p in plants.items():
        if p["caught_by"] in ("web", "gates"):
            out(f"{name}: not run here; {'the browser plays catch' if p['caught_by'] == 'web' else 'the DECISIONS.md gate catches'} it in CI")
            continue
        root = _copy(repo)
        try:
            plant(root, name, plants)
            records, error = _run(root, timeout, godot)
        except PlantError as e:
            problems.append(f"{name}: {e}")
            continue
        finally:
            shutil.rmtree(root.parent, ignore_errors=True)
        if p["caught_by"] == "config":
            if error:
                out(f"{name}: caught by the config check: {error}")
            else:
                problems.append(f"{name}: the config check let it through")
            continue
        if error:
            problems.append(f"{name}: stopped the config check, not the tests ({error}); mark it caught_by config")
            continue
        caught = [r for r in records if r["verdict"] != "PASS"]
        for r in caught:
            failed_on.setdefault(r["test"], []).append(name)
        if not caught:
            problems.append(f"{name}: no test caught it ({p['breaks']})")
            continue
        first, want = caught[0], p.get("expect") or {}
        out(f"{name}: caught by {', '.join(r['test'] for r in caught)}; {first['verdict']} {first['reason']}")
        if want and (first["verdict"] != want["verdict"] or not (first["reason"] or "").startswith(want.get("reason", ""))):
            problems.append(f"{name}: {first['test']} says {first['verdict']} {first['reason']!r}, "
                            f"not {want['verdict']} {want.get('reason', '')!r}...")
    for test, names in failed_on.items():
        if not names:
            problems.append(f"{test} failed on no plant: plant a bug it should catch, or it may be a test that never fails")
    return problems


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("name", nargs="?", help="a plant to put in the working tree, or check")
    a.add_argument("--list", action="store_true")
    a.add_argument("--timeout", type=float, default=60, help="seconds per test run, for check (default 60)")
    args = a.parse_args(argv)
    try:
        plants = load()
        if args.list or not args.name:
            for name, p in plants.items():
                expect = p.get("expect") or {}
                says = f"; {expect['verdict']}: {expect.get('reason', '')}..." if expect else ""
                print(f"{name:20} caught by {p['caught_by']:7} {p['breaks']}{says}")
            return 0
        if args.name == "check":
            problems = check(".", args.timeout, os.environ.get("GODOT"))
            for problem in problems:
                print(f"PLANTS FAILED {problem}")
            print("Every plant is caught, and every test fails on one." if not problems else f"{len(problems)} problems.")
            return 1 if problems else 0
        path = plant(Path.cwd(), args.name, plants)
    except PlantError as e:
        sys.exit(str(e))
    print(f"planted {args.name} in {path.relative_to(Path.cwd())}: {plants[args.name]['breaks']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
