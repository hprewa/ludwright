"""tools/push_itch.sh: pushes a folder to an itch.io page with butler and waits until itch.io serves it.

Prod pushes build/web/ to the page ludwright.json's "itch" names; a private repo's dev page pushes
the site tools/record_pages.sh made to the restricted page "dev_itch" names. A stand-in for butler,
on PATH, logs each call and reports the commit as served.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_clip import job

ROOT = Path(__file__).resolve().parent.parent
PUSH = ROOT / "tools" / "push_itch.sh"
# butler status prints a table; the VERSION column is the --userversion of the build itch.io serves.
FAKE_BUTLER = r'''#!/usr/bin/env bash
echo "$*" >> "$FAKE_BUTLER_LOG"
if [ "$1" = status ]; then
  printf '| CHANNEL | UPLOAD | BUILD | VERSION |\n| html5 | #1 | #2 | %s |\n' "$FAKE_BUTLER_SERVES"
fi
'''


class PushItchTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="ludwright-itch-"))
        self.addCleanup(shutil.rmtree, self.root)
        (self.root / "bin").mkdir()
        (self.root / "bin" / "butler").write_text(FAKE_BUTLER)
        (self.root / "bin" / "butler").chmod(0o755)
        self.log = self.root / "butler.log"
        self.env = {**os.environ, "PATH": f"{self.root / 'bin'}{os.pathsep}{os.environ['PATH']}",
                    "FAKE_BUTLER_LOG": str(self.log), "FAKE_BUTLER_SERVES": "abc1234", "BUTLER_API_KEY": "stand-in"}

    def folder(self, name):
        (self.root / name).mkdir(parents=True)
        (self.root / name / "index.html").write_text("<!DOCTYPE html>")

    def push(self, *args):
        return subprocess.run(["bash", str(PUSH), *args], cwd=self.root, env=self.env, capture_output=True, text=True)

    def test_prod_pushes_the_web_build(self):
        self.folder("build/web")
        out = self.push("you/your-game", "abc1234")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(self.log.read_text().splitlines()[0], "push build/web you/your-game:html5 --userversion abc1234")
        self.assertTrue(out.stdout.endswith("prod: https://you.itch.io/your-game serves abc1234\n"), out.stdout)

    def test_a_dev_page_pushes_its_own_folder_under_its_own_label(self):
        self.folder("build/dev-page")
        out = self.push("you/your-game-dev", "abc1234", "build/dev-page", "dev page")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(self.log.read_text().splitlines()[0],
                         "push build/dev-page you/your-game-dev:html5 --userversion abc1234")
        self.assertTrue(out.stdout.endswith("dev page: https://you.itch.io/your-game-dev serves abc1234\n"), out.stdout)

    def test_nothing_is_pushed_without_a_page_to_push(self):
        out = self.push("you/your-game-dev", "abc1234", "build/dev-page", "dev page")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("no index.html in build/dev-page", out.stderr)
        self.assertFalse(self.log.exists())


class WiredTest(unittest.TestCase):
    def test_a_private_repos_runs_go_to_its_restricted_page_and_never_to_pages(self):
        tests, dev, record, devpage = (job("game.yml", name) for name in ("tests", "dev", "record", "devpage"))
        self.assertIn("dev_itch: ${{ steps.config.outputs.dev_itch }}", tests)
        self.assertIn('echo "dev_itch=$(python3 .ludwright/tools/game.py get dev_itch)" >> "$GITHUB_OUTPUT"', tests)
        # Pages only from a public repo with no restricted page: both its steps say so.
        pages = "if: inputs.deploy && !github.event.repository.private && needs.tests.outputs.dev_itch == ''"
        self.assertEqual(dev.count(pages), 2)
        self.assertIn("needs: [tests, web]", dev)
        self.assertIn("DEPLOY: ${{ !inputs.deploy && 'false' || needs.tests.outputs.dev_itch != '' && 'itch' || "
                      "!github.event.repository.private && 'true' || 'false' }}", record)
        self.assertIn("if: env.DEPLOY != 'true' && needs.dev.result == 'success'", record)
        self.assertIn("if: env.DEPLOY == 'itch'", record)
        self.assertIn("name: dev-page", record)
        self.assertIn("needs: [tests, record]", devpage)
        self.assertIn("if: always() && inputs.deploy && needs.tests.outputs.dev_itch != '' && "
                      "needs.record.result == 'success'", devpage)
        self.assertIn("name: dev-page", devpage)
        self.assertIn("BUTLER_API_KEY: ${{ secrets.BUTLER_API_KEY }}", devpage)
        self.assertIn('.ludwright/tools/push_itch.sh "$DEV_ITCH" "${GITHUB_SHA::7}" build/dev-page "dev page"', devpage)
        modes = (ROOT / "tools" / "record_pages.sh").read_text()
        self.assertIn('if [ "$DEPLOY" = "itch" ]; then', modes)
        self.assertIn("--dev-build build/web", modes)


if __name__ == "__main__":
    unittest.main()
