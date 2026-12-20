"""The runner catches a test that fails, a game that crashes and a game that hangs.

Each planted bug in tests/fixtures/ must give its own outcome, and the same play
test must pass on the healthy game, so the play test itself is not what fails.
Needs Godot 4.8 (see tests/test_runner.py).
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import runner.run as runner_run
from runner.run import main, run_test

FIXTURES = Path(__file__).resolve().parent / "fixtures"
PLAY_MAIN = FIXTURES / "play_main.gd"


class FailureCasesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ludwright-test-"))
        self.addCleanup(shutil.rmtree, self.tmp)

    def run_game(self, game, timeout=30):
        return run_test(PLAY_MAIN, FIXTURES / game, timeout=timeout, logs_dir=self.tmp / "logs")

    def log_text(self, record):
        log = Path(record["log"])
        return (log if log.is_absolute() else Path.cwd() / log).read_text()

    def test_healthy_game_passes(self):
        record = self.run_game("ok_game")
        self.assertEqual(record["outcome"], "pass")
        self.assertEqual(record["result"], "game_frames=119")

    def test_failing_test_is_fail(self):
        record = run_test(FIXTURES / "failing_test.gd", timeout=30, logs_dir=self.tmp / "logs")
        self.assertEqual(record["outcome"], "fail")
        self.assertFalse(record["passed"])
        self.assertEqual(record["exit_code"], 1)
        self.assertEqual(record["result"], "moved=false")

    def test_crashing_game_is_crash(self):
        record = self.run_game("crash_game")
        self.assertEqual(record["outcome"], "crash")
        self.assertFalse(record["passed"])
        self.assertFalse(record["timed_out"])
        self.assertIsNone(record["result"])
        self.assertIn("planted crash", self.log_text(record))

    def test_hanging_game_is_timeout_and_killed(self):
        record = self.run_game("hang_game", timeout=5)
        self.assertEqual(record["outcome"], "timeout")
        self.assertFalse(record["passed"])
        self.assertTrue(record["timed_out"])
        self.assertIsNone(record["exit_code"])
        self.assertLess(record["duration_s"], 15)
        # The runner killed Godot: nothing is still running the hang game.
        left = subprocess.run(["pgrep", "-f", str(FIXTURES / "hang_game")], capture_output=True)
        self.assertEqual(left.stdout, b"")

    def test_hanging_game_is_killed_without_process_groups(self):
        # As on Windows, where WrightBench's runs happen: no os.killpg.
        with mock.patch.object(runner_run, "os", SimpleNamespace(**{k: getattr(os, k) for k in dir(os) if k != "killpg"})):
            record = self.run_game("hang_game", timeout=5)
        self.assertEqual(record["outcome"], "timeout")
        self.assertLess(record["duration_s"], 15)
        left = subprocess.run(["pgrep", "-f", str(FIXTURES / "hang_game")], capture_output=True)
        self.assertEqual(left.stdout, b"")

    def test_cli_exits_1_and_records_each_outcome(self):
        results = self.tmp / "results.jsonl"
        common = ["--results", str(results), "--logs", str(self.tmp / "logs")]
        runs = [
            [str(FIXTURES / "failing_test.gd")],
            [str(PLAY_MAIN), "--project", str(FIXTURES / "crash_game")],
            [str(PLAY_MAIN), "--project", str(FIXTURES / "hang_game"), "--timeout", "5"],
        ]
        for args in runs:
            self.assertEqual(main([*args, *common]), 1)
        outcomes = [json.loads(ln)["outcome"] for ln in results.read_text().splitlines()]
        self.assertEqual(outcomes, ["fail", "crash", "timeout"])


if __name__ == "__main__":
    unittest.main()
