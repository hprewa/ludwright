"""The web check's finger (tools/check_web.js): what touch, slide and lift do on an emulated phone.

Each test plays a small web test against tests/fixtures/touch_page, a canvas that publishes the
state contract's fields and what fingers did on it, served as the game workflow serves an export.
They need Node and Playwright's Chromium, which Ludwright's CI installs; elsewhere they are skipped
unless CI is set.
"""

import functools
import http.server
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "tests" / "fixtures" / "touch_page"


def playwright_found():
    if not shutil.which("node"):
        return False
    probe = subprocess.run(["node", "-e", "require('playwright')"], cwd=ROOT, capture_output=True)
    return probe.returncode == 0


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@unittest.skipUnless(playwright_found() or os.environ.get("CI"), "needs Node and Playwright")
class FingerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(PAGE)))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.server.server_address[1]}/"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def play(self, body):
        folder = Path(tempfile.mkdtemp(prefix="ludwright-finger-"))
        test = folder / "finger_web.js"
        test.write_text("module.exports = async ({ checkpoint, validState, touch, slide, lift }) => {\n"
                        '  await checkpoint("START", validState, 20);\n' + body + "};\n")
        return subprocess.run(["node", str(ROOT / "tools" / "check_web.js"), self.url, str(test), "--phone"],
                              cwd=ROOT, capture_output=True, text=True, timeout=120)

    def test_a_slide_drags_the_finger_already_down(self):
        out = self.play('  await touch(0.5, 0.8);\n'
                        '  await slide(0.5, 0.2);\n'
                        '  await checkpoint("PROGRESS", (s) => s.progress.down && s.progress.dy <= -0.55, 5);\n'
                        '  await lift();\n'
                        '  await checkpoint("PROGRESS", (s) => !s.progress.down, 5);\n')
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("RESULT checkpoints=3", out.stdout)

    def test_a_slide_moves_in_steps_a_game_can_follow(self):
        out = self.play('  await touch(0.5, 0.8);\n'
                        '  await slide(0.5, 0.2, 0.5);\n'
                        '  await checkpoint("PROGRESS", (s) => s.progress.moves >= 10 && s.progress.dy <= -0.55, 5);\n')
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)

    def test_a_slide_with_no_finger_down_is_a_wrong_test(self):
        out = self.play('  await slide(0.5, 0.2);\n')
        self.assertEqual(out.returncode, 3, out.stdout + out.stderr)
        self.assertIn("VERDICT REPLAN slide(x, y) moves a finger that is down: touch(x, y) first", out.stdout)


if __name__ == "__main__":
    unittest.main()
