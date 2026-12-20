"""The stages (SPEC.md, "The process, end to end"): each is a skill in .agents/skills/ with a check in
tools/stages.py, which CI runs the same way in every game repo.

Stage 1, the brief: design.md must have every section of the brief, and every mechanic a check a
test can see: a value of the published state (contract/CONTRACT.md), named in backticks, at one of
the four checkpoints. Planted briefs show each rule failing; the fixture game repo's design.md, and
the skill's own example, pass; its template, unfilled, fails.
"""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.stages import STAGES, brief_problems

ROOT = Path(__file__).resolve().parent.parent
STAGES_PY = ROOT / "tools" / "stages.py"
GOOD = (ROOT / "tests" / "fixtures" / "game_repo" / "design.md").read_text(encoding="utf-8")
BRIEF_SKILL = ROOT / ".agents" / "skills" / "brief"
FRAME = ["Reads and writes", "Explain as you go", "Steps", "The check", "The gate", "Credit"]

MOVES = "| Holding `move_right` moves the box | `progress.x` rises once it is held | PROGRESS |"
TOUCH = "| A finger or the left mouse button, held anywhere on the game |"
START_ROW = "| The game boots and shows its title | The state is valid, and `screen` is `\"title\"` | START |"
READY_ROW = ("| The title gives way to play | `session_active` and `input_enabled` are true, "
             "and `progress.x` is 0 | READY |")


def planted(old, new):
    """GOOD with `old` replaced by `new`; `old` must be there exactly once."""
    assert GOOD.count(old) == 1, old
    return GOOD.replace(old, new)


def without_section(name):
    return re.sub(rf"## {name}\n.*?(?=\n## |\Z)", "", GOOD, flags=re.S)


PLANTS = {
    "a mechanic with no check": (
        planted(MOVES, "| Holding `move_right` moves the box |  | PROGRESS |"),
        'Mechanics and their checks, row 3 ("Holding `move_right` moves the box"): it has no check'),
    "a check that names no state value": (
        planted(MOVES, "| Holding `move_right` moves the box | The box moves once it is held | PROGRESS |"),
        "row 3 (\"Holding `move_right` moves the box\"): its check names no state value"),
    "a state value out of backticks": (
        planted(MOVES, "| Holding `move_right` moves the box | progress.x rises once it is held | PROGRESS |"),
        "its check names no state value; write one in backticks"),
    "a progress value the brief doesn't publish": (
        planted(MOVES, "| Holding `move_right` moves the box | `progress.box_x` rises once it is held | PROGRESS |"),
        "its check names `progress.box_x`, which Published state doesn't list"),
    "a checkpoint that isn't one": (
        planted(MOVES, MOVES.replace("| PROGRESS |", "| MOVING |")),
        '"MOVING" isn\'t a checkpoint; use START, READY, PROGRESS or COMPLETION'),
    "a row with no mechanic": (
        planted(MOVES, MOVES.replace("Holding `move_right` moves the box", "")),
        "Mechanics and their checks, row 3: it names no mechanic"),
    "a row with a cell missing": (
        planted(MOVES, "| Holding `move_right` moves the box | `progress.x` rises once it is held |"),
        'row 3 ("Holding `move_right` moves the box"): it needs three cells: the mechanic, its check and '
        "its checkpoint"),
    "no way to finish": (
        re.sub(r"\n\| Reaching the goal wins .*\| COMPLETION \|", "", GOOD),
        "Mechanics and their checks has no COMPLETION row"),
    "rows out of order": (
        planted(START_ROW + "\n" + READY_ROW, READY_ROW + "\n" + START_ROW),
        "row 2 (\"The game boots and shows its title\"): a START row comes after a READY row"),
    "a control no test would press": (
        planted(TOUCH, TOUCH + "\n| `jump` | Space | A tap |"),
        "Controls: no row of Mechanics and their checks names `jump`, so no test would press it"),
    "a control with no touch": (
        planted(TOUCH, "|  |"),
        "Controls, row 1 (`move_right`): it gives no touch or mouse way to play it"),
    "a control with no ID": (
        planted("| `move_right` | The right arrow", "| move right | The right arrow"),
        "Controls, row 1: name its control ID in backticks, such as `move_right`"),
    "no Keep": (
        without_section("Keep"),
        'design.md has no "## Keep" section'),
    "nothing out of scope": (
        planted("- Losing, levels, sound and art: the fixture only has to be playable by a test.\n", ""),
        '"## Out of scope" is empty: name at least one thing this game won\'t do'),
    "no Lose line": (
        planted("- Lose: none.\n", ""),
        '"## Win and lose" needs a "- Lose:" line (write "- Lose: none." when there is no way to lose)'),
    "no progress value published": (
        re.sub(r"\n\| `progress\.[a-z_]+` \|[^\n]*", "", GOOD),
        "Published state lists no `progress.` value; a test needs one to see the game move"),
    "no screens listed": (
        planted("| `screen` | `\"title\"`, then `\"play\"`, then `\"won\"` |\n", ""),
        "Published state has no `screen` row; list the screens the game shows"),
    "a published value outside the contract": (
        planted("| `progress.x` | How far", "| `box_x` | How far"),
        "Published state, row 2: `box_x` isn't in the state file; a game's own values go under `progress.`"),
    "an empty pitch": (
        planted("Hold one button and watch a box slide home: the shortest game a test can play from start to win.",
                "<!-- One sentence: the game, and why it's fun. -->"),
        '"## Pitch" is empty'),
}


def run_check(*args):
    return subprocess.run([sys.executable, str(STAGES_PY), *args], capture_output=True, text=True, cwd=ROOT)


class BriefCheckTest(unittest.TestCase):
    def test_the_fixture_brief_passes(self):
        self.assertEqual(brief_problems(GOOD), [])

    def test_each_planted_brief_fails_for_its_reason(self):
        for label, (text, expected) in PLANTS.items():
            with self.subTest(label):
                problems = brief_problems(text)
                self.assertTrue(any(expected in p for p in problems), f"{label}: {problems}")

    def test_the_skills_example_passes_and_its_template_fails_unfilled(self):
        example = (BRIEF_SKILL / "references" / "example-design.md").read_text(encoding="utf-8")
        self.assertEqual(brief_problems(example), [])
        template = (BRIEF_SKILL / "references" / "design-template.md").read_text(encoding="utf-8")
        problems = brief_problems(template)
        self.assertIn('"## In your words" is empty', problems)
        self.assertIn("Mechanics and their checks has no COMPLETION row", problems)

    def test_the_command_passes_a_good_brief_and_fails_a_bad_one(self):
        out = run_check("brief", "tests/fixtures/game_repo/design.md")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Brief check passed: tests/fixtures/game_repo/design.md has 1 control, "
                      "3 published values and 4 mechanics with checks (START 1, READY 1, PROGRESS 1, "
                      "COMPLETION 1).", out.stdout)
        with tempfile.TemporaryDirectory() as tmp:
            bad = Path(tmp) / "design.md"
            bad.write_text(PLANTS["a mechanic with no check"][0], encoding="utf-8")
            out = run_check("brief", str(bad))
            self.assertEqual(out.returncode, 1)
            self.assertIn("Brief check failed", out.stdout)
            self.assertIn("it has no check", out.stdout)
            out = run_check("brief", str(Path(tmp) / "missing.md"))
            self.assertEqual(out.returncode, 1)
            self.assertIn("no such file", out.stdout)


class StageFrameTest(unittest.TestCase):
    def test_every_stage_is_a_skill_in_the_frame_with_its_check(self):
        self.assertIn("brief", STAGES)
        for name, stage in STAGES.items():
            with self.subTest(name):
                text = (ROOT / ".agents" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(f"\n# Stage {stage['number']}: {stage['title']}\n", text)
                self.assertEqual(re.findall(r"^## (.+)$", text, re.M), FRAME)
                check = text.split("\n## The check\n", 1)[1].split("\n## ", 1)[0]
                self.assertIn(f"stages.py {name}", check)


if __name__ == "__main__":
    unittest.main()
