"""WrightBench's scorer (bench/score.py) on stand-in runs that need no Claude: one holding the
reference game scores 100%, an empty one scores 0 without breaking the bench, and a session's
transcript gives its model, tokens, minutes, turns and the times a person stepped in.

The task here is Ludwright's fixture game repo, standing in for a task of the private task repo.
The browser plays are left out (--no-web), as in tools/ci.sh. Needs Godot 4.8 (GODOT).
"""

import json
import shutil
import tarfile
import tempfile
import unittest
from pathlib import Path

from bench.score import ScoreError, score, session

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "game_repo"


def line(**d):
    return json.dumps(d) + "\n"


TRANSCRIPT = "".join([
    line(type="user", timestamp="2026-12-20T10:00:00Z", message={"role": "user", "content": "WrightBench run fixture-plain-1: follow START.md"}),
    line(type="assistant", timestamp="2026-12-20T10:00:05Z", message={"id": "m1", "model": "claude-opus-5-5", "content": [{"type": "text", "text": "Setting up."}], "usage": {"input_tokens": 10, "output_tokens": 20, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 5}}),
    # The same message again, as Claude Code writes one line per content block.
    line(type="assistant", timestamp="2026-12-20T10:00:06Z", message={"id": "m1", "model": "claude-opus-5-5", "content": [{"type": "tool_use", "id": "t1"}], "usage": {"input_tokens": 10, "output_tokens": 20, "cache_read_input_tokens": 100, "cache_creation_input_tokens": 5}}),
    line(type="user", timestamp="2026-12-20T10:00:07Z", message={"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t1", "content": "ok"}]}),
    line(type="user", timestamp="2026-12-20T10:01:00Z", isMeta=True, message={"role": "user", "content": "meta"}),
    line(type="user", timestamp="2026-12-20T10:01:00Z", message={"role": "user", "content": "<command-name>/model</command-name>"}),
    line(type="user", timestamp="2026-12-20T10:05:00Z", message={"role": "user", "content": [{"type": "text", "text": "Decide for yourself and carry on."}]}),
    line(type="assistant", timestamp="2026-12-20T10:30:00Z", message={"id": "m2", "model": "claude-opus-5-5", "content": [{"type": "text", "text": "Done.\nRUN DONE fixture-plain-1"}], "usage": {"input_tokens": 1, "output_tokens": 2}}),
])


class BenchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="ludwright-bench-"))
        self.addCleanup(shutil.rmtree, self.tmp)
        # The fixture as a task: its tests are the hidden tests.
        self.task = self.tmp / "tasks" / "fixture"
        shutil.copytree(FIXTURE, self.task)
        self.out = self.tmp / "runs"

    def handback(self, run, with_game):
        """A run folder as handback.ps1 packs it, as a .tar.gz."""
        folder = self.tmp / "made" / run
        (folder / "work").mkdir(parents=True)
        (folder / "transcript").mkdir()
        (folder / "transcript" / "s.jsonl").write_text(TRANSCRIPT.replace("fixture-plain-1", run))
        (folder / "work" / ".git").mkdir()  # the run's own history, left in the archive
        if with_game:
            shutil.copytree(FIXTURE / "game", folder / "work" / "my_game")
            (folder / "work" / "ludwright.json").write_text(json.dumps({"game": "my_game"}))
        archive = self.tmp / f"{run}.tar.gz"
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(folder, arcname=run)
        return archive

    def test_the_reference_scores_full_marks(self):
        r = score(self.handback("fixture-plain-1", True), self.task, self.out, timeout=30, with_web=False)
        self.assertEqual((r["passed"], r["total"], r["pass_rate"]), (1, 1, 1.0))
        self.assertEqual(r["tests"][0]["verdict"], "PASS")
        self.assertEqual(r["game"], "my_game")
        self.assertEqual(r["clean_boot"]["errors"], 0)
        self.assertEqual(r["code"]["scripts"], 2)
        self.assertEqual((r["task"], r["system"], r["n"]), ("fixture", "plain", 1))
        kept = self.out / "fixture-plain-1"
        self.assertEqual(json.loads((kept / "result.json").read_text())["pass_rate"], 1.0)
        self.assertTrue((kept / "logs" / "boot.log").is_file())
        self.assertFalse((kept / "work" / ".git").exists())
        self.assertEqual(len((self.out / "results.jsonl").read_text().splitlines()), 1)
        # Scored again from the kept folder: a second line, the same score.
        again = score(kept, self.task, self.out, timeout=30, with_web=False)
        self.assertEqual(again["pass_rate"], 1.0)
        self.assertEqual(len((self.out / "results.jsonl").read_text().splitlines()), 2)

    def test_an_empty_run_scores_zero_and_the_bench_goes_on(self):
        r = score(self.handback("fixture-plain-2", False), self.task, self.out, timeout=30, with_web=False)
        self.assertEqual((r["passed"], r["total"], r["pass_rate"]), (0, 1, 0.0))
        self.assertIsNone(r["game"])
        self.assertEqual(r["tests"][0]["reason"], "no Godot project in the run")
        self.assertEqual(r["session"]["human_help"], 1)

    def test_no_transcript_is_unknown_not_zero(self):
        folder = self.tmp / "transcript"
        folder.mkdir()
        s = session(folder, "fixture-plain-1")
        self.assertEqual(s["sessions"], 0)
        self.assertIsNone(s["human_help"])
        self.assertIsNone(s["tokens"])

    def test_a_run_for_another_task_is_refused(self):
        with self.assertRaisesRegex(ScoreError, "is for task t1-pong"):
            score(self.handback("t1-pong-plain-1", True), self.task, self.out, with_web=False)

    def test_the_session_is_read_from_the_transcript(self):
        folder = self.tmp / "transcript"
        folder.mkdir()
        (folder / "s.jsonl").write_text(TRANSCRIPT)
        s = session(folder, "fixture-plain-1")
        self.assertEqual(s["model"], ["claude-opus-5-5"])
        self.assertEqual(s["tokens"], {"input": 11, "output": 22, "cache_read": 100, "cache_write": 5})
        self.assertEqual(s["turns"], 2)
        self.assertEqual(s["minutes"], 30.0)
        # The first message starts the run; the slash command, the meta line and the tool's
        # result are not a person stepping in; "Decide for yourself" is.
        self.assertEqual(s["human_help"], 1)
        self.assertTrue(s["said_done"])

    def test_the_run_ends_at_run_done_and_other_sessions_are_left_out(self):
        folder = self.tmp / "transcript"
        (folder / "s" / "subagents").mkdir(parents=True)
        after = "".join([
            line(type="user", timestamp="2026-12-20T10:40:00Z", message={"role": "user", "content": "did you upload?"}),
            line(type="assistant", timestamp="2026-12-20T10:41:00Z", message={"id": "m3", "model": "claude-opus-5-5", "content": [{"type": "text", "text": "No."}], "usage": {"input_tokens": 1000, "output_tokens": 1000}}),
        ])
        (folder / "s.jsonl").write_text(TRANSCRIPT + after)
        # A subagent of the run's session counts; another session that mentions the run doesn't.
        (folder / "s" / "subagents" / "a.jsonl").write_text(line(type="assistant", timestamp="2026-12-20T10:10:00Z", isSidechain=True, message={"id": "sub1", "model": "claude-opus-5-5", "content": [], "usage": {"input_tokens": 0, "output_tokens": 3}}))
        (folder / "other.jsonl").write_text(line(type="user", timestamp="2026-12-20T11:00:00Z", message={"role": "user", "content": "what did fixture-plain-1 do?"})
                                            + line(type="assistant", timestamp="2026-12-20T11:00:05Z", message={"id": "o1", "model": "claude-opus-5-5", "content": [], "usage": {"input_tokens": 0, "output_tokens": 500}}))
        s = session(folder, "fixture-plain-1")
        self.assertEqual(s["tokens"]["output"], 25)
        self.assertEqual(s["human_help"], 1)
        self.assertEqual(s["typed_after_done"], 1)
        self.assertEqual(s["minutes"], 30.0)
        self.assertEqual((s["sessions"], s["other_sessions"]), (1, 1))

    def test_a_session_written_twice_counts_once(self):
        # As in t1-pong-plain-1: Claude Code wrote the session into two files, both starting
        # with the run's prompt, the second going on after it.
        folder = self.tmp / "transcript"
        folder.mkdir()
        with_ids = "".join(json.dumps({**json.loads(l), "uuid": f"u{i}"}) + "\n" for i, l in enumerate(TRANSCRIPT.splitlines()))
        (folder / "a.jsonl").write_text(with_ids)
        (folder / "b.jsonl").write_text(with_ids + line(uuid="u99", type="user", timestamp="2026-12-20T10:40:00Z", message={"role": "user", "content": "did you upload?"}))
        s = session(folder, "fixture-plain-1")
        self.assertEqual(s["human_help"], 1)
        self.assertEqual(s["tokens"]["output"], 22)
        self.assertEqual(s["typed_after_done"], 1)


if __name__ == "__main__":
    unittest.main()
