"""The scout (SPEC.md, "Plug and play: slots and modules", The scout): the report check, which every
scout/<date>.md must pass, and the monthly "Scout due" issue (tools/scout.py), with the scout's
maintainer skill, .agents/maintainer/scout/SKILL.md, seeded from the first report, done by hand.

The due tests run a copy of Ludwright in a temporary "GitHub", with the stand-in `gh` of the update
tests (tests/test_updates.py). Nothing reaches the network.
"""

import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_updates import LUDWRIGHT_REPO, World, ludwright_copy  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SCOUT = ROOT / "tools" / "scout.py"
SEED = "scout/2026-12-21.md"
SKILL = ROOT / ".agents" / "maintainer" / "scout"

GOOD = """# Scout report, 2027-01-04

The monthly scout, with the scout skill: every slot that a part to come builds.

## Where it looked

| Directory | What it indexes |
| --- | --- |
| https://github.com/heilcheng/awesome-agent-skills | A curated list of skills |

## Stage 5

| Candidate | Slot | What it does | Licence | Last update | Security | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| [Sprite Kit](https://github.com/example/sprite-kit) | art-process | Slices sprite sheets and writes Godot SpriteFrames | [MIT](https://github.com/example/sprite-kit/blob/0123456/LICENSE) | 2026-12-30 | Read every file at 0123456: Python only, no network calls, no install hooks | Module candidate: its slicer fits the art-process slot |
| [Rig Kit](https://github.com/example/rig-kit) | rig-2d | Auto-rigs layered characters | [PolyForm Noncommercial 1.0.0](https://github.com/example/rig-kit/blob/89abcde/LICENSE.md) | 2026-11-02 | Read every file at 89abcde but its runtime, a binary that can't be read | Ideas only: noncommercial |
| [Sound Lab](https://soundlab.example.com) | audio | Sound effects from a description | [Terms of service](https://soundlab.example.com/terms) | 2026-12-15 | A hosted service: nothing to read; it sends each description to its servers | Module candidate: an optional provider behind the audio slot, nothing copied |
"""


COPYABLE_ONLY = ("a module candidate's licence must be MIT, Apache-2.0, BSD-2-Clause or BSD-3-Clause, by its SPDX "
                 "id, or it must be a service nothing is copied from (SPEC.md, \"Licences\")")


def scout(*args, cwd=ROOT):
    return subprocess.run([sys.executable, str(SCOUT), *args], cwd=cwd, capture_output=True, text=True, timeout=60)


class ReportCheckTest(unittest.TestCase):
    def report(self, text, name="2027-01-04.md"):
        folder = Path(tempfile.mkdtemp(prefix="ludwright-scout-"))
        self.addCleanup(shutil.rmtree, folder, True)
        (folder / name).write_text(text, encoding="utf-8")
        return scout("check", str(folder / name))

    def test_a_good_report_passes(self):
        out = self.report(GOOD)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("2027-01-04.md: 3 candidates, 0 problems", out.stdout)
        self.assertIn("Scout report check passed", out.stdout)
        for licence in ("Apache-2.0", "BSD-2-Clause", "BSD-3-Clause", "MIT OR Apache-2.0"):
            with self.subTest(licence):
                out = self.report(GOOD.replace("[MIT](", f"[{licence}]("))
                self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_planted_breaks_are_caught(self):
        cases = {
            "no licence link": (("[MIT](https://github.com/example/sprite-kit/blob/0123456/LICENSE)", "MIT"),
                                "Sprite Kit: no link to the licence file it read"),
            "no verdict": (("Module candidate: its slicer fits the art-process slot", "Looks promising"),
                           "Sprite Kit: no verdict"),
            "no slot": (("| art-process |", "|  |"), "Sprite Kit: no slot"),
            "a noncommercial module candidate": (("Ideas only: noncommercial", "Module candidate: the best rigger seen"),
                                                 f"Rig Kit: {COPYABLE_ONLY}, not PolyForm Noncommercial 1.0.0"),
            "a licence that isn't an SPDX id": (("[MIT](", "[BSD 3-Clause]("), f"Sprite Kit: {COPYABLE_ONLY}, not BSD 3-Clause"),
            "a slot SPEC doesn't name": (("| art-process |", "| level-editor |"),
                                         "Sprite Kit: level-editor isn't a slot SPEC.md names"),
            "a verdict with no reason": (("Ideas only: noncommercial", "Ideas only:"),
                                         "Rig Kit: its verdict gives no reason"),
            "no last update": (("| 2026-12-30 |", "| recently |"), "Sprite Kit: no last update"),
            "no security notes": (("| A hosted service: nothing to read; it sends each description to its servers |",
                                   "|  |"), "Sound Lab: no security notes"),
            "no link to the candidate": (("[Sprite Kit](https://github.com/example/sprite-kit)", "Sprite Kit"),
                                         "Sprite Kit: no link to where it lives"),
        }
        for label, ((old, new), expected) in cases.items():
            with self.subTest(label):
                self.assertEqual(GOOD.count(old), 1, label)
                out = self.report(GOOD.replace(old, new))
                self.assertEqual(out.returncode, 1, f"{label}: {out.stdout}")
                self.assertIn(expected, out.stdout)
                self.assertIn("Scout report check failed", out.stdout)

    def test_a_row_without_all_its_cells_and_a_wrong_date_are_caught(self):
        out = self.report(GOOD.replace(" | 2026-11-02 |", " |"))
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("Rig Kit: 6 cells, not 7", out.stdout)
        out = self.report(GOOD, name="2027-01-05.md")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("its heading says 2027-01-04, but its name says 2027-01-05", out.stdout)
        out = self.report(GOOD.split("## Stage 5")[0])
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("no table of candidates", out.stdout)

    def test_every_report_here_passes_and_the_seed_is_left_as_it_was_written(self):
        # The seed was done by hand before this check: its licences weren't read from each source's
        # own licence file, so the next report reads them, and the check leaves the seed alone.
        out = scout("check")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn(f"{SEED} is the seed, done by hand before this check", out.stdout)
        self.assertIn("python3 tools/scout.py check", (ROOT / "tools" / "ci.sh").read_text())


class SkillTest(unittest.TestCase):
    def test_the_skill_is_seeded_from_the_first_report(self):
        seed = (ROOT / SEED).read_text(encoding="utf-8")
        where = seed.split("## Where to look", 1)[1].split("\n## ", 1)[0]
        directories = (SKILL / "references" / "directories.md").read_text(encoding="utf-8")
        for url in re.findall(r"https://[^\s|,)]+", where):
            self.assertIn(url, directories)
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        for text in (SEED, "python3 tools/scout.py check", "Never install or run", "every file"):
            self.assertIn(text, skill)

    def test_each_lead_names_where_it_lives_and_a_slot_and_the_skill_reads_them(self):
        # Leads are tools Harsh or a session came across between scouts: the next scout reads each,
        # and its report's pull request takes off the list every lead it gave a verdict.
        sys.path.insert(0, str(ROOT))
        from tools.scout import slots
        known = slots()
        leads = (SKILL / "references" / "leads.md").read_text(encoding="utf-8")
        rows = [line for line in leads.splitlines()
                if line.startswith("| [")]
        self.assertTrue(rows, "leads.md lists no lead")
        for row in rows:
            lead, slot = [c.strip() for c in row.strip("|").split("|")][:2]
            self.assertRegex(lead, r"^\[[^\]]+\]\(https?://[^)\s]+\)$")
            for name in [s.strip() for s in slot.split(",")]:
                self.assertIn(name, known, f"{lead}: {name} isn't a slot SPEC.md names")
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("references/leads.md", skill)

    def test_the_template_has_the_columns_the_check_reads(self):
        template = (SKILL / "references" / "report-template.md").read_text(encoding="utf-8")
        self.assertIn("| Candidate | Slot | What it does | Licence | Last update | Security | Verdict |", template)


class DueTest(unittest.TestCase):
    """The monthly issue: due when no report is from this month, and closed once one is."""

    def setUp(self):
        self.world = World(self)
        self.lw = ludwright_copy(self.world.dir / "ludwright")

    def due(self, *args):
        return self.world.run(self.lw / "tools" / "scout.py", "due", *args, cwd=self.lw,
                              GITHUB_REPOSITORY=LUDWRIGHT_REPO)

    def issues(self):
        return self.world.issues(LUDWRIGHT_REPO)

    def test_the_scout_is_due_each_month_until_a_report_comes(self):
        out = self.due("--issue", "--today", "2027-01-01")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("The scout is due: the newest report, scout/2026-12-21.md, is from December 2026", out.stdout)
        self.assertIn("Opened #1: Scout due", out.stdout)
        (issue,) = self.issues()
        for text in (f"https://github.com/{LUDWRIGHT_REPO}/blob/main/scout/2026-12-21.md", '"run the scout"',
                     ".agents/maintainer/scout/SKILL.md", "art-process", "closes this issue"):
            self.assertIn(text, issue["body"])
        # A second run that month changes nothing.
        out = self.due("--issue", "--today", "2027-01-08")
        self.assertNotIn("Opened", out.stdout)
        self.assertEqual(len(self.issues()), 1)
        # The report comes, and the next run closes the issue.
        shutil.copy(self.lw / SEED, self.lw / "scout" / "2027-01-12.md")
        out = self.due("--issue", "--today", "2027-01-15")
        self.assertIn("Not due: scout/2027-01-12.md is this month's report", out.stdout)
        self.assertIn("Closed #1: Scout due", out.stdout)
        self.assertEqual(self.issues()[0]["state"], "closed")
        self.assertIn("scout/2027-01-12.md", self.world.comments(LUDWRIGHT_REPO, 1)[0])
        # Next month it's due again, in an issue of its own.
        out = self.due("--issue", "--today", "2027-02-01")
        self.assertIn("is from January 2027", out.stdout)
        self.assertIn("Opened #2: Scout due", out.stdout)

    def test_without_the_issue_it_only_says_so(self):
        out = self.due("--today", "2026-12-28")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Not due: scout/2026-12-21.md is this month's report", out.stdout)
        self.assertEqual(self.world.calls(), "")


class WiredTest(unittest.TestCase):
    def test_the_monthly_workflow_opens_the_issue_without_an_agent(self):
        text = (ROOT / ".github" / "workflows" / "scout.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r'cron: "\d+ \d+ 1 \* \*"')  # the first of each month
        for line in ("workflow_dispatch:", "issues: write", "run: python3 tools/scout.py due --issue",
                     "GH_TOKEN: ${{ github.token }}"):
            self.assertIn(line, text)


if __name__ == "__main__":
    unittest.main()
