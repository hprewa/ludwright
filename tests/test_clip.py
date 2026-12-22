"""The clip spike (PROGRESS.md, step 6.5): tools/clip.py records a 60 fps clip of each of a game's
tests as the test plays it, with no GPU. Headless Godot draws nothing, so the test runs on a
virtual screen (Xvfb) with OpenGL in software (Mesa's llvmpipe), Godot's Movie Maker writes every
frame at a fixed 60 fps, and ffmpeg makes the frames an H.264 MP4, which phones and browsers play.

These tests record the fixture game repo's clip for real, so they need what CI's jobs install with
Godot: Xvfb, Mesa and ffmpeg (.github/workflows/tests.yml and game.yml's clip job).
"""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "game_repo"
# What Godot needs to draw on a virtual screen with no GPU, as it loads them (GLX with Mesa's
# llvmpipe, and the X11 libraries it opens), and ffmpeg, for the MP4s.
PACKAGES = {"xvfb", "xauth", "libgl1", "libglx-mesa0", "libgl1-mesa-dri", "libx11-6", "libxcursor1", "libxext6",
            "libxi6", "libxinerama1", "libxrandr2", "libxrender1", "ffmpeg"}
STILL_TEST = '''extends "../.ludwright/contract/wright_test.gd"
# Only the title, which doesn't move: the plan ends at its first checkpoint.


func plan() -> void:
	checkpoint("START", valid_state, 60)
'''


def installed(job_text):
    """The packages a job's apt-get install line names."""
    line = re.search(r"apt-get install -y -qq --no-install-recommends ([^>\n]+)", job_text)[1]
    return set(line.split())


def job(workflow, name):
    """One job's block of a workflow file, from its name to the next job's."""
    text = (ROOT / ".github" / "workflows" / workflow).read_text(encoding="utf-8")
    return re.search(rf"\n  {name}:\n(.*?)(?=\n  [a-z]+:\n|\Z)", text, re.S)[1]


class ClipTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="ludwright-clip-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.repo = self.dir / "repo"
        shutil.copytree(FIXTURE, self.repo, ignore=shutil.ignore_patterns(".godot"))
        (self.repo / ".ludwright").symlink_to(ROOT)

    def clip(self, *args, **env):
        environ = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
        return subprocess.run([sys.executable, ".ludwright/tools/clip.py", "record", *args], cwd=self.repo,
                              capture_output=True, text=True, timeout=600, env={**environ, **env})

    def clips(self):
        return json.loads((self.repo / "clips" / "clips.json").read_text())

    def test_a_clip_of_each_test_at_60_fps_as_it_plays_with_no_gpu(self):
        out = self.clip()
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        (clip,) = self.clips()
        self.assertEqual((clip["test"], clip["clip"], clip["log"], clip["fps"], clip["size"], clip["test_exit"],
                          clip["problems"]), ("tests/game_test.gd", "game_test.mp4", "game_test.log", 60, "1152x648", 0, []))
        # The test plays to its goal: a 30-frame title, then 1.5 s to the goal.
        self.assertGreater(clip["frames"], 100)
        self.assertEqual(clip["seconds"], round(clip["frames"] / 60, 3))
        self.assertIn("llvmpipe", clip["renderer"])  # drawn in software: no GPU
        self.assertGreater(clip["different_frames"], 30)
        log = (self.repo / "clips" / "game_test.log").read_text()
        self.assertIn("CHECKPOINT COMPLETION", log)
        # The MP4 itself, read back on its own: H.264, 60 fps, every frame Godot wrote.
        probe = json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
             "stream=codec_name,pix_fmt,r_frame_rate,nb_read_frames", "-of", "json",
             str(self.repo / "clips" / "game_test.mp4")], capture_output=True, text=True, check=True).stdout)["streams"][0]
        self.assertEqual((probe["codec_name"], probe["pix_fmt"], probe["r_frame_rate"], int(probe["nb_read_frames"])),
                         ("h264", "yuv420p", "60/1", clip["frames"]))
        self.assertIn(f"tests/game_test.gd: clips/game_test.mp4, {clip['frames']} frames at 60 fps", out.stdout)
        self.assertIn("Clips: 1 of 1 recorded, 0 problems.", out.stdout)

    def test_headless_godot_draws_nothing_so_records_nothing(self):
        # A Godot that always runs headless, as the runner runs the tests: Movie Maker writes no frame.
        godot = self.dir / "headless-godot"
        real = shutil.which(os.environ.get("GODOT", "godot")) or os.environ.get("GODOT", "godot")
        godot.write_text(f'#!/bin/sh\nexec "{real}" --headless "$@"\n')
        godot.chmod(0o755)
        out = self.clip(GODOT=str(godot))
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("tests/game_test.gd: Godot wrote no frame: it needs a screen to draw on (Xvfb) and OpenGL "
                      "(Mesa), and headless Godot draws nothing. Its output: clips/game_test.log", out.stdout)
        self.assertEqual(self.clips()[0]["frames"], 0)
        self.assertFalse((self.repo / "clips" / "game_test.mp4").exists())
        self.assertIn("Clips: 0 of 1 recorded, 1 problem.", out.stdout)

    def test_a_clip_where_nothing_changes_fails(self):
        (self.repo / "tests" / "still_test.gd").write_text(STILL_TEST)
        out = self.clip("tests/still_test.gd")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("tests/still_test.gd: every frame of its clip is the same, so it shows nothing moving, "
                      "or nothing drawn", out.stdout)
        (clip,) = self.clips()
        self.assertEqual((clip["test"], clip["different_frames"], clip["test_exit"]), ("tests/still_test.gd", 1, 0))

    def test_with_no_screen_and_no_xvfb_it_says_what_to_install(self):
        out = self.clip(PATH=str(self.dir))
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("No screen to draw on: set DISPLAY, or install Xvfb (apt-get install xvfb xauth)", out.stderr)
        self.assertFalse((self.repo / "clips").exists())


class WiredTest(unittest.TestCase):
    def test_the_game_workflow_records_the_clips_and_the_record_keeps_them(self):
        clip, tests = job("game.yml", "clip"), job("game.yml", "tests")
        self.assertIn("needs: tests", clip)
        image = re.search(r"image: (barichello/godot-ci\S+)", tests)[1]
        self.assertIn(f"image: {image}", clip)  # the same pinned Godot as the tests
        self.assertLessEqual(PACKAGES | {"python3"}, installed(clip))
        for line in ("run: python3 .ludwright/tools/clip.py record", "name: clips",
                     "URL: ${{ steps.keep.outputs.artifact-url }}", 'echo "### Clips: $URL" >> "$GITHUB_STEP_SUMMARY"'):
            self.assertIn(line, clip)
        record = job("game.yml", "record")
        self.assertIn("needs: [tests, web, dev, clip]", record)
        self.assertIn("name: clips", record)
        self.assertIn("clip=${{ needs.clip.result }}", record)

    def test_ludwrights_own_tests_can_record_a_clip(self):
        self.assertLessEqual(PACKAGES, installed(job("tests.yml", "ludwright")))


if __name__ == "__main__":
    unittest.main()
