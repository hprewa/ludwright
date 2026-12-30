"""A hidden test reads only the state file and reaches START, READY, PROGRESS, COMPLETION.

The fixture game (tests/fixtures/game_repo, a frozen copy of the demo) passes all four.
Each planted bug, applied to a copy of the game, must stop the test at the checkpoint it
breaks, so the test is shown to fail before it is trusted. The fixture is laid out the way
the game workflow lays out a game repo, with Ludwright in .ludwright/. Needs Godot 4.8
(see tests/test_runner.py).
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from runner.run import run_test

REPO = Path(__file__).resolve().parent.parent
FIXTURE = REPO / "tests" / "fixtures" / "game_repo"
ALL = ["START", "READY", "PROGRESS", "COMPLETION"]

NOT_REACHED = "not reached within"
NO_EFFECT = "changed no published value"

# (name, text in main.gd, replacement, checkpoints reached, checkpoint that fails, reason)
PLANTED_BUGS = [
    ("publishes no state", "state.publish(", "print_verbose(", [], "START", NOT_REACHED),
    ("state misses a field", '"session_active": screen == "play",\n', "", [], "START", NOT_REACHED),
    ("input never enabled", '"input_enabled": screen == "play"', '"input_enabled": false', ["START"], "READY", NOT_REACHED),
    ("moves by itself", 'Input.is_action_pressed("move_right")', "true", ["START"], "READY", NOT_REACHED),
    ("ignores the key", 'Input.is_action_pressed("move_right")', "false", ["START", "READY"], "PROGRESS", NO_EFFECT),
    ("never wins", 'screen = "won"', "pass", ["START", "READY", "PROGRESS"], "COMPLETION", NOT_REACHED),
]


class StateContractTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ludwright-test-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        repo = self.tmp / "game_repo"
        shutil.copytree(FIXTURE, repo, ignore=shutil.ignore_patterns(".godot"))
        (repo / ".ludwright").symlink_to(REPO)
        self.game, self.test = repo / "game", repo / "tests" / "game_test.gd"

    def run_demo(self, game):
        return run_test(self.test, game, timeout=60, logs_dir=self.tmp / "logs")

    def test_the_fixtures_use_the_contracts_publisher(self):
        fixtures = REPO / "tests" / "fixtures"
        copies = sorted(fixtures.rglob("wright_state.gd"))
        self.assertEqual([c.relative_to(fixtures).as_posix() for c in copies],
                         ["boat_cat_skeleton/wright_state.gd", "game_repo/game/wright_state.gd",
                          "starter/game/wright_state.gd"])
        for copy in copies:
            self.assertEqual(copy.read_text(), (REPO / "contract" / "wright_state.gd").read_text(), copy)

    def test_demo_reaches_every_checkpoint(self):
        record = self.run_demo(self.game)
        self.assertEqual(record["outcome"], "pass")
        self.assertEqual(record["checkpoints"], ALL)
        self.assertIsNone(record["failed_checkpoint"])
        state = json.loads(Path(record["state"]).read_text())
        self.assertEqual(state["screen"], "won")
        self.assertEqual(state["controls"], {"move_right": ["Right"]})
        self.assertEqual(state["progress"], {"x": 300.0, "goal_x": 300.0})

    def test_a_fast_run_reaches_each_checkpoint_on_the_same_frame(self):
        # A fast run, as the stage checks run pending tests, is the same game frame by frame.
        frames = []
        for fast in (False, True):
            record = run_test(self.test, self.game, timeout=60, logs_dir=self.tmp / "logs", fast=fast)
            self.assertEqual(record["verdict"], "PASS")
            frames.append([ln for ln in Path(record["log"]).read_text().splitlines() if ln.startswith("CHECKPOINT ")])
        self.assertEqual(len(frames[0]), 4)
        self.assertEqual(frames[0], frames[1])

    def test_each_planted_bug_fails_at_its_checkpoint(self):
        for name, old, new, reached, failed, reason in PLANTED_BUGS:
            with self.subTest(name):
                game = self.tmp / name.replace(" ", "_")
                shutil.copytree(self.game, game, ignore=shutil.ignore_patterns(".godot"))
                main = game / "main.gd"
                text = main.read_text()
                self.assertEqual(text.count(old), 1, f"planted bug {name!r} no longer applies")
                main.write_text(text.replace(old, new))
                record = self.run_demo(game)
                self.assertEqual(record["outcome"], "fail")
                self.assertEqual(record["checkpoints"], reached)
                self.assertEqual(record["failed_checkpoint"], failed)
                log = Path(record["log"])
                log = log if log.is_absolute() else Path.cwd() / log
                lines = [ln for ln in log.read_text().splitlines() if ln.startswith(f"CHECKPOINT_FAILED {failed} ")]
                self.assertEqual(len(lines), 1)
                self.assertIn(reason, lines[0])


    def test_a_press_may_say_how_long_it_takes_to_show(self):
        # A control the player holds, like Kris's flute, acts after a while: its test gives the press
        # that long, and a game that ignores it still fails, once that time is up.
        game = self.tmp / "ignores"
        shutil.copytree(self.game, game, ignore=shutil.ignore_patterns(".godot"))
        main = game / "main.gd"
        main.write_text(main.read_text().replace('Input.is_action_pressed("move_right")', "false"))
        slow = self.test.with_name("slow_test.gd")
        slow.write_text(self.test.read_text().replace('press("move_right")', 'press("move_right", 90)')
                        .replace("progress.x > 0, 60,", "progress.x > 0, 200,"))
        record = run_test(slow, game, timeout=60, logs_dir=self.tmp / "logs")
        self.assertEqual(record["failed_checkpoint"], "PROGRESS")
        log = Path(record["log"])
        log = log if log.is_absolute() else Path.cwd() / log
        failed = [ln for ln in log.read_text().splitlines() if ln.startswith("CHECKPOINT_FAILED PROGRESS ")]
        self.assertEqual(len(failed), 1)
        self.assertIn(NO_EFFECT + " within 90 frames", failed[0])
        record = self.run_demo(game)  # the default stays 30 frames
        failed = [ln for ln in Path(record["log"]).read_text().splitlines() if ln.startswith("CHECKPOINT_FAILED ")]
        self.assertIn(NO_EFFECT + " within 30 frames", failed[0])

if __name__ == "__main__":
    unittest.main()
