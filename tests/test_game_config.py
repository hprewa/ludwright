"""ludwright.json: how a game repo tells Ludwright's CI where its game, tests and itch.io page are.

tools/game.py reads it, and runs the game's tests. These tests plant good and bad configs,
read this repo's own config, and run a game repo that is not Ludwright: the demo copied into
a temporary repo with Ludwright's contract beside it in .ludwright/, the way the game workflow
(.github/workflows/game.yml) lays a game repo out. That last test needs Godot 4.8 (GODOT).
"""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.game import ConfigError, load

REPO = Path(__file__).resolve().parent.parent
GAME_PY = REPO / "tools" / "game.py"
WEB_PRESET = '[preset.0]\n\nname="Web"\nplatform="Web"\n'
GOOD = {
    "game": "game",
    "tests": ["tests/game_test.gd"],
    "web_tests": ["tests/game_web.js"],
    "itch": "https://you.itch.io/your-game",
}


class GameConfigTest(unittest.TestCase):
    def repo(self, config=GOOD):
        """A minimal game repo: a game folder, one test of each kind, and `config` as ludwright.json."""
        root = Path(tempfile.mkdtemp(prefix="ludwright-game-"))
        self.addCleanup(shutil.rmtree, root)
        (root / "game").mkdir()
        (root / "game" / "project.godot").write_text("")
        (root / "game" / "export_presets.cfg").write_text(WEB_PRESET)
        (root / "tests").mkdir()
        (root / "tests" / "game_test.gd").write_text("extends SceneTree\n")
        (root / "tests" / "game_web.js").write_text("module.exports = async () => {};\n")
        if config is not None:
            (root / "ludwright.json").write_text(config if isinstance(config, str) else json.dumps(config))
        return root

    def problem(self, root):
        with self.assertRaises(ConfigError) as caught:
            load(root)
        return str(caught.exception)

    def test_good_config(self):
        config = load(self.repo())
        self.assertEqual(config, {
            "game": "game",
            "tests": ["tests/game_test.gd"],
            "web_tests": ["tests/game_web.js"],
            "itch": "you/your-game",
            "page": "https://you.itch.io/your-game",
        })

    def test_itch_is_optional_and_paths_are_tidied(self):
        config = load(self.repo({**GOOD, "game": "./game/", "itch": None}))
        self.assertEqual((config["game"], config["itch"], config["page"]), ("game", "", ""))
        config = load(self.repo({k: v for k, v in GOOD.items() if k != "itch"}))
        self.assertEqual(config["itch"], "")
        self.assertEqual(load(self.repo({**GOOD, "itch": "https://you.itch.io/your-game/"}))["page"],
                         "https://you.itch.io/your-game")

    def test_planted_mistakes_are_explained(self):
        cases = {
            "no ludwright.json": None,
            "not valid JSON": '{"game": "game",',
            "must be a JSON object": "[]",
            "unknown field 'itch_page'": {**GOOD, "itch_page": "x"},
            "'game' is missing": {k: v for k, v in GOOD.items() if k != "game"},
            "inside the repo": {**GOOD, "game": "../elsewhere"},
            "inside the repo ": {**GOOD, "game": "/home/you/game"},
            "no project.godot": {**GOOD, "game": "tests"},
            "'tests' is missing": {k: v for k, v in GOOD.items() if k != "tests"},
            "a list of at least one": {**GOOD, "tests": []},
            "a list of at least one ": {**GOOD, "web_tests": "tests/game_web.js"},
            "not found": {**GOOD, "tests": ["tests/missing_test.gd"]},
            "must be a .gd file": {**GOOD, "tests": ["tests/game_web.js"]},
            "must be a .js file": {**GOOD, "web_tests": ["tests/game_test.gd"]},
            "the page's address": {**GOOD, "itch": "you/your-game"},
            "the page's address ": {**GOOD, "itch": "https://itch.io/your-game"},
            "one line": {**GOOD, "tests": ["tests/game_test.gd\nx=1"]},
        }
        for phrase, config in cases.items():
            with self.subTest(phrase.strip()):
                self.assertIn(phrase.strip(), self.problem(self.repo(config)))

    def test_the_game_needs_a_web_export_preset(self):
        root = self.repo()
        (root / "game" / "export_presets.cfg").unlink()
        self.assertIn("no Web export preset", self.problem(root))
        (root / "game" / "export_presets.cfg").write_text('[preset.0]\n\nname="Linux"\nplatform="Linux"\n')
        self.assertIn("no Web export preset", self.problem(root))

    def test_this_repos_config(self):
        config = load(REPO)
        self.assertEqual(config["game"], "games/contract_demo")
        self.assertEqual(config["tests"], ["contract/demo_test.gd"])
        self.assertEqual(config["web_tests"], ["contract/demo_web.js"])
        self.assertEqual((config["itch"], config["page"]),
                         ("hprewa/ludwright-demo", "https://hprewa.itch.io/ludwright-demo"))

    def test_cli_for_scripts(self):
        root = self.repo({**GOOD, "web_tests": ["tests/game_web.js", "tests/game_web.js"]})
        get = lambda field: subprocess.run([sys.executable, str(GAME_PY), "get", field], cwd=root,
                                           capture_output=True, text=True, check=True).stdout
        self.assertEqual(get("itch"), "you/your-game\n")
        self.assertEqual(get("web_tests"), "tests/game_web.js\ntests/game_web.js\n")
        bad = subprocess.run([sys.executable, str(GAME_PY), "check"], cwd=self.repo({**GOOD, "itch": "x"}),
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("the page's address", bad.stderr)

    def test_a_game_repo_that_is_not_ludwright(self):
        """The demo in a repo of its own: its tests extend ../.ludwright/contract/wright_test.gd."""
        root = self.repo(None)
        shutil.rmtree(root / "game")
        shutil.copytree(REPO / "games" / "contract_demo", root / "game", ignore=shutil.ignore_patterns(".godot"))
        shutil.copytree(REPO / "contract", root / ".ludwright" / "contract")
        demo = (REPO / "contract" / "demo_test.gd").read_text()
        self.assertTrue(demo.startswith('extends "wright_test.gd"\n'))
        demo = demo.replace('extends "wright_test.gd"', 'extends "../.ludwright/contract/wright_test.gd"', 1)
        (root / "tests" / "game_test.gd").write_text(demo)
        # A planted bug in the test's expectations: progress never goes negative.
        (root / "tests" / "wrong_test.gd").write_text(
            demo.replace("state.progress.x > 0, 60", "state.progress.x < 0, 30", 1))
        (root / "ludwright.json").write_text(json.dumps({**GOOD, "tests": ["tests/game_test.gd"]}))

        run = subprocess.run([sys.executable, str(GAME_PY), "test"], cwd=root, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("PASS tests/game_test.gd: START READY PROGRESS COMPLETION", run.stdout)
        record = json.loads((root / "results" / "results.jsonl").read_text())
        self.assertEqual((record["test"], record["project"], record["verdict"]), ("tests/game_test.gd", "game", "PASS"))

        (root / "ludwright.json").write_text(json.dumps({**GOOD, "tests": ["tests/game_test.gd", "tests/wrong_test.gd"]}))
        run = subprocess.run([sys.executable, str(GAME_PY), "test"], cwd=root, capture_output=True, text=True)
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn("FAIL tests/wrong_test.gd: PROGRESS", run.stdout)


if __name__ == "__main__":
    unittest.main()
