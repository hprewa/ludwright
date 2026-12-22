"""Slots and modules (SPEC.md, "Plug and play"): the manifests, the slot contracts, and a game's choice."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tools.modules import ModuleError, index, read_manifest, resolve

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures" / "modules"
GAME = ROOT / "tests" / "fixtures" / "game_repo"


def ludwright_with(case, *modules):
    """A Ludwright in a temporary folder, the same as this one but with `modules` (fixture modules' names)
    in its modules/ folder, as if they were there at the pinned commit."""
    root = Path(tempfile.mkdtemp(prefix="ludwright-modules-"))
    case.addCleanup(shutil.rmtree, root)
    for name in (".agents", "contract", "runner", "tests", "tools"):
        (root / name).symlink_to(ROOT / name)
    for name in modules:
        shutil.copytree(FIXTURES / name, root / "modules" / name)
    return root


def game_with(case, ludwright, modules=None):
    """The fixture game repo in a temporary folder, with `ludwright` as its .ludwright/, and `modules`
    in its ludwright.json."""
    repo = Path(tempfile.mkdtemp(prefix="ludwright-game-")) / "repo"
    case.addCleanup(shutil.rmtree, repo.parent)
    shutil.copytree(GAME, repo, ignore=shutil.ignore_patterns(".godot"))
    (repo / ".ludwright").symlink_to(ludwright)
    if modules is not None:
        config = json.loads((repo / "ludwright.json").read_text())
        (repo / "ludwright.json").write_text(json.dumps({**config, "modules": modules}))
    return repo


def run(repo, script, *args):
    return subprocess.run([sys.executable, f".ludwright/tools/{script}", *args], cwd=repo, capture_output=True,
                          text=True, env=os.environ)


class ManifestTest(unittest.TestCase):
    def test_each_stage_skill_is_its_slots_default_module(self):
        modules = index(ROOT)
        for slot in ("onboarding", "brief", "style-guide", "tests-first", "walking-skeleton", "feature-loop"):
            self.assertEqual(modules[slot]["slot"], slot)
            self.assertEqual(modules[slot]["dir"], ROOT / ".agents" / "skills" / slot)
            self.assertEqual(modules[slot]["instructions"], "SKILL.md")
        # The three adapted from Claude Code Game Studios name it, at the commit their CREDITS.md gives.
        for slot in ("brief", "style-guide", "feature-loop"):
            (source,) = modules[slot]["sources"]
            self.assertEqual(modules[slot]["kind"], "adapted")
            self.assertEqual((source["repo"], source["commit"], source["licence"]),
                             ("https://github.com/Donchitos/Claude-Code-Game-Studios",
                              "abc0de79d6ceb0b5d7aa693945849b3937afbe6a", "MIT"))
            self.assertIn(source["commit"], (modules[slot]["dir"] / "CREDITS.md").read_text())

    def test_a_manifest_with_a_licence_that_may_not_be_copied_is_refused(self):
        with self.assertRaises(ModuleError) as e:
            read_manifest(FIXTURES / "planted-gpl")
        self.assertEqual(str(e.exception),
                         "planted-gpl: https://github.com/example/gpl-game-skills is under GPL-3.0, so it may be "
                         "drawn on for ideas only, never adapted or copied: only MIT, Apache-2.0, BSD-2-Clause and "
                         "BSD-3-Clause may be (SPEC.md, \"Plug and play\")")

    def test_each_field_is_checked(self):
        plants = {
            "no slot": ({"slot": None}, "stand-in: 'slot' is missing"),
            "a slot that isn't one": ({"slot": "art"}, "stand-in: 'slot' is art, but the slots are onboarding, "
                                      "brief, style-guide, tests-first, walking-skeleton and feature-loop"),
            "a name that isn't its folder's": ({"name": "other"}, "stand-in: 'name' is other, but its folder is "
                                               "stand-in"),
            "a version that isn't one": ({"version": "1"}, "stand-in: 'version' is 1: give it as 1.0.0"),
            "a kind that isn't one": ({"kind": "borrowed"}, "stand-in: 'kind' is borrowed, but the kinds are own, "
                                      "adapted, vendored, dependency and provider"),
            "an outside module with no source": ({"kind": "vendored"}, "stand-in: a vendored module names its "
                                                 "sources"),
            "no instructions": ({"instructions": "missing.md"}, "stand-in: its instructions, missing.md, aren't "
                                "there"),
            "an unknown field": ({"author": "me"}, "stand-in: unknown field 'author'"),
            "a source with no pinned commit": (
                {"kind": "adapted", "sources": [{"repo": "https://github.com/a/b", "commit": "main", "licence": "MIT",
                                                 "licence_sha256": "1" * 64, "files": ["x"], "took": "y"}]},
                "stand-in: https://github.com/a/b's 'commit' is main: pin it, as the commit's 40 characters"),
        }
        for label, (change, message) in plants.items():
            with self.subTest(label):
                folder = Path(tempfile.mkdtemp()) / "stand-in"
                self.addCleanup(shutil.rmtree, folder.parent)
                shutil.copytree(FIXTURES / "brief-standin", folder)
                manifest = json.loads((folder / "module.json").read_text())
                manifest["name"] = "stand-in"
                manifest = {k: v for k, v in {**manifest, **change}.items() if v is not None}
                (folder / "module.json").write_text(json.dumps(manifest))
                with self.assertRaises(ModuleError) as e:
                    read_manifest(folder)
                self.assertEqual(str(e.exception), message)


class ContractTest(unittest.TestCase):
    def test_the_stand_in_meets_the_brief_slots_contract(self):
        root = ludwright_with(self, "brief-standin")
        out = run(game_with(self, root), "modules.py", "check", "--only", "brief-standin")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("brief-standin (brief): 2 evals as they should be", out.stdout)

    def test_a_module_that_breaks_its_slots_contract_fails(self):
        root = ludwright_with(self, "planted-broken")
        out = run(game_with(self, root), "modules.py", "check", "--only", "planted-broken")
        self.assertEqual(out.returncode, 1)
        self.assertIn("planted-broken (brief): the brief check should pass on "
                      ".agents/skills/brief/references/design-template.md, but it fails:", out.stdout)

    def test_a_module_with_no_planted_bug_fails(self):
        root = ludwright_with(self, "planted-no-plant")
        out = run(game_with(self, root), "modules.py", "check", "--only", "planted-no-plant")
        self.assertEqual(out.returncode, 1)
        self.assertIn("planted-no-plant (brief): no eval plants a bug that the brief check must catch", out.stdout)

    def test_a_module_under_a_licence_that_may_not_be_copied_fails(self):
        root = ludwright_with(self, "planted-gpl")
        out = run(game_with(self, root), "modules.py", "check", "--only", "planted-gpl")
        self.assertEqual(out.returncode, 1)
        self.assertIn("is under GPL-3.0, so it may be drawn on for ideas only", out.stdout)

    def test_the_default_brief_module_meets_its_contract(self):
        out = subprocess.run([sys.executable, "tools/modules.py", "check", "--only", "brief"], cwd=ROOT,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)


class ChoosingTest(unittest.TestCase):
    def test_the_defaults_with_no_modules_in_the_config(self):
        chosen = resolve(ROOT, None)
        self.assertEqual(chosen["brief"]["name"], "brief")
        self.assertEqual(set(chosen), {"onboarding", "brief", "style-guide", "tests-first", "walking-skeleton",
                                       "feature-loop"})

    def test_a_module_swaps_in_by_config_alone(self):
        root = ludwright_with(self, "brief-standin")
        before = game_with(self, root)
        out = run(before, "modules.py", "which", "brief")
        self.assertEqual(out.stdout.strip(), ".ludwright/.agents/skills/brief/SKILL.md")
        after = game_with(self, root, {"brief": "brief-standin"})
        out = run(after, "modules.py", "which", "brief")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(out.stdout.strip(), ".ludwright/modules/brief-standin/instructions.md")
        self.assertEqual(run(after, "modules.py", "which", "tests-first").stdout.strip(),
                         ".ludwright/.agents/skills/tests-first/SKILL.md")
        out = run(after, "game.py", "check")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("modules    the defaults, but brief: brief-standin", out.stdout)

    def test_game_check_refuses_a_module_for_the_wrong_slot(self):
        root = ludwright_with(self, "brief-standin")
        out = run(game_with(self, root, {"tests-first": "brief-standin"}), "game.py", "check")
        self.assertEqual(out.returncode, 1)
        self.assertIn("ludwright.json: 'modules' puts brief-standin in the tests-first slot, but it fills the brief "
                      "slot", out.stderr)

    def test_game_check_refuses_a_module_that_isnt_at_the_pinned_commit(self):
        out = run(game_with(self, ludwright_with(self), {"brief": "brief-standin"}), "game.py", "check")
        self.assertEqual(out.returncode, 1)
        self.assertIn("ludwright.json: 'modules' names brief-standin, but the Ludwright this game pins has no module "
                      "of that name", out.stderr)

    def test_game_check_refuses_a_slot_that_isnt_one(self):
        out = run(game_with(self, ludwright_with(self), {"art": "brief"}), "game.py", "check")
        self.assertEqual(out.returncode, 1)
        self.assertIn("ludwright.json: 'modules' names a slot art, but the slots are onboarding, brief, style-guide, "
                      "tests-first, walking-skeleton and feature-loop", out.stderr)


if __name__ == "__main__":
    unittest.main()
