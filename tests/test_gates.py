"""Process gates (tools/gates.py): DECISIONS.md only grows at the bottom, and main's ruleset.

The DECISIONS.md gate runs in CI, in this repo and every game repo. These tests build small git
repos with planted histories: a branch that appends passes; one that edits, deletes or inserts
an old line fails, and so does a merge to main that does. The ruleset is checked as data: what
Ludwright asks GitHub for, and what it reads back.
"""

import subprocess
import tempfile
import unittest
from pathlib import Path

from tools.gates import decisions_problem, required_checks, ruleset, ruleset_problems

OLD = "# Decisions\n\n- 2026-12-18: Godot 4.8. Why: headless.\n- 2026-12-19: MIT.\n"


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()


class DecisionsGateTest(unittest.TestCase):
    def repo(self, text=OLD):
        """A repo whose main has DECISIONS.md, now on a branch made from it."""
        root = Path(tempfile.mkdtemp(prefix="ludwright-gates-"))
        self.addCleanup(subprocess.run, ["rm", "-rf", str(root)])
        git(root, "init", "-q", "-b", "main")
        git(root, "config", "user.email", "t@example.com")
        git(root, "config", "user.name", "t")
        (root / "DECISIONS.md").write_text(text)
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", "start")
        git(root, "checkout", "-q", "-b", "claude/step")
        return root

    def commit_new(self, root, text):
        (root / "DECISIONS.md").write_text(text)
        git(root, "add", "-A")
        git(root, "commit", "-qm", "add")

    def commit(self, root, text):
        (root / "DECISIONS.md").write_text(text)
        git(root, "commit", "-qam", "change")

    def test_appending_passes(self):
        root = self.repo()
        self.commit(root, OLD + "- 2026-12-20: New. Why: because.\n")
        self.assertIsNone(decisions_problem(root, "main"))

    def test_no_change_passes(self):
        self.assertIsNone(decisions_problem(self.repo(), "main"))

    def test_a_file_new_on_the_branch_passes(self):
        root = self.repo()
        git(root, "checkout", "-q", "main")
        git(root, "rm", "-q", "DECISIONS.md")
        git(root, "commit", "-qm", "none yet")
        git(root, "checkout", "-q", "-B", "claude/first", "main")
        self.commit_new(root, OLD)
        self.assertIsNone(decisions_problem(root, "main"))

    def test_planted_edits_fail(self):
        cases = {
            "edited": OLD.replace("MIT.", "Apache-2.0.") + "- 2026-12-20: New.\n",
            "deleted": OLD.replace("- 2026-12-19: MIT.\n", ""),
            "inserted above the bottom": OLD.replace("- 2026-12-19", "- 2026-12-20: Wedged in.\n- 2026-12-19"),
        }
        for name, text in cases.items():
            with self.subTest(name):
                root = self.repo()
                self.commit(root, text)
                problem = decisions_problem(root, "main")
                self.assertIsNotNone(problem)
                self.assertIn("only grow at the bottom", problem)
                self.assertIn("line 4", problem)

    def test_a_missing_file_fails(self):
        root = self.repo()
        git(root, "rm", "-q", "DECISIONS.md")
        git(root, "commit", "-qm", "gone")
        self.assertIn("no DECISIONS.md", decisions_problem(root, "main"))

    def test_on_main_a_merge_is_checked_against_main_before_it(self):
        root = self.repo()
        self.commit(root, OLD.replace("MIT.", "GPL."))
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--no-ff", "-m", "Merge the step", "claude/step")
        self.assertIn("line 4", decisions_problem(root, "main"))
        good = self.repo()
        self.commit(good, OLD + "- 2026-12-20: New.\n")
        git(good, "checkout", "-q", "main")
        git(good, "merge", "-q", "--no-ff", "-m", "Merge the step", "claude/step")
        self.assertIsNone(decisions_problem(good, "main"))

    def test_in_a_subfolder_the_folders_file_is_checked(self):
        root = self.repo()
        (root / "game_repo").mkdir()
        (root / "game_repo" / "DECISIONS.md").write_text(OLD)
        git(root, "add", "-A")
        git(root, "commit", "-qm", "sub")
        git(root, "checkout", "-q", "main")
        git(root, "merge", "-q", "--ff-only", "claude/step")
        git(root, "checkout", "-q", "-b", "claude/two")
        (root / "game_repo" / "DECISIONS.md").write_text(OLD.replace("MIT.", "BSD."))
        git(root, "commit", "-qam", "edit")
        self.assertIsNone(decisions_problem(root, "main"))
        self.assertIn("line 4", decisions_problem(root / "game_repo", "main"))


class RulesetTest(unittest.TestCase):
    def test_required_checks(self):
        self.assertEqual(required_checks(game=True), ["game / tests", "game / web", "game / dev"])
        self.assertEqual(required_checks(game=False), ["ludwright", "game / tests", "game / web", "game / dev"])

    def test_the_ruleset_asks_for_green_merges_only(self):
        r = ruleset(["game / tests"])
        self.assertEqual(r["enforcement"], "active")
        self.assertEqual(r["conditions"]["ref_name"]["include"], ["~DEFAULT_BRANCH"])
        self.assertEqual(r["bypass_actors"], [])
        types = {rule["type"]: rule.get("parameters") for rule in r["rules"]}
        self.assertEqual(set(types), {"deletion", "non_fast_forward", "pull_request", "required_status_checks"})
        self.assertFalse(types["required_status_checks"]["strict_required_status_checks_policy"])
        self.assertEqual([c["context"] for c in types["required_status_checks"]["required_status_checks"]], ["game / tests"])

    def test_problems_with_the_rules_github_reports(self):
        want = ["game / tests", "game / web"]
        active = [{"type": t} for t in ("deletion", "non_fast_forward", "pull_request")] + [
            {"type": "required_status_checks", "parameters": {"required_status_checks": [{"context": c} for c in want]}}]
        self.assertEqual(ruleset_problems(active, want), [])
        self.assertEqual(ruleset_problems([], want), [
            "main can be deleted", "main can be force-pushed", "main takes pushes without a pull request",
            "main doesn't require these checks to pass: game / tests, game / web"])
        self.assertEqual(ruleset_problems(active[:3] + [{"type": "required_status_checks", "parameters": {
            "required_status_checks": [{"context": "game / tests"}]}}], want),
            ["main doesn't require these checks to pass: game / web"])


if __name__ == "__main__":
    unittest.main()
