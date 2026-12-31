"""The game workflow's queues must not lose a merge's publish.

A job with a concurrency group waits in a queue the whole repo shares, and GitHub keeps only
one job waiting in it: a newer one cancels the one already waiting. If a later job needs the
waiting one, a push to any branch can cancel it and skip that later job. That is how a merge to
Kris's main lost its prod push (its PR #24) while a branch's run queued behind it. So a job
that other jobs need takes no concurrency group; its pushes retry instead.
"""

import re
import unittest
from pathlib import Path

WORKFLOW = Path(__file__).resolve().parent.parent / ".github" / "workflows" / "game.yml"


def jobs(text):
    """Each job's needs and concurrency group, read from the workflow's two-space job keys."""
    body = text.split("\njobs:\n", 1)[1]
    found = {}
    for block in re.split(r"\n(?=  [a-z][a-z0-9_-]*:\n)", "\n" + body):
        head = re.match(r"\n?  ([a-z][a-z0-9_-]*):\n", block)
        if not head:
            continue
        needs = re.search(r"^    needs: (.+)$", block, re.M)
        group = re.search(r"^    concurrency:\n      group: (.+)$", block, re.M)
        found[head.group(1)] = {
            "needs": re.findall(r"[a-z][a-z0-9_-]*", needs.group(1)) if needs else [],
            "group": group.group(1).strip() if group else None,
        }
    return found


class QueueTest(unittest.TestCase):
    def test_the_workflow_is_read(self):
        found = jobs(WORKFLOW.read_text())
        self.assertIn("prod", found)
        self.assertIn("dev", found["prod"]["needs"])

    def test_no_needed_job_waits_in_a_shared_queue(self):
        found = jobs(WORKFLOW.read_text())
        needed = {need for job in found.values() for need in job["needs"]}
        for name in sorted(needed):
            with self.subTest(job=name):
                self.assertIsNone(
                    found[name]["group"],
                    f"{name} waits in the '{found[name]['group']}' queue, and other jobs need it: "
                    "a branch's run can cancel it while it waits and skip them",
                )


class TimeTest(unittest.TestCase):
    """The jobs that play every test grow with a game's tests: Kris's 25 outgrew 20 minutes in each
    (its PRs #31 and #34), and the dev job's cancellation took the dev build and prod with it."""

    def test_the_jobs_that_play_every_test_have_room_to_grow(self):
        text = WORKFLOW.read_text()
        least = {"tests": 40, "clip": 60, "dev": 90}
        for name, minutes in least.items():
            with self.subTest(job=name):
                block = re.search(rf"\n  {name}:\n(.*?)(?=\n  [a-z][a-z0-9_-]*:\n|\Z)", text, re.S)[1]
                limit = int(re.search(r"^    timeout-minutes: (\d+)$", block, re.M)[1])
                self.assertGreaterEqual(limit, minutes, f"{name} stops after {limit} minutes")


if __name__ == "__main__":
    unittest.main()
