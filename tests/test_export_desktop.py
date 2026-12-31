"""The desktop export (tools/export_desktop.sh): the game for Windows and Linux, for Steam and
itch.io's downloads. It adds Ludwright's desktop presets when the game has none of its own, keeps
the game's export_presets.cfg as it was, and boots the Linux build headless, where it must publish
the state contract's START fields with no error or warning.

These tests export the fixture game repo for real, so they need Godot 4.8 (GODOT) and its Linux
and Windows release templates. The godot-ci image the game workflow's desktop job runs in has
them; Ludwright's own tests job does not, so there they are skipped, and that job proves the
export on the fixture.
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "game_repo"
DATA = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
TEMPLATES = DATA / "godot" / "export_templates" / "4.8.stable"
HAVE = os.environ.get("GODOT") and all(
    (TEMPLATES / name).is_file() for name in ("linux_release.x86_64", "windows_release_x86_64.exe"))


@unittest.skipUnless(HAVE, "needs GODOT and Godot 4.8's Linux and Windows release templates")
class DesktopExportTest(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="ludwright-desktop-"))
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.repo = self.dir / "repo"
        shutil.copytree(FIXTURE, self.repo, ignore=shutil.ignore_patterns(".godot"))
        (self.repo / ".ludwright").symlink_to(ROOT)

    def export(self):
        return subprocess.run([".ludwright/tools/export_desktop.sh", "game", "main", "abc1234"], cwd=self.repo,
                              capture_output=True, text=True, timeout=600)

    def test_it_exports_windows_and_linux_and_the_linux_build_boots(self):
        presets = (self.repo / "game" / "export_presets.cfg").read_text()
        run = self.export()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        out = self.repo / "build" / "desktop"
        self.assertGreater((out / "windows" / "Contract-fixture.exe").stat().st_size, 1_000_000)
        self.assertTrue(os.access(out / "linux" / "Contract-fixture.x86_64", os.X_OK))
        self.assertIn("commit abc1234", (out / "build.txt").read_text())
        self.assertIn("the Linux build boots and publishes START", run.stdout)
        # Named after the project, as config/name gives it, as a file name.
        self.assertEqual((self.repo / "game" / "export_presets.cfg").read_text(), presets,
                         "the game's own presets are left as they were")

    def test_a_game_with_its_own_desktop_presets_keeps_them(self):
        presets = self.repo / "game" / "export_presets.cfg"
        presets.write_text(presets.read_text() + (
            '\n[preset.1]\n\nname="Linux"\nplatform="Linux"\nrunnable=true\ndedicated_server=false\n'
            'custom_features=""\nexport_filter="all_resources"\ninclude_filter=""\nexclude_filter=""\n'
            'export_path=""\n\n[preset.1.options]\n\nbinary_format/embed_pck=false\n'
            'binary_format/architecture="x86_64"\n'))
        run = self.export()
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        # Its own Linux preset keeps the game's data beside the binary, as a .pck.
        self.assertTrue((self.repo / "build" / "desktop" / "linux" / "Contract-fixture.pck").is_file())

    def test_a_build_that_reports_an_error_as_it_boots_fails(self):
        main = self.repo / "game" / "main.gd"
        main.write_text(main.read_text().replace("func _physics_process(delta):",
                                                 'func _ready():\n\tpush_error("planted")\n\n\nfunc _physics_process(delta):', 1))
        run = self.export()
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("planted", run.stderr)

    def test_a_build_that_publishes_no_state_fails(self):
        publisher = self.repo / "game" / "wright_state.gd"
        publisher.write_text(publisher.read_text().replace("f.store_string(JSON.stringify(s))", 'f.store_string("")', 1))
        run = self.export()
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("published no START state", run.stderr)


if __name__ == "__main__":
    unittest.main()
