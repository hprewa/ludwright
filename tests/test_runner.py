"""The runner runs a real Godot test headless and records one JSON line.

Needs Godot 4.8: run tools/get_godot.sh and set GODOT to the path it prints.
Run from the repo root: python3 -m unittest discover tests
"""

import json
import shutil
import tempfile
import unittest
from pathlib import Path

from runner.run import boot, find_godot, main, run_test

REPO = Path(__file__).resolve().parent.parent
PROBE = REPO / "spikes" / "probe.gd"
INPUT_PROBE = REPO / "spikes" / "input_probe.gd"

# A game for the clean boot: a warning as it starts, an error in its second second and another
# after its second second, and words of its own that only look like an error.
NOISY = """extends Node2D

var frames := 0


func _ready():
	push_warning("a warning as it starts")
	print("ERROR is a word the game prints")


func _physics_process(_delta):
	frames += 1
	if frames == 100:
		push_error("an error in its second second")
	if frames == 200:
		push_error("an error after its first two seconds")
	if frames <= 200:
		get_node("/root/WrightState").publish({"progress": {"frames": frames}})
"""
NOISY_PROJECT = """config_version=5

[application]
config/name="Noisy"
run/main_scene="res://main.tscn"

[autoload]
WrightState="*res://wright_state.gd"
"""
SCENE = """[gd_scene load_steps=2 format=3]

[ext_resource type="Script" path="res://main.gd" id="1"]

[node name="Main" type="Node2D"]
script = ExtResource("1")
"""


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


class BootTest(unittest.TestCase):
    """The clean boot: a game's first 2 seconds, alone, counted in errors and warnings."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ludwright-boot-"))
        self.addCleanup(shutil.rmtree, self.tmp)

    def game(self, project, script=None):
        game = self.tmp / "game"
        game.mkdir()
        (game / "project.godot").write_text(project)
        if script is not None:
            (game / "main.gd").write_text(script)
            (game / "main.tscn").write_text(SCENE)
            shutil.copy(REPO / "contract" / "wright_state.gd", game)
        return game

    def test_it_counts_the_first_two_seconds_and_keeps_the_state(self):
        game = self.game(NOISY_PROJECT, NOISY)
        result = boot(find_godot(), game, self.tmp / "logs" / "boot.log")
        self.assertEqual(result, {"errors": 1, "warnings": 1,
                                  "first_error": "ERROR: an error in its second second",
                                  "first_warning": "WARNING: a warning as it starts"})
        self.assertIn("an error in its second second", (self.tmp / "logs" / "boot.log").read_text())
        state = json.loads((self.tmp / "logs" / "boot.state.json").read_text())
        self.assertEqual(state["progress"], {"frames": 120})

    def test_a_game_that_cannot_start_does_not_boot_clean(self):
        game = self.game('config_version=5\n\n[application]\nconfig/name="No main scene"\n')
        result = boot(find_godot(), game, self.tmp / "boot.log")
        self.assertGreater(result["errors"], 0)
        self.assertEqual(result["first_error"], "Error: Can't run project: no main scene defined in the project.")
        self.assertIn("[boot] Godot exited with code 1", (self.tmp / "boot.log").read_text())

    def test_a_game_that_never_starts_is_stopped(self):
        game = self.game(NOISY_PROJECT, "extends Node2D\n\n\nfunc _ready():\n\twhile true:\n\t\tpass\n")
        result = boot(find_godot(), game, self.tmp / "boot.log", timeout=5)
        self.assertEqual(result["first_error"], "[boot] still running after 5 s")


if __name__ == "__main__":
    unittest.main()
