"""The files that carry the project between sessions: AGENTS.md for every agent, PROGRESS.md kept current.

PROGRESS.md is the project's memory, so CI holds it to two rules: every done step has an
evidence line under it, and "Now" names the step the conductor would run next. A branch that
ticks its step but leaves the record behind fails here, before Harsh sees it.
"""

import re
import unittest
from pathlib import Path

from tools.conductor import ITEM, STEP_ID, next_step, parse_progress

ROOT = Path(__file__).resolve().parent.parent
PROGRESS = ROOT / "PROGRESS.md"


def now_lines(text):
    """The lines of the "## Now" section."""
    lines, inside = [], False
    for line in text.splitlines():
        if line.startswith("## "):
            inside = line.strip() == "## Now"
        elif inside:
            lines.append(line)
    return lines


def steps_without_evidence(text):
    """Ids of done steps with no indented evidence line right under them."""
    lines = text.splitlines() + [""]
    missing = []
    for line, below in zip(lines, lines[1:]):
        item = ITEM.match(line)
        step = item and STEP_ID.match(item.group(2).strip())
        if step and item.group(1) == "x" and not re.match(r"^\s+- \S", below):
            missing.append(step.group(1))
    return missing


def now_problem(text):
    """Why "Now" disagrees with the conductor's next step, or None when it agrees."""
    lines = [line for line in now_lines(text) if line.startswith("- Next step:")]
    if len(lines) != 1:
        return 'Now needs exactly one "- Next step:" line'
    said = lines[0].split(":", 1)[1].split()
    step = next_step(parse_progress(text))
    want = step["id"] if step else "none"
    if not said or said[0].rstrip(",.;") != want:
        return f"Now says {lines[0]!r}, but the next step is {want}"
    return None


GOOD = """# Progress

## Now

- Last step: 2.2 Test runner
- Next step: 2.3 Failure cases

## Part 2: Harness

- [x] 2.1 Create the repo
  - PR #1, merged 2026-12-18.
- [x] 2.2 Test runner
  - PR #2, merged 2026-12-18.
- [ ] 2.3 Failure cases
- [ ] 2.4 Gate: Harsh reads a results file
"""

# 2.3 done and recorded; the only open item left is Harsh's, so there is no next step of ours.
WAITING = GOOD.replace("- [ ] 2.3 Failure cases", "- [x] 2.3 Failure cases\n  - PR #3, merged 2026-12-18.").replace(
    "- Next step: 2.3 Failure cases", "- Next step: none, Harsh's gate 2.4 is next")

# Planted: 2.3 is ticked with no evidence line, and Now still names it as the next step.
STALE = GOOD.replace("- [ ] 2.3 Failure cases", "- [x] 2.3 Failure cases")


class ProjectFilesTest(unittest.TestCase):
    def test_claude_md_imports_agents_md(self):
        self.assertTrue((ROOT / "AGENTS.md").is_file())
        self.assertIn("@AGENTS.md", (ROOT / "CLAUDE.md").read_text().split())

    def test_every_done_step_has_evidence(self):
        self.assertEqual(steps_without_evidence(PROGRESS.read_text()), [])

    def test_now_names_the_next_step(self):
        self.assertIsNone(now_problem(PROGRESS.read_text()))

    def test_a_current_record_passes(self):
        for text in (GOOD, WAITING):
            self.assertEqual(steps_without_evidence(text), [])
            self.assertIsNone(now_problem(text))

    def test_a_stale_record_fails(self):
        self.assertEqual(steps_without_evidence(STALE), ["2.3"])
        self.assertIn("the next step is none", now_problem(STALE))
        self.assertEqual(now_problem(GOOD.replace("- Next step: 2.3", "- Next step: 2.33")),
                         "Now says '- Next step: 2.33 Failure cases', but the next step is 2.3")
        self.assertEqual(now_problem(GOOD.replace("- Next step:", "- Next:")),
                         'Now needs exactly one "- Next step:" line')


if __name__ == "__main__":
    unittest.main()
