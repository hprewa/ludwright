"""Every run ends with one verdict: PASS, FAIL, REPLAN or BLOCKED.

FAIL means the game is wrong, REPLAN the test, BLOCKED the setup. Each verdict
is shown on a planted case, and the CLI exits with its own code for each.
Needs Godot 4.8 (see tests/test_runner.py).
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from runner.run import EXIT_CODES, main, run_test

REPO = Path(__file__).resolve().parent.parent
FIXTURES = REPO / "tests" / "fixtures"
GAME_REPO = FIXTURES / "game_repo"


class VerdictTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ludwright-test-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        # The fixture game repo, with Ludwright in .ludwright/, as the game workflow lays it out.
        repo = self.tmp / "game_repo"
        shutil.copytree(GAME_REPO, repo, ignore=shutil.ignore_patterns(".godot"))
        (repo / ".ludwright").symlink_to(REPO)
        self.game, self.test = repo / "game", repo / "tests" / "game_test.gd"

    def run_case(self, test, project=None, **kw):
        return run_test(test, project, timeout=kw.pop("timeout", 30), logs_dir=self.tmp / "logs", **kw)

    def assertVerdict(self, record, verdict, reason=None):
        self.assertEqual(record["verdict"], verdict, record["reason"])
        self.assertEqual(record["passed"], verdict == "PASS")
        if reason is None:
            self.assertIsNone(record["reason"])
        else:
            self.assertIn(reason, record["reason"])

    # PASS

    def test_pass(self):
        self.assertVerdict(self.run_case(self.test, self.game), "PASS")

    def test_pass_on_a_plan_that_stops_before_completion(self):
        # A game's own test of one mechanic stops at its checkpoint; it lets go of the key, too.
        record = self.run_case(FIXTURES / "stop_at_progress_test.gd", self.game)
        self.assertVerdict(record, "PASS")
        self.assertEqual(record["checkpoints"], ["START", "READY", "PROGRESS", "PROGRESS"])

    # FAIL: the game is wrong

    def test_fail_on_failed_check(self):
        self.assertVerdict(self.run_case(FIXTURES / "failing_test.gd"), "FAIL", "exit code 1")

    def test_fail_on_crash(self):
        self.assertVerdict(self.run_case(FIXTURES / "play_main.gd", FIXTURES / "crash_game"), "FAIL", "the game crashed")

    def test_fail_on_hang(self):
        record = self.run_case(FIXTURES / "play_main.gd", FIXTURES / "hang_game", timeout=5)
        self.assertVerdict(record, "FAIL", "still running after 5 s")

    def test_fail_names_the_checkpoint(self):
        game = self.tmp / "no_main"
        shutil.copytree(self.game, game, ignore=shutil.ignore_patterns(".godot"))
        (game / "main.tscn").unlink()
        record = self.run_case(self.test, game)
        self.assertVerdict(record, "FAIL", "START the game has no main scene")
        self.assertEqual(record["failed_checkpoint"], "START")

    # REPLAN: the test is wrong

    def test_replan_when_test_does_not_load(self):
        record = self.run_case(FIXTURES / "broken_test.gd")
        self.assertVerdict(record, "REPLAN", "the test script did not load")
        self.assertEqual(record["outcome"], "fail")

    def test_replan_when_plan_is_empty(self):
        self.assertVerdict(self.run_case(FIXTURES / "empty_plan_test.gd", self.game), "REPLAN", "plan() adds no checkpoints")

    def test_replan_on_unknown_checkpoint(self):
        record = self.run_case(FIXTURES / "unknown_checkpoint_test.gd", self.game)
        self.assertVerdict(record, "REPLAN", "unknown checkpoint FINISHED")

    def test_replan_when_the_plan_goes_back(self):
        record = self.run_case(FIXTURES / "out_of_order_test.gd", self.game)
        self.assertVerdict(record, "REPLAN", "READY comes after PROGRESS")

    # BLOCKED: the run could not happen

    def test_blocked_without_godot(self):
        record = self.run_case(self.test, self.game, godot="no-such-godot")
        self.assertVerdict(record, "BLOCKED", "Godot not found")
        self.assertIsNone(record["outcome"])
        self.assertIsNone(record["log"])

    def test_blocked_without_test(self):
        self.assertVerdict(self.run_case(FIXTURES / "no_such_test.gd"), "BLOCKED", "test script not found")

    def test_blocked_without_project(self):
        self.assertVerdict(self.run_case(self.test, self.tmp), "BLOCKED", "no project.godot")

    # The CLI writes one line for every verdict and exits with its code.

    def test_cli_line_and_exit_code_per_verdict(self):
        results = self.tmp / "results.jsonl"
        common = ["--results", str(results), "--logs", str(self.tmp / "logs"), "--timeout", "30"]
        cases = [
            ("PASS", [str(self.test), "--project", str(self.game)]),
            ("FAIL", [str(FIXTURES / "failing_test.gd")]),
            ("REPLAN", [str(FIXTURES / "broken_test.gd")]),
            ("BLOCKED", [str(self.test), "--godot", "no-such-godot"]),
        ]
        for verdict, args in cases:
            self.assertEqual(main([*args, *common]), EXIT_CODES[verdict], verdict)
        verdicts = [json.loads(ln)["verdict"] for ln in results.read_text().splitlines()]
        self.assertEqual(verdicts, [v for v, _ in cases])


if __name__ == "__main__":
    unittest.main()
