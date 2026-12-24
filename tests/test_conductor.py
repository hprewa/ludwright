"""The conductor's offline parts: reading PROGRESS.md, naming branches and links, the handover card, and
the brief's lines it takes from CI's log."""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.conductor import (brief_lines, branch_name, dev_line, main_dev_line, milestone_line, dev_links, dev_url, handover, is_prod_job, next_step, parse_progress,
                             update_step,
                             person_of, repo_from_url, waiting_on)

REPO = Path(__file__).resolve().parent.parent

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
        self.assertEqual([i["text"] for i in waiting_on(items)],
                         ["Harsh ticks the Part 1 review checklist", "Gate: Harsh runs it once"])

    def test_in_a_game_repo_the_person_is_the_one_ludwright_json_names(self):
        # Onboarding writes the person's handle; repos made before it, and Ludwright's own, are Harsh's.
        self.assertEqual(person_of({"person": "pixelfox"}), "pixelfox")
        self.assertEqual(person_of({"person": None}), "Harsh")
        self.assertEqual(person_of(None), "Harsh")
        items = parse_progress("## Part 1: Start\n\n- [x] 1.1 Set up\n- [ ] 1.2 Gate: pixelfox plays it\n"
                               "- [ ] 1.3 Start the art\n", "pixelfox")
        self.assertEqual([i["text"] for i in waiting_on(items)], ["Gate: pixelfox plays it"])
        self.assertEqual(next_step(items)["id"], "1.3")
        # A whole word only: a person called art doesn't own a step that says start.
        items = parse_progress("## P\n\n- [ ] 1.1 Start the first pass\n- [ ] 1.2 Gate: art's play\n", "art")
        self.assertEqual((next_step(items)["id"], [i["id"] for i in waiting_on(items)]), ("1.1", ["1.2"]))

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

    def test_status_names_the_branchs_dev_build_where_it_went(self):
        # `status` gave a private repo's dead GitHub Pages link (Kris's session, milestone 1, 2026-12-24).
        self.assertEqual(dev_line("You/game", "main", {"dev_page": None}, private=False),
                         "Dev build: https://you.github.io/game/dev/main/")
        line = dev_line("you/game", "main", {"dev_page": "https://you.itch.io/game-dev"}, private=True)
        self.assertTrue(line.startswith("Dev build: https://you.itch.io/game-dev, restricted"), line)
        line = dev_line("you/game", "main", {"dev_page": None}, private=True)
        self.assertTrue(line.startswith("Dev build: none, since the repo is private"), line)
        self.assertNotIn("github.io", line)

    def test_prod_names_mains_dev_build_where_it_went(self):
        # A private repo's Pages link is dead (Kris's session, 2026-12-24); its restricted page holds the newest
        # run of any branch.
        self.assertEqual(main_dev_line("You/game", {"dev_page": None}, private=False),
                         "Dev build of main: https://you.github.io/game/dev/main/")
        self.assertEqual(main_dev_line("you/game", {"dev_page": "https://you.itch.io/game-dev"}, private=True),
                         "Dev builds: https://you.itch.io/game-dev, restricted; it holds the newest run of any branch, "
                         "main's until another branch's run replaces it")
        line = main_dev_line("you/game", {"dev_page": None}, private=True)
        self.assertTrue(line.startswith("Dev build of main: none, since the repo is private"), line)
        self.assertNotIn("github.io", line)

    def test_the_dev_links_follow_where_the_run_went(self):
        game = {"dev_page": ""}
        # A public repo's: GitHub Pages.
        self.assertEqual(dev_links("You/game", "main", game, 42, private=False),
                         ("https://you.github.io/game/dev/main/", "https://you.github.io/game/evaluator/#run=42", None))
        # A private repo's restricted itch.io page holds both, so the card links it once.
        dev, evaluator, none = dev_links("you/game", "main", {"dev_page": "https://you.itch.io/game-dev"}, 42, private=True)
        self.assertEqual((dev, evaluator, none), ("https://you.itch.io/game-dev, restricted: its front page links the "
                                                  "dev build and this run in the evaluator", None, None))
        # A private repo with no such page publishes neither: Pages is public whatever the repo's visibility.
        self.assertEqual(dev_links("you/game", "main", game, 42, private=True), (None, None, (
            "the repo is private, and ludwright.json names no restricted itch.io page for its dev builds (dev_itch): "
            "the onboarding skill's handoff \"Keep the repo private\"")))

    def test_a_card_with_no_dev_build_says_why_and_asks_for_no_play(self):
        step = next_step(parse_progress(SAMPLE))
        card = handover(step, "https://pr/1", None, [("tests", "success")], ["built: a check"], itch="https://you.itch.io/game",
                        no_dev="the repo is private")
        self.assertIn("- Dev build: none: the repo is private", card)
        self.assertNotIn("Play the dev build", card)
        self.assertEqual(card.splitlines()[-1], "Merging the pull request is your approval: it publishes prod to "
                                                "https://you.itch.io/game.")

    def test_an_update_of_ludwright_has_its_own_card(self):
        # conductor.py update's branch is no PROGRESS.md step: its card is named for the commit it moves to.
        step = update_step("claude/update-ludwright-1a2b3c4")
        self.assertEqual(step, {"id": None, "text": "Update Ludwright to 1a2b3c4"})
        card = handover(step, "https://pr/7", "https://dev/", [("tests", "success")], ["built: both pins at 1a2b3c4"])
        self.assertEqual(card.splitlines()[0], "**Update Ludwright to 1a2b3c4**")
        self.assertIn("| both pins at 1a2b3c4 | built |", card)
        for branch in ("claude/part6-3-updates", "claude/update-ludwright-", "claude/update-ludwright-1A2B3C4", "main"):
            self.assertIsNone(update_step(branch), branch)

    def test_start_takes_the_step_from_main_not_from_an_unmerged_branch(self):
        root = Path(tempfile.mkdtemp(prefix="ludwright-start-"))
        self.addCleanup(shutil.rmtree, root, True)
        git = lambda *a, cwd=root / "work": subprocess.run(["git", *a], cwd=cwd, capture_output=True, text=True, check=True)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(root / "origin.git")], check=True)
        subprocess.run(["git", "clone", "-q", str(root / "origin.git"), str(root / "work")], check=True, capture_output=True)
        git("config", "user.email", "t@example.com"), git("config", "user.name", "t")
        progress = root / "work" / "PROGRESS.md"
        progress.write_text("# Progress\n\n## Part 2: Harness\n\n- [x] 2.1 Done already\n")
        git("add", "-A"), git("commit", "-qm", "main"), git("push", "-q", "origin", "HEAD:main")
        git("checkout", "-qb", "claude/unmerged")
        progress.write_text(progress.read_text() + "- [ ] 2.2 Written on a branch not merged yet\n")
        git("commit", "-qam", "unmerged")
        run = subprocess.run([sys.executable, str(REPO / "tools" / "conductor.py"), "start"], cwd=root / "work", capture_output=True, text=True)
        self.assertEqual(run.returncode, 1)
        self.assertIn("No open step of ours on main", run.stderr)
        self.assertEqual(git("branch", "--show-current").stdout.strip(), "claude/unmerged")

    def test_the_brief_lines_come_from_the_stage_check_in_ci_s_log(self):
        # A job's log as GitHub serves it: a timestamp before every line.
        log = "\n".join(f"2026-12-21T07:01:35.{i:07d}Z {line}" for i, line in enumerate([
            "Feature loop check passed: 4 of design.md's 8 mechanics are built.",
            "Passing, in \"tests\":",
            "- tests/title_test.gd: PASS",
            "Milestone 1 of 3 is built: the person plays it at its gate. Milestone 2 comes next, on a branch of its own.",
            "The brief, line by line, for the handover card:",
            "- built: The game boots and shows its title",
            "- built: Holding `move_right` slides the cat right (new in this step)",
            "- missing: Catching 20 fish wins",
            "- not assessed: Avoid: A timer | a clock *(answer 6)*.",
            "##[group]Run actions/upload-artifact@v7",
        ]))
        self.assertEqual(brief_lines(log), [
            "built: The game boots and shows its title",
            "built: Holding `move_right` slides the cat right (new in this step)",
            "missing: Catching 20 fish wins",
            "not assessed: Avoid: A timer | a clock *(answer 6)*.",
        ])
        self.assertEqual(brief_lines("Tests-first check passed: each of design.md's 8 mechanics has a test"), [])
        step = next_step(parse_progress(SAMPLE))
        card = handover(step, "https://pr/1", "https://dev/", [], brief_lines(log) + ["built: the right arrow"])
        self.assertIn("| Holding `move_right` slides the cat right (new in this step) | built |", card)
        self.assertIn("| Avoid: A timer \\| a clock *(answer 6)*. | not assessed |", card)
        self.assertIn("| the right arrow | built |", card)
        # The milestone's line goes on the card, above "Not yet played by a person".
        self.assertEqual(milestone_line(log), "Milestone 1 of 3 is built: the person plays it at its gate. "
                                              "Milestone 2 comes next, on a branch of its own.")
        self.assertIsNone(milestone_line("Feature loop check passed"))
        card = handover(step, "https://pr/1", "https://dev/", [], brief_lines(log), milestone=milestone_line(log))
        self.assertIn("\n\nMilestone 1 of 3 is built: the person plays it at its gate. Milestone 2 comes next, on a "
                      "branch of its own.\n\nNot yet played by a person.", card)

    def test_handover_refuses_an_unknown_mark(self):
        step = next_step(parse_progress(SAMPLE))
        with self.assertRaises(ValueError):
            handover(step, "", "", [], ["done: something"])


if __name__ == "__main__":
    unittest.main()
