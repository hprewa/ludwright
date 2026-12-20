"""The conductor's offline parts: reading PROGRESS.md, naming branches and links, the handover card."""

import unittest
from pathlib import Path

from tools.conductor import (branch_name, dev_url, handover, is_prod_job, next_step, parse_progress,
                             repo_from_url, waiting_on_harsh)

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
        self.assertEqual(dev_url("hprewa/ludwright", "claude/part2-9a-dummy-step-run-by"),
                         "https://hprewa.github.io/ludwright/dev/claude-part2-9a-dummy-step-run-by/")
        # Pages serves an owner's repos from the owner's name in lower case.
        self.assertEqual(dev_url("Hprewa/ludwright-demo", "main"), "https://hprewa.github.io/ludwright-demo/dev/main/")

    def test_repo_from_origin(self):
        for url in ("https://github.com/hprewa/ludwright-demo", "https://github.com/hprewa/ludwright-demo.git",
                    "git@github.com:hprewa/ludwright-demo.git", "http://proxy@127.0.0.1:8080/git/hprewa/ludwright-demo"):
            self.assertEqual(repo_from_url(url), "hprewa/ludwright-demo", url)
        with self.assertRaises(ValueError):
            repo_from_url("not a url")

    def test_prod_job_inside_the_game_workflow(self):
        # Jobs of a called workflow are named "<calling job> / <job>".
        self.assertTrue(is_prod_job("game / prod"))
        self.assertTrue(is_prod_job("prod"))
        self.assertFalse(is_prod_job("game / tests"))
        self.assertFalse(is_prod_job("game / production"))

    def test_handover_card(self):
        step = next_step(parse_progress(SAMPLE))
        card = handover(step, "https://pr/1", "https://dev/", [("tests", "success"), ("dev", "success")],
                        ["built: win text changed", "not assessed: how it feels"], itch="https://you.itch.io/game",
                        evaluator="https://you.github.io/game/evaluator/#run=42")
        self.assertIn("**Step 2.9a: Dummy step, run by the conductor**", card)
        self.assertIn("- Dev build: https://dev/", card)
        self.assertIn("- This run in the evaluator: https://you.github.io/game/evaluator/#run=42", card)
        self.assertIn("- CI: tests success, dev success", card)
        self.assertIn("| win text changed | built |", card)
        self.assertIn("| how it feels | not assessed |", card)
        self.assertEqual(card.splitlines()[-3:], [
            "Not yet played by a person.", "",
            "Play the dev build. Merging the pull request is your approval: it publishes prod to https://you.itch.io/game."])

    def test_handover_in_a_repo_without_a_game(self):
        # Like Ludwright itself: no dev build to play, and no prod.
        step = next_step(parse_progress(SAMPLE))
        card = handover(step, "https://pr/1", None, [("ludwright", "success")], ["built: a check"])
        self.assertNotIn("Dev build", card)
        self.assertNotIn("evaluator", card)
        self.assertEqual(card.splitlines()[-1], "Merging the pull request is your approval.")
        no_itch = handover(step, "https://pr/1", "https://dev/", [], ["built: a check"])
        self.assertEqual(no_itch.splitlines()[-1], "Play the dev build. Merging the pull request is your approval.")

    def test_handover_refuses_an_unknown_mark(self):
        step = next_step(parse_progress(SAMPLE))
        with self.assertRaises(ValueError):
            handover(step, "", "", [], ["done: something"])


if __name__ == "__main__":
    unittest.main()
