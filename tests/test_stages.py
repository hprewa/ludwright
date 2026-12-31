"""The stages (SPEC.md, "The process, end to end"): each is a skill in .agents/skills/ with a check in
tools/stages.py, which CI runs the same way in every game repo.

Stage 1, the brief: design.md must have every section of the brief, and every mechanic a check a
test can see: a value of the published state (contract/CONTRACT.md), named in backticks, at one of
the four checkpoints. Planted briefs show each rule failing; the fixture game repo's design.md, and
the skill's own example, pass; its template, unfilled, fails.

Stage 1's style guide: style-guide.md's five sections, a valid palette file without the key colour,
the character's height in pixels, only the palette's colours named, and 5 to 10 references, each a
link or an image in style/references/ under a licence a public repo may publish. Planted style
guides show each rule failing; the fixture's, and the skill's example, pass; its template fails.

Stage 2, tests first: a headless test for each mechanic, saying which with a "# Checks:" line, and
its web twin; ludwright.json lists a test as pending until its mechanic is built. Planted repos
show each rule failing, on the fixture game repo copied out of Ludwright. Then, with Godot 4.8
(GODOT): pending tests run on the fixture game, which lacks one mechanic, and only a test that
fails at a checkpoint passes; and the skill's example tests, all pending, fail as they should on a
game that isn't made yet.

Stage 3, the walking skeleton: the Godot project, booting clean, publishing every value of the
brief and a control, and passing the tests of its START and READY mechanics while the pending
tests still fail. With Godot: the fixture game, finished, passes; planted mistakes in it each fail
for their reason; and Boat Cat's skeleton, the skill's example, passes with the tests-first
skill's example tests.

Stage 4, the feature loop: one pending test at a time, the smallest change to the game that
passes it. With Godot: the fixture game passes; Boat Cat after the skill's example change, on a
branch of a git repo whose main has the skeleton, passes, and marks each line of the brief for the
handover card; planted mistakes in that branch each fail for their reason, among them a test
edited with the game; a branch that changes only the tests passes; and CI's stage checks run the
feature loop check from the skeleton on.

Every problem a check prints, in every case here, has a reason code of its own in
fingerprints/codes.json, never its stage's OTHER: a new problem needs its code (tools/fingerprints.py).
"""

import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

from tools import fingerprints
from tools.stages import STAGES, brief_problems, read_style, read_tests

ROOT = Path(__file__).resolve().parent.parent
STAGES_PY = ROOT / "tools" / "stages.py"
FIXTURE = ROOT / "tests" / "fixtures" / "game_repo"
GOOD = (FIXTURE / "design.md").read_text(encoding="utf-8")
BRIEF_SKILL = ROOT / ".agents" / "skills" / "brief"
TESTS_SKILL = ROOT / ".agents" / "skills" / "tests-first"
BOAT_CAT = ROOT / "tests" / "fixtures" / "boat_cat_skeleton"
FRAME = ["Reads and writes", "Explain as you go", "Steps", "The check", "The gate", "Credit"]

MOVES = "| Holding `move_right` moves the box | `progress.x` rises once it is held | PROGRESS | 1 |"
TOUCH = "| A finger or the left mouse button, held anywhere on the game |"
START_ROW = "| The game boots and shows its title | The state is valid, and `screen` is `\"title\"` | START | skeleton |"
READY_ROW = ("| The title gives way to play | `session_active` and `input_enabled` are true, "
             "and `progress.x` is 0 | READY | skeleton |")


def planted(old, new):
    """GOOD with `old` replaced by `new`; `old` must be there exactly once."""
    assert GOOD.count(old) == 1, old
    return GOOD.replace(old, new)


def without_section(name):
    return re.sub(rf"## {name}\n.*?(?=\n## |\Z)", "", GOOD, flags=re.S)


PLANTS = {
    "a mechanic with no check": (
        planted(MOVES, "| Holding `move_right` moves the box |  | PROGRESS | 1 |"),
        'Mechanics and their checks, row 3 ("Holding `move_right` moves the box"): it has no check'),
    "a check that names no state value": (
        planted(MOVES, "| Holding `move_right` moves the box | The box moves once it is held | PROGRESS | 1 |"),
        "row 3 (\"Holding `move_right` moves the box\"): its check names no state value"),
    "a state value out of backticks": (
        planted(MOVES, "| Holding `move_right` moves the box | progress.x rises once it is held | PROGRESS | 1 |"),
        "its check names no state value; write one in backticks"),
    "a progress value the brief doesn't publish": (
        planted(MOVES, "| Holding `move_right` moves the box | `progress.box_x` rises once it is held | PROGRESS | 1 |"),
        "its check names `progress.box_x`, which Published state doesn't list"),
    "a checkpoint that isn't one": (
        planted(MOVES, MOVES.replace("| PROGRESS |", "| MOVING |")),
        '"MOVING" isn\'t a checkpoint; use START, READY, PROGRESS or COMPLETION'),
    "a row with no mechanic": (
        planted(MOVES, MOVES.replace("Holding `move_right` moves the box", "")),
        "Mechanics and their checks, row 3: it names no mechanic"),
    "a row with a cell missing": (
        planted(MOVES, "| Holding `move_right` moves the box | `progress.x` rises once it is held |"),
        'row 3 ("Holding `move_right` moves the box"): it needs four cells: the mechanic, its check, its '
        "checkpoint and its milestone"),
    "no way to finish": (
        re.sub(r"\n\| Reaching the goal wins .*\| COMPLETION \| 1 \|", "", GOOD),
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
    "no world": (
        without_section("The world"),
        'design.md has no "## The world" section'),
    "no camera": (
        planted("- Camera: fixed: the whole track fits on the screen.\n", ""),
        '"## The world" needs a "- Camera:" line: how the view follows the player, or "fixed"'),
    "a world with no pieces": (
        re.sub(r"\| Piece \|.*?(?=\n\n)", "", GOOD, flags=re.S),
        '"## The world" has no table: one row per piece of the space, in grey boxes'),
    "a piece with no place": (
        planted("| Floor | A grey strip the box slides along, 20 pixels high | Along the bottom, the whole width |",
                "| Floor | A grey strip the box slides along, 20 pixels high |  |"),
        "The world, row 1 (Floor): say where it is"),
    "a skeleton row in a milestone": (
        planted(START_ROW, START_ROW.replace("| skeleton |", "| 1 |")),
        'row 1 ("The game boots and shows its title"): START and READY rows are the walking skeleton\'s: '
        'write "skeleton" as their milestone'),
    "an ending in the skeleton": (
        planted("| COMPLETION | 1 |", "| COMPLETION | skeleton |"),
        'a COMPLETION row is built in a milestone, after the skeleton: write its number'),
    "a milestone that isn't one": (
        planted(MOVES, MOVES.replace("| 1 |", "| soon |")),
        '"soon" isn\'t a milestone: write "skeleton", or a milestone\'s number, 1 and up'),
    "a milestone skipped": (
        planted(MOVES, MOVES.replace("| 1 |", "| 2 |")),
        'row 3 ("Holding `move_right` moves the box"): it is in milestone 2, but the row before is in '
        'the skeleton: number the milestones 1, 2, 3 in the order the rows reach them, skipping none'),
    "an empty pitch": (
        planted("Hold one button and watch a box slide home: the shortest game a test can play from start to win.",
                "<!-- One sentence: the game, and why it's fun. -->"),
        '"## Pitch" is empty'),
}


AREA_OF = {"Brief": "brief", "Style guide": "style-guide", "Tests-first": "tests-first",
           "Walking skeleton": "walking-skeleton", "Feature loop": "feature-loop"}
FAILED = re.compile(r"^(Brief|Style guide|Tests-first|Walking skeleton|Feature loop) check failed: "
                    r"(?:(no such file: .*)\. Stage 1 writes|.*:$)")


def coded(message, area):
    """`message`'s reason code; an AssertionError when it has none of its own, only `area`'s OTHER."""
    code = fingerprints.classify(message, area)
    if code == fingerprints.other(area):
        raise AssertionError(f"no reason code in fingerprints/codes.json fits this {area} problem: {message}")
    return code


def every_problem_coded(out):
    """Each problem a check printed has its own reason code; `out`, the finished run, unchanged."""
    area = None
    for line in out.stdout.splitlines():
        failed = FAILED.match(line)
        if failed:
            area = AREA_OF[failed[1]]
            if failed[2]:
                coded(failed[2], area)
        elif area and line.startswith("- "):
            coded(line[2:], area)
        else:
            area = None
    return out


def run_check(*args):
    return every_problem_coded(subprocess.run([sys.executable, str(STAGES_PY), *args], capture_output=True,
                                              text=True, cwd=ROOT))


class BriefCheckTest(unittest.TestCase):
    def test_the_fixture_brief_passes(self):
        self.assertEqual(brief_problems(GOOD), [])

    def test_each_planted_brief_fails_for_its_reason(self):
        for label, (text, expected) in PLANTS.items():
            with self.subTest(label):
                problems = brief_problems(text)
                self.assertTrue(any(expected in p for p in problems), f"{label}: {problems}")
                for problem in problems:
                    coded(problem, "brief")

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
                      "3 published values, 2 pieces of the world and 4 mechanics with checks (START 1, "
                      "READY 1, PROGRESS 1, COMPLETION 1), in 1 milestone after the skeleton.", out.stdout)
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


# Stage 1's style guide. The fixture's references are links, as Ludwright holds no images; the
# tests write a reference's file, a real 1-pixel PNG, into a copy.
STYLE = (FIXTURE / "style-guide.md").read_text(encoding="utf-8")
PALETTE = (FIXTURE / "style" / "palette.gpl").read_text(encoding="utf-8")
STYLE_SKILL = ROOT / ".agents" / "skills" / "style-guide"
SOKOBAN = "| Sokoban | https://en.wikipedia.org/wiki/Sokoban | A box the player pushes, read at a glance | link only |"
PICTOGRAM = "| Pictogram | https://en.wikipedia.org/wiki/Pictogram | A shape anyone reads without words | link only |"


def tiny_png():
    """A real PNG of one magenta pixel."""
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\xff")) + chunk(b"IEND", b""))


def sokoban_as(where, licence):
    """The Sokoban reference, with its Where and Licence cells changed."""
    return STYLE.replace(SOKOBAN, f"| Sokoban | {where} | A box the player pushes, read at a glance | {licence} |")


def style_repo(case, guide=STYLE, palette=PALETTE, files=None):
    """A game repo with just a style guide, its palette file and its references' files, in a temporary folder."""
    repo = Path(tempfile.mkdtemp(prefix="ludwright-style-"))
    case.addCleanup(shutil.rmtree, repo)
    if guide is not None:
        (repo / "style-guide.md").write_text(guide, encoding="utf-8")
    (repo / "style" / "references").mkdir(parents=True)
    if palette is not None:
        (repo / "style" / "palette.gpl").write_text(palette, encoding="utf-8")
    for name, data in (files or {}).items():
        (repo / "style" / "references" / name).write_bytes(data)
    return repo


def style_section(name, body):
    """STYLE with the body of its "## name" section replaced."""
    return re.sub(rf"(## {name}\n\n).*?(?=\n## |\Z)", lambda m: m[1] + body, STYLE, count=1, flags=re.S)


STYLE_PLANTS = {
    "no style guide": ({"guide": None}, "there's no style-guide.md at the game repo's root"),
    "a section missing": ({"guide": re.sub(r"## Outline\n.*?(?=\n## )", "", STYLE, flags=re.S)},
                          'style-guide.md has no "## Outline" section'),
    "a section empty": ({"guide": style_section("Look", "<!-- one look -->\n")}, 'style-guide.md\'s "## Look" is empty'),
    "a section twice": ({"guide": STYLE + "\n## Look\n\nAgain.\n"}, 'style-guide.md has "## Look" twice'),
    "no palette file": ({"palette": None}, "there's no palette file, style/palette.gpl"),
    "a palette that isn't a GIMP palette": ({"palette": "#3A3F4B\n#F28C28\n"},
                                             'style/palette.gpl doesn\'t start with "GIMP Palette"'),
    "a line that isn't a colour": ({"palette": PALETTE + "300 0 0\tred\n"},
                                   'style/palette.gpl, line 9: "300 0 0\tred" isn\'t a colour: three numbers from 0 '
                                   "to 255, then its name"),
    "one colour": ({"palette": "GIMP Palette\n 27  29  35\toutline\n"},
                   "style/palette.gpl has 1 colour: a palette has 2 to 256"),
    "a colour twice": ({"palette": PALETTE + "242 140 40\tbox again\n"}, "style/palette.gpl has #F28C28 twice"),
    "the key colour": ({"palette": PALETTE + "255 0 255\tmagenta\n"},
                       "style/palette.gpl has #FF00FF, the key colour"),
    "no height in pixels": ({"guide": STYLE.replace("The box is 64 px tall", "The box is tall")},
                            'style-guide.md\'s "## Character height" gives no height in pixels, like "170 px"'),
    "a character too small to draw": ({"guide": STYLE.replace("64 px tall", "4 px tall")},
                                      'style-guide.md\'s "## Character height" gives 4 px: a character is at least '
                                      "8 px tall"),
    "a colour the palette doesn't have": ({"guide": STYLE.replace("2 px of #1B1D23", "2 px of #123456")},
                                          'style-guide.md names #123456 in "## Outline", but style/palette.gpl '
                                          "doesn't have it"),
    "no references table": ({"guide": style_section("References", "Some games I like.\n")},
                            'style-guide.md\'s "## References" has no table'),
    "four references": ({"guide": STYLE.replace(PICTOGRAM + "\n", "")},
                        "style-guide.md lists 4 references: a style guide has 5 to 10"),
    "eleven references": ({"guide": STYLE + (PICTOGRAM + "\n") * 6},
                          "style-guide.md lists 11 references: a style guide has 5 to 10"),
    "a row with three cells": ({"guide": STYLE.replace(PICTOGRAM, "| Pictogram | https://en.wikipedia.org/wiki/Pictogram | link only |")},
                               "References, row 5 (Pictogram): it needs four cells: the reference, where it is, "
                               "what to take from it, and its licence"),
    "a reference with no name": ({"guide": STYLE.replace("| Pictogram |", "|  |", 1)},
                                 "References, row 5: name the reference"),
    "a reference that is nowhere": ({"guide": sokoban_as("on my computer", "link only")},
                                    "References, row 1 (Sokoban): say where it is: a file in style/references/, in "
                                    "backticks, or a link"),
    "nothing to take": ({"guide": STYLE.replace("A box the player pushes, read at a glance", "")},
                        "References, row 1 (Sokoban): say what to take from it"),
    "no licence": ({"guide": sokoban_as("https://en.wikipedia.org/wiki/Sokoban", "")},
                   "References, row 1 (Sokoban): give its licence"),
    "a file that isn't there": ({"guide": sokoban_as("`style/references/gone.png`", "own work")},
                                "References, row 1 (Sokoban): style/references/gone.png isn't there"),
    "a file outside the references": ({"guide": sokoban_as("`style/palette.gpl`", "own work")},
                                      "References, row 1 (Sokoban): style/palette.gpl isn't in style/references/, "
                                      "where a reference's file goes"),
    "a file that isn't an image": ({"guide": sokoban_as("`style/references/sokoban.png`", "own work"),
                                    "files": {"sokoban.png": b"not a picture"}},
                                   "References, row 1 (Sokoban): style/references/sokoban.png isn't an image: a PNG, "
                                   "JPEG, WebP or GIF file"),
    "a file all rights reserved": ({"guide": sokoban_as("`style/references/sokoban.png`", "all rights reserved"),
                                    "files": {"sokoban.png": tiny_png()}},
                                   'References, row 1 (Sokoban): its licence, "all rights reserved", doesn\'t let a '
                                   "public repo publish its file"),
    "a file for non-commercial use only": ({"guide": sokoban_as("`style/references/sokoban.png`", "CC BY-NC 4.0"),
                                            "files": {"sokoban.png": tiny_png()}},
                                           'References, row 1 (Sokoban): its licence, "CC BY-NC 4.0", doesn\'t let a '
                                           "public repo publish its file"),
    "a file no reference lists": ({"files": {"extra.png": tiny_png()}},
                                  "style/references/extra.png isn't one of style-guide.md's references: list it, "
                                  "with its licence, or take it out"),
}


class StyleGuideCheckTest(unittest.TestCase):
    def test_the_fixture_style_guide_passes(self):
        problems, facts = read_style(FIXTURE)
        self.assertEqual(problems, [])
        self.assertEqual((len(facts["palette"]), facts["height"], len(facts["references"])), (4, 64, 5))
        self.assertEqual(facts["palette"][1], {"hex": "#F28C28", "name": "box"})
        self.assertEqual(facts["references"][0], {"name": "Sokoban", "link": "https://en.wikipedia.org/wiki/Sokoban",
                                                  "take": "A box the player pushes, read at a glance",
                                                  "licence": "link only"})

    def test_each_planted_style_guide_fails_for_its_reason(self):
        for label, (changes, expected) in STYLE_PLANTS.items():
            with self.subTest(label):
                problems = read_style(style_repo(self, **changes))[0]
                self.assertTrue(any(expected in p for p in problems), f"{label}: {problems}")
                for problem in problems:
                    self.assertTrue(coded(problem, "style-guide").startswith("STYLE_"), problem)

    def test_a_reference_in_the_repo_needs_a_licence_a_public_repo_may_publish(self):
        for licence in ("own work", "own work, made with an image model", "CC0 1.0", "CC BY 4.0", "CC BY-SA 4.0",
                        "public domain"):
            with self.subTest(licence):
                repo = style_repo(self, sokoban_as("`style/references/sokoban.png`", licence),
                                  files={"sokoban.png": tiny_png()})
                problems, facts = read_style(repo)
                self.assertEqual(problems, [])
                self.assertEqual(facts["references"][0]["file"], "style/references/sokoban.png")
        for licence in ("all rights reserved", "CC BY-NC 4.0", "CC BY-ND 4.0", "CC BY-NC-SA 4.0", "screenshot"):
            with self.subTest(licence):
                repo = style_repo(self, sokoban_as("`style/references/sokoban.png`", licence),
                                  files={"sokoban.png": tiny_png()})
                self.assertIn(f'References, row 1 (Sokoban): its licence, "{licence}", doesn\'t let a public repo '
                              "publish its file: keep it as a link, or use one that is own work, CC0, CC BY, CC BY-SA "
                              "or public domain", read_style(repo)[0])

    def test_the_skills_example_passes_and_its_template_fails_unfilled(self):
        self.assertEqual(read_style(STYLE_SKILL / "references" / "example")[0], [])
        problems = read_style(style_repo(self, guide=(STYLE_SKILL / "references" / "style-guide-template.md")
                                         .read_text(encoding="utf-8")))[0]
        self.assertIn('style-guide.md\'s "## Look" is empty', problems)
        self.assertIn("style-guide.md lists 0 references: a style guide has 5 to 10", problems)

    def test_the_command_passes_a_good_style_guide_and_fails_a_bad_one(self):
        out = run_check("style-guide", "tests/fixtures/game_repo")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Style guide check passed: style-guide.md has a palette of 4 colours, a character 64 px tall, "
                      "and 5 references (0 files, 5 links).", out.stdout)
        out = run_check("style-guide", str(style_repo(self, palette=PALETTE + "255 0 255\tmagenta\n")))
        self.assertEqual(out.returncode, 1)
        self.assertIn("Style guide check failed: 1 problem:", out.stdout)
        self.assertIn("- style/palette.gpl has #FF00FF, the key colour", out.stdout)

    def test_ci_runs_the_style_guide_check_when_there_is_one(self):
        repo = game_repo(self)
        apply(repo, [("config", {"pending": None})])  # stages 2 to 4 skipped: no Godot needed
        out = stages(repo, "ci")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Style guide check passed", out.stdout)
        apply(repo, [("edit", "style/palette.gpl", "242 140  40\tbox", "255   0 255\tbox")])
        out = stages(repo, "ci")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("- style/palette.gpl has #FF00FF, the key colour", out.stdout)
        apply(repo, [("remove", "style-guide.md")])
        out = stages(repo, "ci")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("No style-guide.md: the style guide check (stage 1) is skipped.", out.stdout)


# Stage 2. A one-mechanic test of the fixture game, and its twin: the shape stage 2 writes.
MOVE = "Holding `move_right` moves the box"
MOVE_TEST = """extends "../.ludwright/contract/wright_test.gd"
# Checks: Holding `move_right` moves the box


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", func(): return state.session_active and state.progress.x == 0, 120)
	checkpoint("PROGRESS", func(): return state.progress.x > 0, 60, func(): press("move_right"))
"""
MOVE_WEB = """// Checks: Holding `move_right` moves the box
module.exports = async ({ checkpoint, validState, hold, touch, phone }) => {
  await checkpoint("START", validState, 60);
  await checkpoint("READY", (s) => s.session_active && s.progress.x === 0, 10);
  if (phone) await touch(0.5, 0.5);
  else await hold("move_right");
  await checkpoint("PROGRESS", (s) => s.progress.x > 0, 5);
};
"""
WIN_CHECKS = "# Checks: Reaching the goal wins\n"
ALL_CHECKS = ("# Checks: The game boots and shows its title\n# Checks: The title gives way to play\n"
              "# Checks: Holding `move_right` moves the box\n" + WIN_CHECKS)
TWO_MECHANICS = "# Checks: The title gives way to play\n# Checks: Holding `move_right` moves the box\n"
LISTED = ["tests/game_test.gd"]
ONE_MORE = [("write", "tests/move_test.gd", MOVE_TEST), ("write", "tests/move_web.js", MOVE_WEB)]
PENDING_MOVE = ONE_MORE + [("config", {"pending": ["tests/move_test.gd"]})]

# Planted mistakes, each a list of steps on a copy of the fixture game repo, and what the check says.
TESTS_PLANTS = {
    "a test that doesn't say what it checks": (
        [("edit", "tests/game_test.gd", ALL_CHECKS, "")],
        ['tests/game_test.gd has no "# Checks:" line: say which mechanic of design.md it checks']),
    "a Checks line that isn't a mechanic": (
        [("edit", "tests/game_test.gd", "# Checks: Reaching the goal wins", "# Checks: Reaching the goal")],
        ['tests/game_test.gd checks "Reaching the goal", which isn\'t a mechanic of design.md']),
    "a mechanic no test checks": (
        [("edit", "tests/game_test.gd", WIN_CHECKS, ""),
         ("edit", "tests/game_web.js", "// Checks: Reaching the goal wins\n", "")],
        ['no test checks "Reaching the goal wins" (COMPLETION): stage 2 writes a test for each mechanic']),
    "a value the brief doesn't publish": (
        [("edit", "tests/game_test.gd", "state.progress.x > 0", "state.progress.box_x > 0")],
        ['tests/game_test.gd reads `progress.box_x`, which "## Published state" doesn\'t list']),
    "a control the brief doesn't list": (
        [("edit", "tests/game_test.gd", 'press("move_right")', 'press("move_up")')],
        ['tests/game_test.gd presses `move_up`, which "## Controls" doesn\'t list',
         f'tests/game_test.gd checks "{MOVE}" but never presses `move_right`']),
    "a twin that never holds its mechanic's control": (
        [("edit", "tests/game_web.js", 'else await hold("move_right");', 'else await touch(0.5, 0.5);')],
        [f'tests/game_web.js checks "{MOVE}" but never holds `move_right`']),
    "a twin with another plan": (
        [("edit", "tests/game_web.js", '  await checkpoint("PROGRESS", (s) => s.progress.x > 0, 5);\n', "")],
        ["tests/game_web.js's plan is START, READY, COMPLETION, but tests/game_test.gd's is START, READY, "
         "PROGRESS, COMPLETION: a twin has the same checkpoints, in the same order"]),
    "a twin that checks other mechanics": (
        [("edit", "tests/game_web.js", "// Checks: Reaching the goal wins\n", "")],
        ['tests/game_web.js\'s "// Checks:" lines don\'t match tests/game_test.gd\'s: a twin checks the same '
         "mechanics"]),
    "a test with no twin": (
        [("rename", "tests/game_web.js", "tests/play_web.js"), ("config", {"web_tests": ["tests/play_web.js"]})],
        ["tests/game_test.gd has no web twin: write tests/game_web.js, the same plan played in a browser",
         "tests/play_web.js has no headless test beside it: write tests/play_test.gd"]),
    "a test not named for its twin": (
        [("rename", "tests/game_test.gd", "tests/game.gd"), ("config", {"tests": ["tests/game.gd"]})],
        ["tests/game.gd: name it <name>_test.gd, so its web twin is <name>_web.js"]),
    "a listed test whose twin isn't in web_tests": (
        ONE_MORE + [("config", {"tests": LISTED + ["tests/move_test.gd"]})],
        ['tests/move_web.js isn\'t in ludwright.json\'s "web_tests", though tests/move_test.gd is in "tests"']),
    "a test that ludwright.json doesn't list": (
        ONE_MORE,
        ['tests/move_test.gd says which mechanic it checks, but ludwright.json lists it in neither "tests" '
         'nor "pending"']),
    "a pending test that checks two mechanics": (
        PENDING_MOVE + [("edit", "tests/move_test.gd", f"# Checks: {MOVE}\n", TWO_MECHANICS),
                        ("edit", "tests/move_web.js", f"// Checks: {MOVE}\n", TWO_MECHANICS.replace("#", "//"))],
        ['tests/move_test.gd is pending and checks 2 mechanics: a pending test checks one']),
    "a pending test's twin in web_tests": (
        PENDING_MOVE + [("config", {"web_tests": ["tests/game_web.js", "tests/move_web.js"]})],
        ['tests/move_web.js is in "web_tests", but tests/move_test.gd is pending']),
    "a pending test that plays on past its mechanic": (
        PENDING_MOVE + [
            ("edit", "tests/move_test.gd", 'press("move_right"))\n',
             'press("move_right"))\n\tcheckpoint("COMPLETION", func(): return state.screen == "won", 300)\n'),
            ("edit", "tests/move_web.js", "s.progress.x > 0, 5);\n",
             's.progress.x > 0, 5);\n  await checkpoint("COMPLETION", (s) => s.screen === "won", 15);\n')],
        ["tests/move_test.gd's plan goes on to COMPLETION, past what it checks (PROGRESS): stop at PROGRESS"]),
    "a test without its mechanic's checkpoint": (
        PENDING_MOVE + [
            ("edit", "tests/move_test.gd", "\tcheckpoint(\"PROGRESS\", func(): return state.progress.x > 0, 60, "
             "func(): press(\"move_right\"))\n", ""),
            ("edit", "tests/move_web.js", '  await checkpoint("PROGRESS", (s) => s.progress.x > 0, 5);\n', "")],
        [f'tests/move_test.gd checks "{MOVE}", a PROGRESS mechanic, but its plan has no PROGRESS checkpoint']),
    "a test that doesn't read what its check names": (
        PENDING_MOVE + [
            ("edit", "tests/move_test.gd", "state.session_active and state.progress.x == 0", "state.session_active"),
            ("edit", "tests/move_test.gd", "state.progress.x > 0, 60", "state.frame > 100, 60")],
        [f'tests/move_test.gd checks "{MOVE}" but reads none of the values its check names (`progress.x`)']),
    "no pending list": (
        [("config", {"pending": None})],
        ['ludwright.json has no "pending" list: stage 2 lists there the tests it writes']),
    "no design.md": (
        [("remove", "design.md")],
        ["no design.md: stage 2 writes its tests from the brief, so stage 1 comes first"]),
    "a brief that fails its check": (
        [("edit", "design.md", MOVES, "| Holding `move_right` moves the box |  | PROGRESS | 1 |")],
        ["design.md doesn't pass the brief check (1 problem): run stages.py brief, and fix the brief first"]),
}

# The fixture game lacks one mechanic: moving back. Its brief gets it; tests of it must fail.
BACK = "Holding `move_left` moves the box back"
BACK_CONTROL = "| `move_left` | The left arrow, held | A finger or the left mouse button, held on the game's left half |"
BACK_ROW = f"| {BACK} | `progress.x` falls once it is held | PROGRESS | 1 |"
BACK_TEST = """extends "../.ludwright/contract/wright_test.gd"
# Checks: Holding `move_left` moves the box back

var furthest := 0.0


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", func(): return state.session_active and state.progress.x == 0, 120)
	checkpoint("PROGRESS", func(): return state.progress.x > 50, 60, func(): press("move_right"))
	checkpoint("PROGRESS", func(): return state.progress.x < furthest, 60, back)


func back() -> void:
	furthest = state.progress.x
	release("move_right")
	press("move_left")
"""
# A script error (a float has no length()), which the runner alone would call a FAIL at READY.
TYPO_TEST = """extends "../.ludwright/contract/wright_test.gd"
# Checks: Holding `move_left` moves the box back


func plan() -> void:
	checkpoint("START", valid_state, 60)
	checkpoint("READY", func(): return state.session_active and state.progress.x.length() == 0, 120)
	checkpoint("PROGRESS", func(): return state.progress.x < 0, 60, func(): press("move_left"))
"""
# A comma missing: the test doesn't load.
BROKEN_TEST = TYPO_TEST.replace("state.progress.x.length() == 0", "state.progress.x == 0").replace(
    "state.progress.x < 0, 60", "state.progress.x < 0 60")


def twin(mechanic, plan, control):
    """A web twin: `mechanic`'s Checks line, `plan`'s checkpoints, holding `control` from PROGRESS on."""
    lines = [f"// Checks: {mechanic}", "module.exports = async ({ checkpoint, validState, hold, touch, phone }) => {"]
    for name in plan:
        if name == "PROGRESS" and control:
            lines += ["  if (phone) await touch(0.5, 0.5);", f'  else await hold("{control}");']
            control = None
        lines.append(f'  await checkpoint("{name}", (s) => validState(s) && s.progress.x >= 0, 10);')
    return "\n".join(lines + ["};", ""])


def game_repo(case):
    """The fixture game repo in a temporary folder, with Ludwright beside it in .ludwright/, the way
    the game workflow lays a game repo out."""
    root = Path(tempfile.mkdtemp(prefix="ludwright-stage2-"))
    case.addCleanup(shutil.rmtree, root)
    repo = root / "repo"
    shutil.copytree(FIXTURE, repo, ignore=shutil.ignore_patterns(".godot"))
    (repo / ".ludwright").symlink_to(ROOT)
    return repo


def apply(repo, steps):
    for step in steps:
        if step[0] == "edit":
            path, old, new = repo / step[1], step[2], step[3]
            text = path.read_text(encoding="utf-8")
            assert text.count(old) == 1, (step[1], old)
            path.write_text(text.replace(old, new), encoding="utf-8")
        elif step[0] == "write":
            (repo / step[1]).write_text(step[2], encoding="utf-8")
        elif step[0] == "rename":
            (repo / step[1]).rename(repo / step[2])
        elif step[0] == "remove":
            (repo / step[1]).unlink()
        elif step[0] == "config":
            config = json.loads((repo / "ludwright.json").read_text())
            config.update(step[1])
            config = {key: value for key, value in config.items() if value is not None}
            (repo / "ludwright.json").write_text(json.dumps(config, indent=2))


def stages(repo, *args, **env):
    return every_problem_coded(subprocess.run([sys.executable, ".ludwright/tools/stages.py", *args], cwd=repo,
                                              capture_output=True, text=True, env={**os.environ, **env}))


class TestsFirstCheckTest(unittest.TestCase):
    def test_the_fixture_passes_with_nothing_pending(self):
        self.assertEqual(read_tests(FIXTURE)[0], [])
        out = run_check("tests-first", "tests/fixtures/game_repo")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Tests-first check passed: each of design.md's 4 mechanics has a test with its web twin "
                      "(1 test in tests, 0 pending).", out.stdout)

    def test_each_planted_mistake_fails_for_its_reason(self):
        for label, (steps, expected) in TESTS_PLANTS.items():
            with self.subTest(label):
                repo = game_repo(self)
                apply(repo, steps)
                problems = read_tests(repo)[0]
                for phrase in expected:
                    self.assertTrue(any(phrase in p for p in problems), f"{label}: {phrase!r} not in {problems}")

    def test_the_skills_example_passes_on_a_game_not_made_yet(self):
        # Stage 2's end on a new game: every test pending, and a Godot project with nothing in it yet,
        # so each pending test fails at START. Needs Godot.
        root = Path(tempfile.mkdtemp(prefix="ludwright-stage2-"))
        self.addCleanup(shutil.rmtree, root)
        repo = root / "repo"
        (repo / "game").mkdir(parents=True)
        (repo / "game" / "project.godot").write_text('config_version=5\n\n[application]\n\nconfig/name="Boat Cat"\n')
        (repo / "game" / "export_presets.cfg").write_text('[preset.0]\n\nname="Web"\nplatform="Web"\n')
        shutil.copy(BRIEF_SKILL / "references" / "example-design.md", repo / "design.md")
        shutil.copytree(TESTS_SKILL / "references" / "example", repo / "tests")
        (repo / ".ludwright").symlink_to(ROOT)
        pending = sorted(f"tests/{p.name}" for p in (repo / "tests").glob("*_test.gd"))
        self.assertEqual(len(pending), 8)
        (repo / "ludwright.json").write_text(json.dumps({"game": "game", "tests": [], "web_tests": [],
                                                         "pending": pending}))
        self.assertEqual(read_tests(repo)[0], [])
        out = stages(repo, "tests-first")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Tests-first check passed: each of design.md's 8 mechanics has a test with its web twin "
                      "(0 tests in tests, 8 pending).", out.stdout)
        for test in pending:
            self.assertIn(f"- {test}: FAIL at START, as it should: the game has no main scene", out.stdout)

    def test_pending_tests_run_on_the_game_as_it_is(self):
        # Needs Godot. The fixture game can't move back; four pending tests of that, and one of a
        # mechanic it has.
        repo = game_repo(self)
        apply(repo, [("edit", "design.md", TOUCH, TOUCH + "\n" + BACK_CONTROL),
                     ("edit", "design.md", MOVES, MOVES + "\n" + BACK_ROW),
                     ("write", "tests/back_test.gd", BACK_TEST),
                     ("write", "tests/back_web.js", twin(BACK, ["START", "READY", "PROGRESS", "PROGRESS"], "move_left")),
                     ("write", "tests/typo_test.gd", TYPO_TEST),
                     ("write", "tests/typo_web.js", twin(BACK, ["START", "READY", "PROGRESS"], "move_left")),
                     ("write", "tests/broken_test.gd", BROKEN_TEST),
                     ("write", "tests/broken_web.js", twin(BACK, ["START", "READY", "PROGRESS"], "move_left")),
                     ("write", "tests/moves_test.gd", MOVE_TEST),
                     ("write", "tests/moves_web.js", MOVE_WEB),
                     ("config", {"pending": ["tests/back_test.gd", "tests/typo_test.gd", "tests/broken_test.gd",
                                             "tests/moves_test.gd"]})])
        self.assertEqual(read_tests(repo)[0], [])
        out = stages(repo, "tests-first")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("Tests-first check failed: 3 problems:", out.stdout)
        self.assertIn("- tests/typo_test.gd has a script error at line 7: Invalid call. Nonexistent function "
                      "'length' in base 'float'. A pending test must fail at a checkpoint, not on an error.",
                      out.stdout)
        self.assertIn('- tests/broken_test.gd is wrong: the runner says REPLAN (line 8: Parse Error: Expected closing ")" '
                      "after call arguments.)", out.stdout)
        self.assertIn('- tests/moves_test.gd passes, though it is pending: if its mechanic is built, move it to '
                      '"tests" and its twin to "web_tests"; if not, it checks nothing.', out.stdout)
        self.assertIn("- tests/back_test.gd: FAIL at PROGRESS, as it should: the game publishes no key for "
                      "control move_left", out.stdout)
        self.assertNotIn("back_test.gd has", out.stdout)
        logs = sorted(p.name for p in (repo / "results" / "logs" / "pending").glob("*.log"))
        self.assertEqual(len(logs), 4, logs)
        self.assertFalse((repo / "results" / "results.jsonl").exists())

        # With only the test that fails as it should, the check passes; without Godot, it can't.
        for name in ("typo", "broken", "moves"):
            apply(repo, [("remove", f"tests/{name}_test.gd"), ("remove", f"tests/{name}_web.js")])
        apply(repo, [("config", {"pending": ["tests/back_test.gd"]})])
        out = stages(repo, "tests-first")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Tests-first check passed: each of design.md's 5 mechanics has a test with its web twin "
                      "(1 test in tests, 1 pending).", out.stdout)
        out = stages(repo, "tests-first", GODOT=str(Path(tempfile.gettempdir()) / "no-godot-here"))
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("- tests/back_test.gd couldn't run (BLOCKED): Godot not found", out.stdout)

    def test_ci_runs_the_checks_that_apply(self):
        repo = game_repo(self)
        apply(repo, [("remove", "design.md"), ("config", {"pending": None})])
        out = stages(repo, "ci")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("No design.md: the brief check (stage 1) is skipped.", out.stdout)
        self.assertIn('ludwright.json has no "pending" list: the tests-first, walking skeleton and feature loop '
                      "checks (stages 2 to 4) are skipped.", out.stdout)
        apply(repo, [("write", "design.md", GOOD), ("config", {"pending": ["tests/move_test.gd"]})] + ONE_MORE)
        apply(repo, [("edit", "design.md", MOVES, "| Holding `move_right` moves the box |  | PROGRESS | 1 |")])
        out = stages(repo, "ci")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("Brief check failed", out.stdout)
        self.assertIn("Tests-first check failed", out.stdout)


# Stage 3. The fixture game is finished, and its one test checks its START and READY mechanics
# among the rest, so the walking skeleton check runs it as the skeleton's test.
MAIN = "game/main.gd"
PHYSICS = "func _physics_process(delta):\n"
NOISE = 'func _ready():\n\tpush_warning("a planted warning")\n\tpush_error("a planted error")\n\n\n'
PROJECT = (FIXTURE / "game" / "project.godot").read_text()
INPUT_MAP = PROJECT[PROJECT.index("[input]"):]
TITLE_TEST = """extends "../.ludwright/contract/wright_test.gd"
# Checks: The game boots and shows its title


func plan() -> void:
	checkpoint("START", func(): return valid_state() and state.screen == "title", 60)
"""
TITLE_WEB = """// Checks: The game boots and shows its title
module.exports = async ({ checkpoint, validState }) => {
  await checkpoint("START", (s) => validState(s) && s.screen === "title", 60);
};
"""
SKELETON_PLANTS = {
    "no Godot project": (
        [("remove", "game/project.godot")],
        ["ludwright.json: 'game' is game, but there is no project.godot in it"]),
    "no main scene": (
        [("edit", "game/project.godot", 'run/main_scene="res://main.tscn"\n', "")],
        ["game/project.godot names no main scene: set run/main_scene, under [application], to the scene the "
         "game starts in"]),
    "a main scene that isn't there": (
        [("edit", "game/project.godot", "res://main.tscn", "res://gone.tscn")],
        ["game/project.godot's main scene, res://gone.tscn, isn't there"]),
    "noise as it boots": (
        [("edit", MAIN, PHYSICS, NOISE + PHYSICS)],
        ["the game's first 2 seconds print 1 error: ERROR: a planted error. A clean boot prints none",
         "the game's first 2 seconds print 1 warning: WARNING: a planted warning. A clean boot prints none"]),
    "no state published": (
        [("edit", MAIN, "state.publish(", "print_verbose(")],
        ["after its first 2 seconds the game has published no state: call publish() every physics frame",
         "tests/game_test.gd fails at START: not reached within 60 frames"]),
    "a value of the brief the game doesn't publish": (
        [("edit", MAIN, ', "goal_x": GOAL_X}', "}")],
        ["the game doesn't publish `progress.goal_x`, which design.md's Published state lists"]),
    "no control": (
        [("edit", "game/project.godot", INPUT_MAP, "")],
        ["the game publishes none of design.md's controls with a key (`move_right`)",
         "tests/game_test.gd fails at PROGRESS: the game publishes no key for control move_right"]),
    "a test of the skeleton that fails": (
        [("edit", MAIN, "const TITLE_FRAMES := 30", "const TITLE_FRAMES := 3000")],
        ["tests/game_test.gd fails at READY: not reached within 120 frames"]),
    "a test of the skeleton still pending": (
        [("write", "tests/title_test.gd", TITLE_TEST), ("write", "tests/title_web.js", TITLE_WEB),
         ("config", {"pending": ["tests/title_test.gd"]})],
        ['tests/title_test.gd passes, so it moves from "pending" to "tests", and tests/title_web.js to '
         '"web_tests"']),
    "a pending test that passes": (
        PENDING_MOVE,
        ['tests/move_test.gd passes, though it is pending']),
    "a test that doesn't say what it checks": (
        [("edit", "tests/game_test.gd", ALL_CHECKS, "")],
        ['tests/game_test.gd has no "# Checks:" line']),
}
BOAT_CAT_BUILT = ["title", "play", "slide_left"]  # the skeleton's tests, and its one input's


def boat_cat(case):
    """Boat Cat's repo at stage 3's end, from the three skills' examples: the brief, its tests, and the
    skeleton, whose one input passes slide_left too."""
    root = Path(tempfile.mkdtemp(prefix="ludwright-stage3-"))
    case.addCleanup(shutil.rmtree, root)
    repo = root / "repo"
    shutil.copytree(BOAT_CAT, repo / "game")
    shutil.copy(BRIEF_SKILL / "references" / "example-design.md", repo / "design.md")
    shutil.copytree(TESTS_SKILL / "references" / "example", repo / "tests")
    (repo / ".ludwright").symlink_to(ROOT)
    tests = sorted(f"tests/{p.name}" for p in (repo / "tests").glob("*_test.gd"))
    built = [f"tests/{name}_test.gd" for name in BOAT_CAT_BUILT]
    (repo / "ludwright.json").write_text(json.dumps({
        "game": "game", "tests": built, "web_tests": [t.replace("_test.gd", "_web.js") for t in built],
        "pending": [t for t in tests if t not in built]}))
    return repo


class WalkingSkeletonCheckTest(unittest.TestCase):
    def test_the_fixture_game_passes(self):
        # Needs Godot, like every test of stage 3.
        repo = game_repo(self)
        out = stages(repo, "walking-skeleton")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Walking skeleton check passed: the game boots clean (0 errors and 0 warnings in its first "
                      "2 seconds), publishes design.md's 2 progress values and its control `move_right`, and passes "
                      "its 1 test of START and READY mechanics; nothing is pending.", out.stdout)
        self.assertIn("- tests/game_test.gd: PASS", out.stdout)
        self.assertTrue((repo / "results" / "logs" / "skeleton" / "boot.log").is_file())
        self.assertFalse((repo / "results" / "results.jsonl").exists())

    def test_each_planted_mistake_fails_for_its_reason(self):
        for label, (steps, expected) in SKELETON_PLANTS.items():
            with self.subTest(label):
                repo = game_repo(self)
                apply(repo, steps)
                out = stages(repo, "walking-skeleton")
                self.assertEqual(out.returncode, 1, f"{label}: {out.stdout}{out.stderr}")
                self.assertIn("Walking skeleton check failed", out.stdout)
                for phrase in expected:
                    self.assertIn(phrase, out.stdout, label)

    def test_the_skills_example_passes_with_the_tests_first_example(self):
        # Boat Cat at stage 3's end: the title shows, play starts, and the left arrow slides the cat,
        # but there are no fish yet. The five pending tests take their time to fail: about a minute.
        repo = boat_cat(self)
        self.assertEqual((repo / "game" / "wright_state.gd").read_text(),
                         (ROOT / "contract" / "wright_state.gd").read_text())
        out = stages(repo, "walking-skeleton")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Walking skeleton check passed: the game boots clean (0 errors and 0 warnings in its first "
                      "2 seconds), publishes design.md's 5 progress values and its control `move_left`, and passes "
                      "its 2 tests of START and READY mechanics; the 5 pending tests fail as they should.",
                      out.stdout)
        for test in ("title", "play"):
            self.assertIn(f"- tests/{test}_test.gd: PASS", out.stdout)
        self.assertIn("- tests/slide_right_test.gd: FAIL at PROGRESS, as it should: the game publishes no key for "
                      "control move_right", out.stdout)
        for test in ("catch", "miss"):
            self.assertIn(f"- tests/{test}_test.gd: FAIL at PROGRESS, as it should", out.stdout)
        for test in ("win", "lose"):
            self.assertIn(f"- tests/{test}_test.gd: FAIL at COMPLETION, as it should", out.stdout)
        # The tests in "tests" pass, the one input's among them, the way CI runs them.
        out = subprocess.run([sys.executable, ".ludwright/tools/game.py", "test"], cwd=repo, capture_output=True,
                             text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

# Stage 4. Boat Cat after its first pass: the skill's example change, applied to the skeleton, passes
# slide_right, which moves to "tests". In git, as a game repo is: main has the skeleton, and the
# change is on a branch.
FEATURE_SKILL = ROOT / ".agents" / "skills" / "feature-loop"
EXAMPLE_DIFF = FEATURE_SKILL / "references" / "example.diff"
BOAT_CAT_PASS = BOAT_CAT_BUILT + ["slide_right"]
HELD_RIGHT = '\tif Input.is_action_pressed("move_right"):\n\t\treturn true\n'
FRAMES = "\tframes += 1\n"
SLIDE_RIGHT = "tests/slide_right_test.gd"
FEATURE_PLANTS = {
    "the test it passes left pending": (
        [("config", {"tests": [f"tests/{name}_test.gd" for name in BOAT_CAT_BUILT],
                     "web_tests": [f"tests/{name}_web.js" for name in BOAT_CAT_BUILT],
                     "pending": ["tests/catch_test.gd", "tests/lose_test.gd", "tests/miss_test.gd", SLIDE_RIGHT,
                                 "tests/win_test.gd"]})],
        ["tests/slide_right_test.gd passes, though it is pending"]),
    "its twin left out of web_tests": (
        [("config", {"web_tests": [f"tests/{name}_web.js" for name in BOAT_CAT_BUILT]})],
        ['tests/slide_right_web.js isn\'t in ludwright.json\'s "web_tests", though tests/slide_right_test.gd is in '
         '"tests"']),
    "an earlier test broken": (
        [("edit", MAIN, "cat_x = clampf(cat_x - SPEED", "cat_x = clampf(cat_x + SPEED")],
        ['tests/slide_left_test.gd fails at PROGRESS: not reached within 60 frames. A step leaves every test in '
         '"tests" passing: the one it builds, and every earlier one']),
    "a warning as it plays": (
        [("edit", MAIN, HELD_RIGHT, HELD_RIGHT.replace("\t\treturn", '\t\tpush_warning("a planted warning")\n\t\treturn'))],
        ["warnings in tests/slide_right_test.gd's run: WARNING: a planted warning. No run of the game prints an "
         "error or a warning (log: results/logs/features/"]),
    "an error only a pending test reaches": (
        [("edit", MAIN, FRAMES, FRAMES + '\tif frames == 400:\n\t\tpush_error("a planted error")\n')],
        ["the game prints 1 error in tests/catch_test.gd's run: ERROR: a planted error. No run of the game prints "
         "an error or a warning (log: results/logs/pending/"]),
    "a test edited with the game": (
        [("edit", SLIDE_RIGHT, "state.progress.cat_x == 600", "state.progress.cat_x >= 590")],
        ["this branch changes the tests (tests/slide_right_test.gd) and the game: a step that builds the game reads "
         "the tests and never edits them. Put the test back as main has it: git checkout ",
         " -- tests/slide_right_test.gd. A test that is wrong is changed in a step of its own, back at stage 2"]),
}


def git(repo, *args):
    return subprocess.run(["git", "-c", "user.name=Ludwright test", "-c", "user.email=test@example.com", *args],
                          cwd=repo, capture_output=True, text=True, check=True).stdout


def boat_cat_pass(case, change=True):
    """Boat Cat's repo in git: main has the skeleton (stage 3's end), and the branch claude/slide-right
    has the feature loop skill's example change, with slide_right moved to "tests" (or, with change
    False, nothing yet)."""
    repo = boat_cat(case)
    (repo / ".gitignore").write_text(".ludwright\nresults/\n.godot/\n")
    git(repo, "init", "-q", "-b", "main")
    git(repo, "add", "-A")
    git(repo, "commit", "-qm", "Boat Cat's walking skeleton")
    git(repo, "checkout", "-qb", "claude/slide-right")
    if change:
        git(repo, "apply", "--directory=game", str(EXAMPLE_DIFF))
        apply(repo, [("config", {"tests": [f"tests/{name}_test.gd" for name in BOAT_CAT_PASS],
                                 "web_tests": [f"tests/{name}_web.js" for name in BOAT_CAT_PASS],
                                 "pending": ["tests/catch_test.gd", "tests/lose_test.gd", "tests/miss_test.gd",
                                             "tests/win_test.gd"]})])
        git(repo, "commit", "-qam", "Holding move_right slides the cat right")
    return repo


def milestone_facts(pending):
    """read_tests-like facts for the skill's example brief, with a test per mechanic, `pending` still pending."""
    from tools.stages import read_brief
    brief = read_brief((BRIEF_SKILL / "references" / "example-design.md").read_text(encoding="utf-8"))[1]
    checks = {f"tests/t{i}_test.gd": [row["mechanic"]] for i, row in enumerate(brief["rows"])}
    tests = [test for test in checks if test not in pending]
    return {"brief": brief, "checks": checks, "config": {"tests": tests, "pending": list(pending)}}


class MilestoneTest(unittest.TestCase):
    # The example's rows: 0 START and 1 READY (skeleton); 2 and 3 slide (milestone 1); 4 and 5 fish
    # (milestone 2); 6 win and 7 lose (milestone 3).
    def test_a_branch_builds_one_milestone(self):
        from tools.stages import milestone_problems
        facts = milestone_facts(["tests/t6_test.gd", "tests/t7_test.gd"])
        self.assertEqual(milestone_problems(facts, ["tests/t4_test.gd", "tests/t5_test.gd"]), [])
        self.assertEqual(milestone_problems(facts, ["tests/t2_test.gd"]), [])

    def test_a_branch_that_builds_two_milestones_fails(self):
        from tools.stages import milestone_problems
        facts = milestone_facts(["tests/t7_test.gd"])
        problems = milestone_problems(facts, ["tests/t5_test.gd", "tests/t6_test.gd"])
        self.assertEqual(problems, [
            "this branch builds mechanics of milestones 2 and 3 (tests/t5_test.gd, tests/t6_test.gd): a branch builds "
            "one milestone, so the person plays each at its gate. Put the tests of milestone 3 back in \"pending\", "
            "with their game code, for the next branch"])

    def test_a_branch_that_skips_ahead_fails(self):
        from tools.stages import milestone_problems
        facts = milestone_facts(["tests/t5_test.gd", "tests/t7_test.gd"])
        problems = milestone_problems(facts, ["tests/t6_test.gd"])
        self.assertEqual(problems, [
            "this branch builds milestone 3 while milestone 2 is still pending (tests/t5_test.gd): the milestones are "
            "built in their order, so finish milestone 2 first"])


class FeatureLoopCheckTest(unittest.TestCase):
    def test_the_fixture_game_passes(self):
        # Needs Godot, like every test of stage 4. The fixture is no git repo: nothing to compare with.
        repo = game_repo(self)
        out = stages(repo, "feature-loop")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Feature loop check passed: 4 of design.md's 4 mechanics are built. The game boots clean, its "
                      "1 test in \"tests\" passes, nothing is pending, and no run prints an error or a warning.",
                      out.stdout)
        self.assertIn("The tests weren't compared with main's: this game repo isn't a git repo's root.", out.stdout)
        self.assertIn("Milestone 1 of 1, the last, is built: the person plays the whole game at its gate, and someone "
                      "who hasn't played it before plays it too.", out.stdout)
        card = out.stdout.split("The brief, line by line, for the handover card:\n", 1)[1].splitlines()
        self.assertEqual(card, [
            "- built: The game boots and shows its title",
            "- built: The title gives way to play",
            "- built: Holding `move_right` moves the box",
            "- built: Reaching the goal wins",
            "- not assessed: The world: Camera: fixed: the whole track fits on the screen.",
            "- not assessed: The world: Floor: A grey strip the box slides along, 20 pixels high; Along the bottom, "
            "the whole width",
            "- not assessed: The world: Goal: A darker grey square the box stops at; 300 pixels to the right of where "
            "the box starts",
            "- not assessed: Keep: The box's speed, 200 pixels a second, and the goal's distance, 300 pixels: the "
            "fixture's tests count on them.",
        ])
        self.assertTrue((repo / "results" / "logs" / "features" / "boot.log").is_file())
        self.assertFalse((repo / "results" / "results.jsonl").exists())

    def test_the_skills_example_passes_on_its_branch(self):
        # Boat Cat after the right arrow: four mechanics built, the fish still to come.
        repo = boat_cat_pass(self)
        out = stages(repo, "feature-loop")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Feature loop check passed: 4 of design.md's 8 mechanics are built. The game boots clean, its "
                      "4 tests in \"tests\" pass, the 4 pending tests fail as they should, and no run prints an error "
                      "or a warning.", out.stdout)
        self.assertIn("The tests are as main has them.", out.stdout)
        self.assertIn("Milestone 1 of 3 is built: the person plays it at its gate. Milestone 2 comes next, on a "
                      "branch of its own.", out.stdout)
        for name in BOAT_CAT_PASS:
            self.assertIn(f"- tests/{name}_test.gd: PASS", out.stdout)
        card = out.stdout.split("The brief, line by line, for the handover card:\n", 1)[1].splitlines()
        self.assertEqual(card, [
            "- built: The game boots and shows its title",
            "- built: Play starts",
            "- built: Holding `move_left` slides the cat left",
            "- built: Holding `move_right` slides the cat right (new in this step)",
            "- missing: A fish that lands on the cat is caught",
            "- missing: A fish that lands away from the cat is missed",
            "- missing: Catching 20 fish wins",
            "- missing: Missing 3 fish loses",
            "- not assessed: The world: Camera: fixed: the boat and the sea around it fill the screen, 640 by 360. "
            "*(guessed)*",
            "- not assessed: The world: Sea: A blue-grey band, the whole width; The bottom third of the screen",
            "- not assessed: The world: Boat: A grey deck the cat slides along, 560 pixels long; On the sea, from 40 "
            "to 600",
            "- not assessed: The world: Cat: A grey square, 40 pixels; On the deck, at 320 to start",
            "- not assessed: The world: Fish's shadow: A dark ellipse where the next fish will land; On the sea beside "
            "the deck, at `progress.fish_x`",
            "- not assessed: Keep: Three missed fish and it's game over *(you said)*: `progress.misses` ends it at 3.",
            "- not assessed: Keep: Twenty fish to win *(answer 1)*: `progress.to_win` is 20.",
            "- not assessed: Avoid: A timer *(answer 6)*.",
        ])
        # The tests in "tests" pass the way CI runs them, too.
        out = subprocess.run([sys.executable, ".ludwright/tools/game.py", "test"], cwd=repo, capture_output=True,
                             text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_each_planted_mistake_fails_for_its_reason(self):
        for label, (steps, expected) in FEATURE_PLANTS.items():
            with self.subTest(label):
                repo = boat_cat_pass(self)
                apply(repo, steps)
                out = stages(repo, "feature-loop")
                self.assertEqual(out.returncode, 1, f"{label}: {out.stdout}{out.stderr}")
                self.assertIn("Feature loop check failed", out.stdout)
                for phrase in expected:
                    self.assertIn(phrase, out.stdout, label)

    def test_a_branch_may_change_the_tests_alone(self):
        # A test that was wrong is changed in a step of its own: the person approves it by merging.
        repo = boat_cat_pass(self, change=False)
        apply(repo, [("edit", "tests/catch_test.gd", "# Checks:", "# A comment, to change the test.\n# Checks:")])
        out = stages(repo, "feature-loop")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("This branch changes the tests (tests/catch_test.gd) and not the game: merging it approves the "
                      "change.", out.stdout)

    def test_ci_plays_each_test_once_after_game_py_test(self):
        # The game workflow runs game.py test, then stages.py ci: the check uses those runs when the game and its
        # tests are as they were, rather than play every test a second time (Kris's tests outgrew the job's
        # 20 minutes that way, its PR #31).
        repo = game_repo(self)
        out = subprocess.run([sys.executable, ".ludwright/tools/game.py", "test"], cwd=repo, capture_output=True,
                             text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        out = stages(repo, "ci")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Feature loop check passed", out.stdout)
        self.assertIn('1 test in "tests" was played by game.py test on the game as it is: its run is used, '
                      "not played again.", out.stdout)
        features = repo / "results" / "logs" / "features"
        self.assertEqual(list(features.glob("*game_test.log")), [])
        # Once the game changes, the earlier runs say nothing about it: the check plays the test again.
        main = repo / "game" / "main.gd"
        main.write_text(main.read_text() + "\n# A change after game.py test.\n")
        out = stages(repo, "ci")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertNotIn("its run is used", out.stdout)
        self.assertEqual(len(list(features.glob("*game_test.log"))), 1)

    def test_ci_runs_the_furthest_stage_the_game_has_reached(self):
        repo = game_repo(self)
        out = stages(repo, "ci")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Brief check passed", out.stdout)
        self.assertIn("Feature loop check passed", out.stdout)
        self.assertNotIn("Tests-first check", out.stdout)
        self.assertNotIn("Walking skeleton check", out.stdout)
        # Before the skeleton, every test is pending: the tests-first check runs, and the later ones wait.
        apply(repo, [("write", "tests/title_test.gd", TITLE_TEST), ("write", "tests/title_web.js", TITLE_WEB),
                     ("config", {"tests": [], "web_tests": [], "pending": ["tests/title_test.gd"]}),
                     ("remove", "tests/game_test.gd"), ("remove", "tests/game_web.js")])
        out = stages(repo, "ci")
        self.assertIn("Tests-first check", out.stdout)
        self.assertIn('No test of a START or READY mechanic is in "tests" yet: the walking skeleton and feature loop '
                      "checks (stages 3 and 4) are skipped.", out.stdout)
        self.assertNotIn("Feature loop check", out.stdout)


class StageFrameTest(unittest.TestCase):
    def test_every_stage_is_a_skill_in_the_frame_with_its_check(self):
        self.assertEqual(list(STAGES), ["brief", "style-guide", "tests-first", "walking-skeleton", "feature-loop"])
        for name, stage in STAGES.items():
            with self.subTest(name):
                text = (ROOT / ".agents" / "skills" / name / "SKILL.md").read_text(encoding="utf-8")
                self.assertIn(f"\n# Stage {stage['number']}: {stage['title']}\n", text)
                self.assertEqual(re.findall(r"^## (.+)$", text, re.M), FRAME)
                check = text.split("\n## The check\n", 1)[1].split("\n## ", 1)[0]
                self.assertIn(f"stages.py {name}", check)


if __name__ == "__main__":
    unittest.main()
