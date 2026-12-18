"""The runner runs a real Godot test headless and records one JSON line.

Needs Godot 4.8: run tools/get_godot.sh and set GODOT to the path it prints.
Run from the repo root: python3 -m unittest discover tests
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from runner.run import main, run_test

REPO = Path(__file__).resolve().parent.parent
PROBE = REPO / "spikes" / "probe.gd"
INPUT_PROBE = REPO / "spikes" / "input_probe.gd"


class RunnerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ludwright-test-"))
        self.addCleanup(shutil.rmtree, self.tmp)

    def test_probe_passes_with_full_record(self):
        record = run_test(PROBE, timeout=30, logs_dir=self.tmp / "logs")
        self.assertTrue(record["passed"])
        self.assertEqual(record["outcome"], "pass")
        self.assertEqual(record["exit_code"], 0)
        self.assertFalse(record["timed_out"])
        self.assertTrue(record["result"].startswith("landed=true moved=true"), record["result"])
        self.assertTrue(record["godot"].startswith("4.8.stable"), record["godot"])
        self.assertGreater(record["duration_s"], 0)
        log = Path(record["log"])
        log = log if log.is_absolute() else Path.cwd() / log
        self.assertIn("RESULT landed=true", log.read_text())

    def test_cli_appends_one_json_line_per_run(self):
        results = self.tmp / "results.jsonl"
        args = ["--results", str(results), "--logs", str(self.tmp / "logs"), "--timeout", "30"]
        self.assertEqual(main([str(PROBE), *args]), 0)
        self.assertEqual(main([str(INPUT_PROBE), *args]), 0)
        lines = results.read_text().splitlines()
        self.assertEqual(len(lines), 2)
        first, second = (json.loads(ln) for ln in lines)
        self.assertTrue(first["test"].endswith("probe.gd") and first["passed"])
        self.assertEqual(second["result"], "pressed_seen=true x=95.0")

    def test_missing_godot_is_recorded_not_crashed(self):
        code = main([str(PROBE), "--godot", "no-such-godot", "--results", str(self.tmp / "r.jsonl")])
        self.assertEqual(code, 2)
        record = json.loads((self.tmp / "r.jsonl").read_text())
        self.assertEqual(record["verdict"], "BLOCKED")


if __name__ == "__main__":
    unittest.main()
