"""This repo holds no game: every game, and every game asset, lives in a repo of its own.

CI fails here if a Godot project, a scene or a game asset is committed, or a ludwright.json at
the root, which would make this a game repo. Ludwright's own tests may use tiny Godot projects
with no assets, in tests/fixtures/ (SPEC.md, "One repo per game").
"""

import subprocess
import unittest
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = "tests/fixtures/"
# What makes a Godot game: only test fixtures may have these.
GODOT_FILES = {"project.godot", "export_presets.cfg"}
GODOT_SCENES = {".tscn", ".scn", ".tres", ".res"}
# Game assets: images, sound, 3D models, fonts and video. Never here, fixtures included.
ASSETS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".tga", ".exr", ".hdr", ".psd",
    ".aseprite", ".kra", ".xcf",
    ".wav", ".ogg", ".mp3", ".flac", ".opus",
    ".glb", ".gltf", ".fbx", ".obj", ".blend", ".dae",
    ".ttf", ".otf", ".woff", ".woff2", ".fnt",
    ".mp4", ".webm", ".ogv",
}


def problems(paths):
    """Why each of `paths` (files, from the repo's root) has no place here."""
    out = []
    for path in paths:
        p = PurePosixPath(path)
        if path == "ludwright.json":
            out.append(f"{path}: a game repo's config; this repo is not a game repo")
        elif p.suffix.lower() in ASSETS:
            out.append(f"{path}: a game asset; assets go in the game's own repo")
        elif (p.name in GODOT_FILES or p.suffix in GODOT_SCENES) and not path.startswith(FIXTURES):
            out.append(f"{path}: part of a Godot game; games go in repos of their own, test projects in {FIXTURES}")
    return out


class NoGameTest(unittest.TestCase):
    def test_this_repo_holds_no_game(self):
        # In CI's container git runs as root on a checkout it doesn't own, so trust it for this read.
        git = ["git", "-c", "safe.directory=*", "ls-files"]
        files = subprocess.run(git, cwd=ROOT, capture_output=True, text=True, check=True).stdout.split("\n")
        self.assertIn("tests/test_no_game.py", files)
        self.assertEqual(problems(files), [])

    def test_planted_games_and_assets_fail(self):
        cases = {
            "games/kris/project.godot": "part of a Godot game",
            "games/kris/export_presets.cfg": "part of a Godot game",
            "games/kris/levels/one.tscn": "part of a Godot game",
            "art/hero.png": "a game asset",
            "tests/fixtures/game_repo/game/icon.svg": "a game asset",
            "sounds/Jump.WAV": "a game asset",
            "ludwright.json": "a game repo's config",
        }
        for path, phrase in cases.items():
            with self.subTest(path):
                found = problems([path])
                self.assertEqual(len(found), 1)
                self.assertIn(phrase, found[0])

    def test_ludwrights_own_files_pass(self):
        self.assertEqual(problems([
            "tests/fixtures/game_repo/game/project.godot",
            "tests/fixtures/game_repo/game/main.tscn",
            "tests/fixtures/game_repo/ludwright.json",
            "contract/wright_state.gd",
            "spikes/probe.gd",
            "README.md",
        ]), [])


if __name__ == "__main__":
    unittest.main()
