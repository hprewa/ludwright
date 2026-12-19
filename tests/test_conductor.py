"""The conductor's offline parts: reading PROGRESS.md, naming branches and links, the handover card."""

import unittest
from pathlib import Path

from tools.conductor import branch_name, dev_url, handover, is_prod_job, next_step, parse_progress, waiting_on_harsh

SAMPLE = """# Progress

## Part 1: Spec

- [x] Spec written
- [ ] Harsh ticks the Part 1 review checklist

## Part 2: Harness

- [x] 2.1 Create the repo
- [ ] 2.9a Dummy step, run by the conductor
- [ ] 2.10 Gate: Harsh runs it once
- [ ] 2.11 Something later
"""


class ConductorTest(unittest.TestCase):
    def test_next_step_skips_done_and_harsh_items(self):
        items = parse_progress(SAMPLE)
        step = next_step(items)
        self.assertEqual((step["id"], step["part"]), ("2.9a", "Part 2: Harness"))
        self.assertEqual([i["text"] for i in waiting_on_harsh(items)],
                         ["Harsh ticks the Part 1 review checklist", "Gate: Harsh runs it once"])

    def test_no_step_when_all_ours_are_done(self):
        self.assertIsNone(next_step(parse_progress("## P\n\n- [x] 1.1 a\n- [ ] 1.2 Harsh checks\n")))

    def test_real_progress_file_parses(self):
        items = parse_progress(Path("PROGRESS.md").read_text())
        self.assertTrue(any(i["id"] == "2.1" and i["done"] for i in items))

    def test_branch_and_dev_link(self):
        step = next_step(parse_progress(SAMPLE))
        self.assertEqual(branch_name(step), "claude/part2-9a-dummy-step-run-by")
        self.assertEqual(dev_url("claude/part2-9a-dummy-step-run-by"),
                         "https://hprewa.github.io/ludwright/dev/claude-part2-9a-dummy-step-run-by/")

    def test_prod_job_inside_the_game_workflow(self):
        # Jobs of a called workflow are named "<calling job> / <job>".
        self.assertTrue(is_prod_job("game / prod"))
        self.assertTrue(is_prod_job("prod"))
        self.assertFalse(is_prod_job("game / tests"))
        self.assertFalse(is_prod_job("game / production"))

    def test_handover_card(self):
        step = next_step(parse_progress(SAMPLE))
        card = handover(step, "https://pr/1", "https://dev/", [("tests", "success"), ("dev", "success")],
                        ["built: win text changed", "not assessed: how it feels"])
        self.assertIn("**Step 2.9a: Dummy step, run by the conductor**", card)
        self.assertIn("- CI: tests success, dev success", card)
        self.assertIn("| win text changed | built |", card)
        self.assertIn("| how it feels | not assessed |", card)
        self.assertTrue(card.splitlines()[-3] == "Not yet played by a person.")

    def test_handover_refuses_an_unknown_mark(self):
        step = next_step(parse_progress(SAMPLE))
        with self.assertRaises(ValueError):
            handover(step, "", "", [], ["done: something"])


if __name__ == "__main__":
    unittest.main()
