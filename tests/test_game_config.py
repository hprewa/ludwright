"""ludwright.json: how a game repo tells Ludwright's CI where its game, tests and itch.io page are.

tools/game.py reads it, and runs the game's tests. These tests plant good and bad configs,
read the config of Ludwright's fixture game repo (tests/fixtures/game_repo), and run that repo
from outside Ludwright: copied to a temporary folder with Ludwright beside it in .ludwright/,
the way the game workflow (.github/workflows/game.yml) lays a game repo out. That last test
needs Godot 4.8 (GODOT).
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
FIXTURE = REPO / "tests" / "fixtures" / "game_repo"
WEB_PRESET = '[preset.0]\n\nname="Web"\nplatform="Web"\n'
GOOD = {
    "game": "game",
    "tests": ["tests/game_test.gd"],
    "web_tests": ["tests/game_web.js"],
    "itch": "https://you.itch.io/your-game",
}
# The developer choices, each at its default (SPEC.md, "Developer choices").
DEFAULTS = {"dimension": "2D", "art": "AI plus packs", "animation": "frame-by-frame", "lighting": "2D lights",
            "platform": "web", "rigor": "light", "mode": "build it for me", "team": "solo",
            "guidance": "explain every block", "share fingerprints": "on"}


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
            "dev_itch": "",
            "dev_page": "",
            "pending": None,
            "person": None,
            "choices": None,
            "modules": {},
        })

    def test_the_person_and_their_choices(self):
        # Onboarding (stage 0) writes who makes the game, by a handle, and their developer choices.
        config = load(self.repo({**GOOD, "person": "pixel-fox_7", "choices": {**DEFAULTS, "guidance": "brief",
                                                                              "art": "human artist"}}))
        self.assertEqual(config["person"], "pixel-fox_7")
        self.assertEqual(config["choices"], {**DEFAULTS, "guidance": "brief", "art": "human artist"})
        # Art, animation and lighting apply from stage 5, so each of their 2D options is fine now. A
        # pre-rendered 3D character ends as frames in the 2D game, so it is one of them.
        for choice, option in [("art", "a mix"), ("animation", "cut-out rig"), ("animation", "pre-rendered 3D"),
                               ("lighting", "flat")]:
            self.assertEqual(load(self.repo({**GOOD, "choices": {**DEFAULTS, choice: option}}))["choices"][choice],
                             option)
        run = subprocess.run([sys.executable, str(GAME_PY), "check"], capture_output=True, text=True,
                             cwd=self.repo({**GOOD, "person": "pixelfox", "choices": {**DEFAULTS, "guidance": "brief"}}))
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("  person     pixelfox\n  choices    the defaults, but guidance: brief\n", run.stdout)
        run = subprocess.run([sys.executable, str(GAME_PY), "check"], capture_output=True, text=True,
                             cwd=self.repo({**GOOD, "choices": DEFAULTS}))
        self.assertIn("  person     none named\n  choices    the defaults\n", run.stdout)
        # A game onboarded before "share fingerprints" was a choice has the other nine, and shares none.
        nine = {name: option for name, option in DEFAULTS.items() if name != "share fingerprints"}
        self.assertEqual(load(self.repo({**GOOD, "choices": nine}))["choices"], nine)
        run = subprocess.run([sys.executable, str(GAME_PY), "check"], capture_output=True, text=True,
                             cwd=self.repo({**GOOD, "choices": nine}))
        self.assertIn("  choices    the defaults, but share fingerprints: not chosen, so none are shared\n", run.stdout)
        run = subprocess.run([sys.executable, str(GAME_PY), "check"], capture_output=True, text=True,
                             cwd=self.repo({**GOOD, "choices": {**DEFAULTS, "share fingerprints": "maybe"}}))
        self.assertEqual(run.returncode, 1)
        self.assertIn("'share fingerprints'", run.stderr)

    def test_pending_tests_are_listed_apart(self):
        # Stage 2 writes a test for each mechanic before it's built, and lists it as pending.
        root = self.repo({**GOOD, "pending": ["tests/later_test.gd"]})
        (root / "tests" / "later_test.gd").write_text("extends SceneTree\n")
        self.assertEqual(load(root)["pending"], ["tests/later_test.gd"])
        self.assertEqual(load(self.repo({**GOOD, "pending": []}))["pending"], [])
        # At stage 2 every test is pending, so "tests" and "web_tests" may be empty then, and only then.
        root = self.repo({**GOOD, "tests": [], "web_tests": [], "pending": ["tests/later_test.gd"]})
        (root / "tests" / "later_test.gd").write_text("extends SceneTree\n")
        config = load(root)
        self.assertEqual((config["tests"], config["web_tests"], config["pending"]), ([], [], ["tests/later_test.gd"]))
        run = subprocess.run([sys.executable, str(GAME_PY), "test"], cwd=root, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("No tests to run yet: 1 is pending, and stages.py tests-first checks it.", run.stdout)

    def test_itch_is_optional_and_paths_are_tidied(self):
        config = load(self.repo({**GOOD, "game": "./game/", "itch": None}))
        self.assertEqual((config["game"], config["itch"], config["page"]), ("game", "", ""))
        config = load(self.repo({k: v for k, v in GOOD.items() if k != "itch"}))
        self.assertEqual(config["itch"], "")
        self.assertEqual(load(self.repo({**GOOD, "itch": "https://you.itch.io/your-game/"}))["page"],
                         "https://you.itch.io/your-game")

    def test_a_private_repos_dev_page_is_optional_and_a_page_of_its_own(self):
        # A private repo's dev builds and run pages go to a restricted itch.io page instead of GitHub Pages,
        # which is public whatever the repo's visibility.
        config = load(self.repo({**GOOD, "dev_itch": "https://you.itch.io/your-game-dev/"}))
        self.assertEqual((config["dev_itch"], config["dev_page"]), ("you/your-game-dev", "https://you.itch.io/your-game-dev"))
        self.assertEqual((config["itch"], config["page"]), ("you/your-game", "https://you.itch.io/your-game"))
        config = load(self.repo())
        self.assertEqual((config["dev_itch"], config["dev_page"]), ("", ""))
        root = self.repo({**GOOD, "dev_itch": "https://you.itch.io/your-game-dev"})
        for field, value in (("dev_itch", "you/your-game-dev"), ("dev_page", "https://you.itch.io/your-game-dev")):
            got = subprocess.run([sys.executable, str(GAME_PY), "get", field], cwd=root, capture_output=True, text=True)
            self.assertEqual(got.stdout, value + "\n", got.stderr)
        shown = subprocess.run([sys.executable, str(GAME_PY), "check"], cwd=root, capture_output=True, text=True)
        self.assertIn("  dev page   https://you.itch.io/your-game-dev, restricted: a private repo's dev builds and "
                      "run pages", shown.stdout)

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
            "'dev_itch' must be the restricted page's address": {**GOOD, "dev_itch": "you/your-game-dev"},
            "'dev_itch' must be a page of its own, not the prod page 'itch' names": {**GOOD, "dev_itch": GOOD["itch"]},
            "one line": {**GOOD, "tests": ["tests/game_test.gd\nx=1"]},
            "'pending' must be a list": {**GOOD, "pending": "tests/game_test.gd"},
            "in 'pending', tests/later_test.gd is not found": {**GOOD, "pending": ["tests/later_test.gd"]},
            "in 'pending', tests/game_web.js must be a .gd file": {**GOOD, "pending": ["tests/game_web.js"]},
            "tests/game_test.gd is in both 'tests' and 'pending'": {**GOOD, "pending": ["tests/game_test.gd"]},
            "'tests' and 'pending' are both empty": {**GOOD, "tests": [], "web_tests": [], "pending": []},
            "'person' must be the handle": {**GOOD, "person": "Pixel Fox"},
            "'person' must be the handle ": {**GOOD, "person": ""},
            "not a real name": {**GOOD, "person": ["pixelfox"]},
            "'choices' must be an object": {**GOOD, "choices": ["2D"]},
            "'choices' has no 'guidance'": {**GOOD, "choices": {k: v for k, v in DEFAULTS.items() if k != "guidance"}},
            "unknown choice 'colour'": {**GOOD, "choices": {**DEFAULTS, "colour": "blue"}},
            "choice 'platform' is \"web\" or \"desktop\", not 'phone'": {**GOOD, "choices": {**DEFAULTS, "platform": "phone"}},
            "choice 'dimension' can't be \"3D\" yet: Ludwright makes it from Part 9 of its plan. Keep \"2D\" for now":
                {**GOOD, "choices": {**DEFAULTS, "dimension": "3D"}},
            "choice 'mode' can't be \"teach me\" yet: Ludwright makes it from Part 8": {**GOOD, "choices": {**DEFAULTS, "mode": "teach me"}},
            "choice 'platform' can't be \"desktop\" yet: no part of Ludwright's plan makes it yet":
                {**GOOD, "choices": {**DEFAULTS, "platform": "desktop"}},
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

    def test_the_fixtures_config(self):
        self.assertEqual(load(FIXTURE), {
            "game": "game",
            "tests": ["tests/game_test.gd"],
            "web_tests": ["tests/game_web.js"],
            "itch": "",
            "page": "",
            "dev_itch": "",
            "dev_page": "",
            "pending": [],
            "person": None,
            "choices": None,
            "modules": {},
        })

    def test_cli_for_scripts(self):
        root = self.repo({**GOOD, "web_tests": ["tests/game_web.js", "tests/game_web.js"]})
        get = lambda field: subprocess.run([sys.executable, str(GAME_PY), "get", field], cwd=root,
                                           capture_output=True, text=True, check=True).stdout
        self.assertEqual(get("itch"), "you/your-game\n")
        self.assertEqual(get("web_tests"), "tests/game_web.js\ntests/game_web.js\n")
        self.assertEqual(get("pending"), "")  # an empty list prints nothing, so a loop over it runs no times
        bad = subprocess.run([sys.executable, str(GAME_PY), "check"], cwd=self.repo({**GOOD, "itch": "x"}),
                             capture_output=True, text=True)
        self.assertEqual(bad.returncode, 1)
        self.assertIn("the page's address", bad.stderr)

    def test_a_game_repo_that_is_not_ludwright(self):
        """The fixture game repo on its own: its test extends ../.ludwright/contract/wright_test.gd."""
        root = Path(tempfile.mkdtemp(prefix="ludwright-game-")) / "repo"
        self.addCleanup(shutil.rmtree, root.parent)
        shutil.copytree(FIXTURE, root, ignore=shutil.ignore_patterns(".godot"))
        (root / ".ludwright").symlink_to(REPO)
        test = (root / "tests" / "game_test.gd").read_text()
        self.assertTrue(test.startswith('extends "../.ludwright/contract/wright_test.gd"\n'))
        # A planted bug in the test's expectations: progress never goes negative.
        (root / "tests" / "wrong_test.gd").write_text(test.replace("state.progress.x > 0, 60", "state.progress.x < 0, 30", 1))

        run = subprocess.run([sys.executable, ".ludwright/tools/game.py", "test"], cwd=root, capture_output=True, text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("PASS tests/game_test.gd: START READY PROGRESS COMPLETION", run.stdout)
        record = json.loads((root / "results" / "results.jsonl").read_text())
        self.assertEqual((record["test"], record["project"], record["verdict"]), ("tests/game_test.gd", "game", "PASS"))

        (root / "ludwright.json").write_text(json.dumps({**GOOD, "itch": None, "tests": ["tests/game_test.gd", "tests/wrong_test.gd"]}))
        run = subprocess.run([sys.executable, ".ludwright/tools/game.py", "test"], cwd=root, capture_output=True, text=True)
        self.assertEqual(run.returncode, 1, run.stdout + run.stderr)
        self.assertIn("FAIL tests/wrong_test.gd: PROGRESS", run.stdout)

if __name__ == "__main__":
    unittest.main()
