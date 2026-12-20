"""Planted bugs (tools/plant.py): each game repo's plants.json, and the check that its hidden tests
catch every plant and that every test fails on at least one.

The fixture game repo has the seven plants the block cards show. The check must pass on it, and
must fail on a plant no test catches, a test no plant makes fail, a plant that says the wrong
thing, and a game whose tests don't pass to begin with. Needs Godot 4.8 for the check.
"""

import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

from tools.plant import PlantError, check, load, plant

REPO = Path(__file__).resolve().parent.parent
FIXTURE = REPO / "tests" / "fixtures" / "game_repo"
GODOT = os.environ.get("GODOT") or shutil.which("godot")
NEVER_WINS = json.loads((FIXTURE / "plants.json").read_text())["never-wins"]


class PlantTest(unittest.TestCase):
    def game_repo(self, plants=None):
        """A copy of the fixture game repo, with `plants` as its plants.json if given."""
        root = Path(tempfile.mkdtemp(prefix="ludwright-plant-test-")) / "repo"
        self.addCleanup(shutil.rmtree, root.parent, True)
        shutil.copytree(FIXTURE, root, ignore=shutil.ignore_patterns(".godot"))
        if plants is not None:
            (root / "plants.json").write_text(json.dumps(plants))
        return root

    def check(self, root):
        return check(root, timeout=15, godot=GODOT, out=lambda line: None)

    def test_the_fixture_lists_its_plants(self):
        plants = load(FIXTURE)
        self.assertEqual(len(plants), 7)
        for name, p in plants.items():
            self.assertTrue(p["block"] and p["breaks"], name)
            if p["caught_by"] == "tests":
                self.assertIn(p["expect"]["verdict"], ("FAIL", "REPLAN"), name)

    def test_a_broken_plants_file_is_explained(self):
        cases = {
            "not JSON": "{",
            "no plants": "{}",
            "a plant missing its text": json.dumps({"x": {"breaks": "b", "file": "f", "old": "o"}}),
            "an unknown catcher": json.dumps({"x": {**NEVER_WINS, "caught_by": "luck"}}),
            "an expected PASS": json.dumps({"x": {**NEVER_WINS, "expect": {"verdict": "PASS"}}}),
        }
        for case, text in cases.items():
            with self.subTest(case):
                root = self.game_repo()
                (root / "plants.json").write_text(text)
                with self.assertRaises(PlantError):
                    load(root)
        with self.assertRaises(PlantError):
            load(self.game_repo().parent)

    def test_planting_edits_one_file_by_exact_text(self):
        root = self.game_repo()
        before = (root / "game" / "main.gd").read_text()
        plant(root, "never-wins")
        self.assertEqual((root / "game" / "main.gd").read_text(), before.replace(NEVER_WINS["old"], NEVER_WINS["new"], 1))

    def test_a_plant_stops_when_the_game_has_changed(self):
        root = self.game_repo()
        main = root / "game" / "main.gd"
        main.write_text(main.read_text().replace('screen = "won"', 'screen = "done"'))
        with self.assertRaises(PlantError):
            plant(root, "never-wins")
        self.assertIn('screen = "done"', main.read_text())
        with self.assertRaises(PlantError):
            plant(root, "no-such-plant")

    @unittest.skipUnless(GODOT, "needs Godot 4.8: set GODOT")
    def test_the_check_passes_on_the_fixture(self):
        self.assertEqual(self.check(self.game_repo()), [])

    @unittest.skipUnless(GODOT, "needs Godot 4.8: set GODOT")
    def test_the_check_fails_on_holes_in_the_tests(self):
        harmless = {"breaks": "a comment changes", "file": "game/main.gd", "old": "extends Node2D\n", "new": "extends Node2D\n# planted\n"}
        config_only = {"breaks": "a missing test", "file": "ludwright.json", "old": '"tests": [', "new": '"tests": ["tests/missing_test.gd", ', "caught_by": "config"}
        cases = {
            "a plant no test catches": ({"harmless": harmless, "never-wins": NEVER_WINS}, "harmless: no test caught it"),
            "a test no plant fails": ({"missing-test": config_only}, "tests/game_test.gd failed on no plant"),
            "a plant that says the wrong thing": ({"never-wins": {**NEVER_WINS, "expect": {"verdict": "REPLAN", "reason": "x"}}}, "never-wins: tests/game_test.gd says FAIL"),
            "a config plant the config check lets through": ({"never-wins": NEVER_WINS, "harmless": {**harmless, "caught_by": "config"}}, "harmless: the config check let it through"),
        }
        for case, (plants, problem) in cases.items():
            with self.subTest(case):
                problems = self.check(self.game_repo(plants))
                self.assertTrue(any(p.startswith(problem) for p in problems), problems)

    @unittest.skipUnless(GODOT, "needs Godot 4.8: set GODOT")
    def test_the_check_needs_the_game_to_pass_first(self):
        root = self.game_repo()
        plant(root, "never-wins")
        problems = self.check(root)
        self.assertEqual(len(problems), 1)
        self.assertIn("every test must pass before plants mean anything", problems[0])


if __name__ == "__main__":
    unittest.main()
