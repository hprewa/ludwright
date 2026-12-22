"""The evaluator's data (tools/record_run.py): one CI run becomes run.json and a line in index.json.

Each test builds a small game repo's results/ and web/ in a temp folder, as the runner and
check_web.js leave them, records it into an empty site, and reads back what the evaluator reads.
"""

import json
import tempfile
import unittest
from pathlib import Path

from tools.record_run import parse_jobs, record, run_verdict, timeline

PASS_LOG = "START\nCHECKPOINT START frame=2\nCHECKPOINT READY frame=31\nCHECKPOINT COMPLETION frame=90\nRESULT checkpoints=3\n"
FAIL_LOG = ("CHECKPOINT START frame=2\nCHECKPOINT READY frame=31\n"
            "CHECKPOINT_FAILED COMPLETION not reached within 300 frames state={\"screen\":\"play\"}\n")
JOBS_OK = {"tests": "success", "web": "success", "dev": "success"}


def meta(run_id, recorded="2026-12-20 10:00 UTC", jobs=None):
    return {"run_id": str(run_id), "attempt": 1, "repo": "you/game", "branch": "main", "commit": "a" * 40,
            "ludwright": "hprewa/ludwright@" + "b" * 40, "jobs": jobs or dict(JOBS_OK), "dev_url": "",
            "url": f"https://github.com/you/game/actions/runs/{run_id}", "recorded": recorded}


class RecordRunTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="ludwright-record-"))
        self.site = self.root / "site"
        (self.root / "results" / "logs").mkdir(parents=True)
        (self.root / "web").mkdir()

    def result(self, test, verdict, log_text, reason=None, failed=None):
        log = self.root / "results" / "logs" / f"t-{Path(test).stem}.log"
        log.write_text(log_text)
        state = log.with_suffix(".state.json")
        state.write_text('{"screen": "play"}')
        line = {"test": test, "verdict": verdict, "reason": reason, "log": str(log), "state": str(state)}
        if failed:
            line["failed_checkpoint"] = failed
        with (self.root / "results" / "results.jsonl").open("a") as f:
            f.write(json.dumps(line) + "\n")

    def record(self, run_id, **kw):
        return record(self.site, meta(run_id, **kw), self.root / "results", self.root / "web", clips=self.root / "clips")

    def clip(self, test, problems=()):
        """A clip as tools/clip.py leaves it in clips/: the MP4, Godot's output and its line in clips.json."""
        clips, stem = self.root / "clips", Path(test).stem
        clips.mkdir(exist_ok=True)
        (clips / f"{stem}.mp4").write_bytes(b"mp4")
        (clips / f"{stem}.log").write_text("Movie Maker mode enabled, recording movie in 1152x648 @ 60 FPS...\n")
        path = clips / "clips.json"
        rows = json.loads(path.read_text()) if path.is_file() else []
        rows.append({"test": test, "clip": f"{stem}.mp4", "log": f"{stem}.log", "frames": 122, "fps": 60,
                     "seconds": 2.033, "size": "1152x648", "renderer": "Mesa - llvmpipe (LLVM 20.1.2, 256 bits)",
                     "different_frames": 92, "test_exit": 0, "problems": list(problems)})
        path.write_text(json.dumps(rows))

    def test_timeline_reads_checkpoints_and_the_failed_one(self):
        tl = timeline(FAIL_LOG)
        self.assertEqual([(c["name"], c["frame"], c["reached"]) for c in tl],
                         [("START", 2, True), ("READY", 31, True), ("COMPLETION", None, False)])
        self.assertEqual(tl[-1]["reason"], "not reached within 300 frames")

    def test_timeline_adds_the_failed_checkpoint_when_the_log_stops_short(self):
        tl = timeline("CHECKPOINT START frame=2\n", failed="READY")
        self.assertEqual([(c["name"], c["reached"]) for c in tl], [("START", True), ("READY", False)])

    def test_a_passing_run_copies_its_evidence_and_the_page(self):
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        (self.root / "web" / "game_web-local.log").write_text(PASS_LOG)
        (self.root / "web" / "game_web-local.png").write_bytes(b"png")
        (self.root / "web" / "game_web-live-phone.log").write_text(PASS_LOG)
        run = self.record(1)
        self.assertEqual((run["verdict"], run["reason"]), ("PASS", None))
        dest = self.site / "runs" / "1"
        for name in ("run.json", "test1-game_test.log", "test1-game_test.state.json",
                     "web-game_web-local.log", "web-game_web-local.png", "web-game_web-live-phone.log"):
            self.assertTrue((dest / name).is_file(), name)
        self.assertTrue((self.site / "evaluator" / "index.html").is_file())
        plays = {(w["where"], w["device"]): w for w in run["web"]}
        self.assertEqual(set(plays), {("local", "keyboard"), ("live", "phone")})
        self.assertEqual(plays[("local", "keyboard")]["screenshot"], "web-game_web-local.png")
        self.assertIsNone(plays[("live", "phone")]["screenshot"])
        self.assertEqual(len(run["tests"][0]["timeline"]), 3)

    def test_each_clip_is_copied_next_to_the_run_and_listed(self):
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        self.clip("tests/game_test.gd")
        run = self.record(7, jobs={**JOBS_OK, "clip": "success"})
        dest = self.site / "runs" / "7"
        for name in ("clip-game_test.mp4", "clip-game_test.log"):
            self.assertTrue((dest / name).is_file(), name)
        (clip,) = run["clips"]
        self.assertEqual({k: clip[k] for k in ("test", "clip", "log", "frames", "fps", "seconds", "size", "problems")},
                         {"test": "tests/game_test.gd", "clip": "clip-game_test.mp4", "log": "clip-game_test.log",
                          "frames": 122, "fps": 60, "seconds": 2.033, "size": "1152x648", "problems": []})
        self.assertIn("llvmpipe", clip["renderer"])
        self.assertEqual(json.loads((dest / "run.json").read_text())["clips"], run["clips"])

    def test_a_run_with_no_clip_lists_none(self):
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        self.assertEqual(self.record(8)["clips"], [])

    def test_a_clip_job_that_failed_shows_but_doesnt_fail_the_run(self):
        # A clip shows how the game moves; it judges nothing, so the tests and web plays give the verdict.
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        self.clip("tests/game_test.gd", problems=["tests/game_test.gd: Godot wrote no frame"])
        run = self.record(9, jobs={**JOBS_OK, "clip": "failure"})
        self.assertEqual((run["verdict"], run["jobs"]["clip"]), ("PASS", "failure"))
        self.assertEqual(run["clips"][0]["problems"], ["tests/game_test.gd: Godot wrote no frame"])

    def test_the_first_failing_test_gives_the_runs_verdict(self):
        self.result("tests/a_test.gd", "PASS", PASS_LOG)
        self.result("tests/b_test.gd", "FAIL", FAIL_LOG, "COMPLETION not reached within 300 frames", "COMPLETION")
        run = self.record(2, jobs={"tests": "failure", "web": "skipped", "dev": "skipped"})
        self.assertEqual(run["verdict"], "FAIL")
        self.assertEqual(run["reason"], "tests/b_test.gd: COMPLETION not reached within 300 frames")

    def test_a_failed_web_play_fails_the_run(self):
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        (self.root / "web" / "game_web-live.log").write_text(FAIL_LOG)
        run = self.record(3, jobs={"tests": "success", "web": "success", "dev": "failure"})
        self.assertEqual(run["verdict"], "FAIL")
        self.assertEqual(run["reason"], "web, live, keyboard: COMPLETION not reached within 300 frames")

    def test_a_job_that_failed_before_any_test_ran(self):
        run = self.record(4, jobs={"tests": "failure", "web": "skipped", "dev": "skipped"})
        self.assertEqual(run["verdict"], "FAIL")
        self.assertEqual(run["reason"], "the tests job failure before any test ran: see the CI log")

    def test_no_test_and_no_failure_is_blocked(self):
        self.assertEqual(run_verdict([], [], JOBS_OK), ("BLOCKED", "no test ran"))

    def test_every_test_pending_passes_when_the_stage_check_passed(self):
        # Stage 2 leaves every test pending: no test is in "tests", and the tests job's stage
        # check ran each pending test and saw it fail as it should (Boat Cat's step 2.2 was BLOCKED).
        self.assertEqual(run_verdict([], [], JOBS_OK, pending=10),
                         ("PASS", "every test is pending (10): the stage check ran each one, and each "
                                  "failed as it should on the game as it is"))
        self.assertEqual(run_verdict([], [], {**JOBS_OK, "tests": "failure"}, pending=10)[0], "FAIL")

    def test_the_pending_count_comes_from_ludwright_json(self):
        config = self.root / "ludwright.json"
        config.write_text('{"game": "game", "tests": [], "pending": ["tests/a_test.gd", "tests/b_test.gd"]}')
        run = record(self.site, meta(12), self.root / "results", self.root / "web", config)
        self.assertEqual((run["verdict"], run["reason"][:27]), ("PASS", "every test is pending (2): "))

    def test_the_index_lists_newest_first_and_a_rerun_replaces_its_run(self):
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        self.record(10, recorded="2026-12-20 10:00 UTC")
        self.record(11, recorded="2026-12-20 11:00 UTC")
        self.record(10, recorded="2026-12-20 12:00 UTC", jobs={"tests": "success", "web": "success", "dev": "failure"})
        index = json.loads((self.site / "runs" / "index.json").read_text())
        self.assertEqual([r["run_id"] for r in index], ["10", "11"])
        self.assertEqual(index[0]["verdict"], "FAIL")
        self.assertEqual(index[1]["tests"], "1/1")

    def test_parse_jobs(self):
        self.assertEqual(parse_jobs("tests=success, web=failure,dev="),
                         {"tests": "success", "web": "failure", "dev": "unknown"})


if __name__ == "__main__":
    unittest.main()
