"""The evaluator's data (tools/record_run.py): one CI run becomes run.json and a line in index.json.

Each test builds a small game repo's results/ and web/ in a temp folder, as the runner and
check_web.js leave them, records it into an empty site, and reads back what the evaluator reads.
The mood board's data is the game's style guide, read as stages.py's check reads it.
"""

import hashlib
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from tests.test_stages import tiny_png
from tools.record_run import parse_jobs, record, run_verdict, timeline

PASS_LOG = "START\nCHECKPOINT START frame=2\nCHECKPOINT READY frame=31\nCHECKPOINT COMPLETION frame=90\nRESULT checkpoints=3\n"
FIXTURE = Path(__file__).resolve().parent / "fixtures" / "game_repo"
PNG = tiny_png()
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

    def record(self, run_id, build=None, **kw):
        return record(self.site, meta(run_id, **kw), self.root / "results", self.root / "web", clips=self.root / "clips",
                      game=self.root, build=build)

    def build(self, commit="a" * 7):
        """A web build as tools/export_web.sh leaves it in build/web/."""
        build = self.root / "build" / "web"
        build.mkdir(parents=True)
        (build / "index.html").write_text("<!DOCTYPE html><title>game</title>")
        (build / "build.txt").write_text(f"branch main\ncommit {commit}\nbuilt 2026-12-20 10:00 UTC\n")
        return build

    def style_guide(self, *rows):
        """The fixture game repo's style guide and palette, with `rows` (reference, file, licence) added as
        references whose file is in style/references/."""
        shutil.copy(FIXTURE / "style-guide.md", self.root / "style-guide.md")
        (self.root / "style").mkdir()
        shutil.copy(FIXTURE / "style" / "palette.gpl", self.root / "style" / "palette.gpl")
        (self.root / "style" / "references").mkdir()
        guide = (self.root / "style-guide.md").read_text()
        for name, file, licence in rows:
            (self.root / "style" / "references" / file).write_bytes(PNG)
            guide += f"| {name} | `style/references/{file}` | Its colours | {licence} |\n"
        (self.root / "style-guide.md").write_text(guide)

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

    def test_a_game_with_no_style_guide_has_no_mood_board(self):
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        self.assertIsNone(self.record(12)["style"])

    def test_the_style_guide_is_kept_for_the_mood_board(self):
        self.style_guide(("A sketch of the box", "sketch.png", "own work"))
        run = self.record(13)
        style = run["style"]
        self.assertEqual(style["problems"], [])
        self.assertEqual(style["height"], 64)
        self.assertEqual(style["palette"][0], {"hex": "#3A3F4B", "name": "ground"})
        self.assertTrue(style["sections"]["Look"].startswith("Flat boxes on a plain ground"))
        self.assertIn("64 px", style["sections"]["Character height"])
        self.assertEqual(set(style["sections"]), {"Look", "Palette", "Character height", "Outline"})
        links = [r for r in style["references"] if "link" in r]
        self.assertEqual(len(links), 5)
        self.assertFalse(any("image" in r for r in links))
        # The picture is copied into the site once, named by its contents, and run.json points at it.
        (sketch,) = [r for r in style["references"] if "file" in r]
        name = hashlib.sha256(PNG).hexdigest()[:16] + ".png"
        self.assertEqual(sketch, {"name": "A sketch of the box", "file": "style/references/sketch.png",
                                  "take": "Its colours", "licence": "own work", "image": f"references/{name}"})
        self.assertEqual((self.site / "references" / name).read_bytes(), PNG)
        self.assertEqual(json.loads((self.site / "runs" / "13" / "run.json").read_text())["style"], style)

    def test_a_picture_shown_by_many_runs_is_stored_once(self):
        self.style_guide(("A sketch of the box", "sketch.png", "own work"), ("The same, again", "again.png", "CC0 1.0"))
        self.record(14)
        self.record(15)
        self.assertEqual(len(list((self.site / "references").iterdir())), 1)

    def test_a_picture_the_site_may_not_publish_is_not_copied(self):
        # The tests job fails such a style guide; the run is still recorded, and its mood board says why.
        self.style_guide(("A game's screenshot", "screenshot.png", "screenshot"))
        style = self.record(16)["style"]
        (screenshot,) = [r for r in style["references"] if "file" in r]
        self.assertNotIn("image", screenshot)
        self.assertFalse((self.site / "references").exists())
        self.assertTrue(any("doesn't let a public repo publish its file" in p for p in style["problems"]))

    def test_a_reference_outside_its_folder_is_never_copied(self):
        self.style_guide()
        outside = self.root / "results" / "secret.png"
        outside.write_bytes(PNG)
        guide = self.root / "style-guide.md"
        guide.write_text(guide.read_text() + "| Out | `style/references/../../results/secret.png` | Its colours | own work |\n")
        (link,) = [r for r in self.record(17)["style"]["references"] if "file" in r]
        self.assertNotIn("image", link)
        self.assertFalse((self.site / "references").exists())

    def test_a_private_repos_site_holds_the_run_its_dev_build_and_a_front_page(self):
        # A private repo's dev page on itch.io holds the newest run only, its dev build beside it, and a
        # front page that links both, since itch.io shows the page's index.html in a frame. Its links name
        # index.html: itch.io's file server answers a folder with "Object not found", where GitHub Pages and
        # a local server open the folder's index.html (Kris's first dev page, 2026-12-24).
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        run = self.record(7, build=self.build())
        self.assertEqual(run["dev_url"], "../dev/main/")  # from evaluator/, where the run's page is
        self.assertEqual((self.site / "dev" / "main" / "build.txt").read_text().splitlines()[1], "commit aaaaaaa")
        front = (self.site / "index.html").read_text()
        for part in ('<a href="dev/main/index.html">Play the dev build</a>',
                     '<a href="evaluator/index.html#run=7">This run in the evaluator</a>',
                     "main, commit aaaaaaa: <strong>PASS</strong>", 'href="https://github.com/you/game/actions/runs/7" '
                     'target="_blank"'):
            self.assertIn(part, front)

    def test_a_private_repos_site_with_no_dev_build_says_why(self):
        self.result("tests/game_test.gd", "FAIL", FAIL_LOG, reason="COMPLETION not reached")
        run = self.record(8, build=self.root / "build" / "web", jobs={**JOBS_OK, "dev": "skipped"})
        self.assertEqual(run["dev_url"], "")
        self.assertFalse((self.site / "dev").exists())
        front = (self.site / "index.html").read_text()
        self.assertIn("No dev build: the run's dev job didn't pass (skipped)", front)
        self.assertNotIn("Play the dev build", front)
        self.assertIn("<strong>FAIL</strong>: ", front)

    def test_the_front_page_escapes_the_branch(self):
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        self.build()
        run = record(self.site, {**meta(9), "branch": "claude/a<b>&c"}, self.root / "results", self.root / "web",
                     clips=self.root / "clips", game=self.root, build=self.root / "build" / "web")
        self.assertEqual(run["dev_url"], "../dev/claude-a-b--c/")
        front = (self.site / "index.html").read_text()
        self.assertIn("claude/a&lt;b&gt;&amp;c, commit", front)
        self.assertIn('<a href="dev/claude-a-b--c/index.html">', front)

    def test_no_link_on_a_dev_page_ends_at_a_folder(self):
        # itch.io's file server opens no folder's index.html, so every link the front page and the evaluator
        # make within the site names its file (the evaluator joins "index.html" to a run's dev_url, a folder).
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        self.record(7, build=self.build())
        front = (self.site / "index.html").read_text()
        evaluator = (self.site / "evaluator" / "index.html").read_text()
        links = re.findall(r'href="([^"]*)"', front) + re.findall(r'href: *"([^"]*)"', evaluator)
        self.assertIn("../index.html", links)
        for link in links:
            if not link.startswith(("https://", "#")):
                self.assertNotRegex(link.split("#")[0], r"(^|/)$", link)
        self.assertIn('link(run.dev_url + "index.html", "Play the dev build")', evaluator)

    def test_a_site_on_github_pages_gets_no_front_page_from_the_record(self):
        # tools/deploy_pages.sh writes that one, listing each branch's dev build.
        self.result("tests/game_test.gd", "PASS", PASS_LOG)
        self.record(10)
        self.assertFalse((self.site / "index.html").exists())

    def test_parse_jobs(self):
        self.assertEqual(parse_jobs("tests=success, web=failure,dev="),
                         {"tests": "success", "web": "failure", "dev": "unknown"})


if __name__ == "__main__":
    unittest.main()
