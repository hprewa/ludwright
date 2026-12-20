"""Planted bugs (tools/plant.py): each one gives the verdict it promises, on a copy of the fixture.

The block cards (blocks/) show each plant failing in the demo's evaluator; these tests show the
same plants fail the same way here, so a card's run is not a one-off. Needs Godot 4.8 for the
plants the runner catches (see tests/test_runner.py).
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.plant import PLANTS, PlantError, plant

REPO = Path(__file__).resolve().parent.parent
FIXTURE = REPO / "tests" / "fixtures" / "game_repo"
GODOT = os.environ.get("GODOT") or shutil.which("godot")


class PlantTest(unittest.TestCase):
    def game_repo(self):
        root = Path(tempfile.mkdtemp(prefix="ludwright-plant-")) / "repo"
        self.addCleanup(shutil.rmtree, root.parent, True)
        shutil.copytree(FIXTURE, root, ignore=shutil.ignore_patterns(".godot"))
        (root / ".ludwright").symlink_to(REPO)
        return root

    def run_test(self, root, timeout=15):
        """The game's first test through the runner; its record."""
        test = json.loads((root / "ludwright.json").read_text())["tests"][0]
        results = root / "results.jsonl"
        subprocess.run([sys.executable, str(REPO / "runner" / "run.py"), test, "--project", "game",
                        "--timeout", str(timeout), "--results", str(results), "--godot", GODOT],
                       cwd=root, capture_output=True, text=True)
        return json.loads(results.read_text().splitlines()[-1])

    def test_every_plant_names_a_block_and_what_ci_says(self):
        for name, p in PLANTS.items():
            self.assertTrue(p["block"] and p["breaks"] and p["reason"], name)
            self.assertIn(p["verdict"], ("FAIL", "REPLAN", "BLOCKED"), name)

    @unittest.skipUnless(GODOT, "needs Godot 4.8: set GODOT")
    def test_the_runner_catches_each_game_and_test_plant(self):
        self.assertEqual(self.run_test(self.game_repo())["verdict"], "PASS")
        for name in ("hang", "unknown-checkpoint", "no-progress-state", "never-wins"):
            with self.subTest(name):
                root = self.game_repo()
                plant(root, name)
                record = self.run_test(root, timeout=5 if name == "hang" else 15)
                self.assertEqual(record["verdict"], PLANTS[name]["verdict"])
                self.assertTrue(record["reason"].startswith(PLANTS[name]["reason"]), record["reason"])

    @unittest.skipUnless(GODOT, "needs Godot 4.8: set GODOT")
    def test_the_web_only_plant_passes_headless(self):
        # Only the browser plays of the dev job can catch it: that is the dev builds' point.
        root = self.game_repo()
        plant(root, "web-only")
        self.assertEqual(self.run_test(root)["verdict"], "PASS")

    def test_the_config_plant_stops_the_tests_job(self):
        root = self.game_repo()
        plant(root, "missing-test")
        run = subprocess.run([sys.executable, ".ludwright/tools/game.py", "check"], cwd=root, capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn("tests/missing_test.gd is not found", run.stderr)

    def test_the_decisions_plant_edits_an_old_line(self):
        root = self.game_repo()
        before = (root / "DECISIONS.md").read_text()
        plant(root, "old-decision-edited")
        after = (root / "DECISIONS.md").read_text()
        self.assertFalse(after.startswith(before))
        self.assertEqual(len(after.splitlines()), len(before.splitlines()))

    def test_a_plant_stops_when_the_game_has_changed(self):
        root = self.game_repo()
        main = root / "game" / "main.gd"
        main.write_text(main.read_text().replace('screen = "won"', 'screen = "done"'))
        with self.assertRaises(PlantError):
            plant(root, "never-wins")
        self.assertIn('screen = "done"', main.read_text())

    def test_an_unknown_plant(self):
        with self.assertRaises(PlantError):
            plant(self.game_repo(), "no-such-plant")


if __name__ == "__main__":
    unittest.main()
