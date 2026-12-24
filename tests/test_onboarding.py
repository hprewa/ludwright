"""Onboarding (stage 0): a new game repo's first files, its dev builds' gh-pages branch, and the check
that says what is set up and what is still missing.

tools/onboard.py writes Ludwright's starter (tests/fixtures/starter/) into a clone of the game's
new repo. Here that clone's origin is a bare repo on disk whose path ends in pixelfox/boat-cat, so
it stands in for GitHub's pixelfox/boat-cat, and GitHub's answers come from a stand-in `gh` that
reads them from a file. The hello world's test, and stage 2 on top of the hello world, need
Godot 4.8 (GODOT).
"""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from tools.conductor import next_step, parse_progress, waiting_on
from tools.game import CHOICES, load

ROOT = Path(__file__).resolve().parent.parent
STARTER = ROOT / "tests" / "fixtures" / "starter"
SKILL = ROOT / ".agents" / "skills" / "onboarding"
REPO = "pixelfox/boat-cat"
FILES = ["README.md", "AGENTS.md", "CLAUDE.md", "PLAN.md", "PROGRESS.md", "DECISIONS.md", "LICENSE", ".gitignore",
         ".github/workflows/ludwright.yml", ".github/workflows/ludwright-update.yml", "ludwright.json", "game/project.godot", "game/export_presets.cfg",
         "game/main.tscn", "game/main.gd", "game/main.gd.uid", "game/wright_state.gd", "game/wright_state.gd.uid",
         "tests/hello_test.gd", "tests/hello_web.js"]
FRAME = ["Reads and writes", "Explain as you go", "Steps", "The check", "The gate", "Credit"]

# A stand-in for GitHub's CLI: `gh api PATH [-X METHOD] [-f field=value ...]` answers from the JSON file
# in FAKE_GH_ANSWERS, keyed "METHOD PATH", and logs each call to FAKE_GH_LOG. An answer is
# {"status": 200, "body": ...}, or a refusal, {"status": 403}, with GitHub's "message" if it gave one;
# a path it has no answer for is a 404, as GitHub says of what isn't there.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, sys
args = sys.argv[1:]
if args[:1] != ["api"]:
    sys.exit("fake gh: only gh api")
path, rest = args[1], args[2:]
method = rest[rest.index("-X") + 1] if "-X" in rest else "GET"
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(f"{method} {path} {' '.join(a for a in rest if '=' in a)}".rstrip() + "\n")
answer = json.load(open(os.environ["FAKE_GH_ANSWERS"])).get(f"{method} {path}", {"status": 404})
if answer["status"] >= 300:
    said = answer.get("message") or ("Not Found" if answer["status"] == 404 else "Forbidden")
    sys.exit(f"gh: {said} (HTTP {answer['status']})")
body = answer.get("body")
print(body if isinstance(body, str) else json.dumps(body))
'''
SHA = "abc1234" + "0" * 33  # main's newest commit, in the answers below
RUN_LOG = "2026-12-21T09:00:00.0000000Z prod: https://pixelfox.itch.io/boat-cat serves abc1234\n"
RULES = [{"type": "deletion"}, {"type": "non_fast_forward"}, {"type": "pull_request"},
         {"type": "required_status_checks", "parameters": {"required_status_checks": [
             {"context": c} for c in ("game / tests", "game / web", "game / dev")]}}]
PRIVATE = {"status": 200, "body": {"private": True, "default_branch": "main"}}
# GitHub's answers once onboarding is done.
DONE = {
    f"GET repos/{REPO}": {"status": 200, "body": {"private": False, "default_branch": "main"}},
    f"GET repos/{REPO}/pages": {"status": 200, "body": {"source": {"branch": "gh-pages", "path": "/"},
                                                       "html_url": "https://pixelfox.github.io/boat-cat/"}},
    f"GET repos/{REPO}/rules/branches/main": {"status": 200, "body": RULES},
    f"GET repos/{REPO}/actions/secrets": {"status": 200, "body": {"secrets": [{"name": "BUTLER_API_KEY"}]}},
    f"GET repos/{REPO}/actions/runs?branch=main&per_page=1": {"status": 200, "body": {"workflow_runs": [
        {"id": 5, "head_sha": SHA, "status": "completed", "conclusion": "success"}]}},
    f"GET repos/{REPO}/actions/runs/5/jobs": {"status": 200, "body": {"jobs": [
        {"id": 8, "name": "game / dev", "conclusion": "success"}, {"id": 9, "name": "game / prod", "conclusion": "success"}]}},
    f"GET repos/{REPO}/actions/jobs/9/logs": {"status": 200, "body": RUN_LOG},
}


def tree(repo):
    """The files in `repo`, from its root, but for git's and Ludwright's."""
    found = []
    for folder, dirs, files in os.walk(repo):
        dirs[:] = [d for d in dirs if d not in (".git", ".ludwright")]
        found += [(Path(folder) / name).relative_to(repo).as_posix() for name in files]
    return sorted(found)


def git(repo, *args):
    # Trusts the repo whoever owns it: in CI, git runs as root on a checkout another user owns.
    return subprocess.run(["git", "-c", "safe.directory=*", "-c", "user.name=pixelfox",
                           "-c", "user.email=1+pixelfox@users.noreply.github.com", *args],
                          cwd=repo, capture_output=True, text=True, check=True).stdout


def closed_port():
    """An address nothing answers at: where the scripts here would send failure fingerprints."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return f"http://127.0.0.1:{s.getsockname()[1]}/"


class Onboarding:
    """A new game repo, as GitHub makes it with a README, cloned, with Ludwright beside it in .ludwright/,
    and a stand-in for GitHub's CLI. Its home folder is its own, so ~/.ludwright-local/ is too, and the
    failure fingerprints its scripts record go nowhere (tests/test_fingerprints.py follows them)."""

    def __init__(self, case, answers=None):
        self.root = Path(tempfile.mkdtemp(prefix="ludwright-onboard-"))
        case.addCleanup(shutil.rmtree, self.root)
        self.origin = self.root / "github" / "pixelfox" / "boat-cat.git"
        self.origin.mkdir(parents=True)
        git(self.origin, "init", "-q", "--bare", "-b", "main")
        self.repo = self.root / "boat-cat"
        self.repo.mkdir()
        git(self.repo, "init", "-q", "-b", "main")
        git(self.repo, "config", "user.name", "pixelfox")
        git(self.repo, "config", "user.email", "1+pixelfox@users.noreply.github.com")
        (self.repo / "README.md").write_text("# boat-cat\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-qm", "Initial commit")
        git(self.repo, "remote", "add", "origin", str(self.origin))
        git(self.repo, "push", "-q", "origin", "main")
        (self.repo / ".ludwright").symlink_to(ROOT)
        bin_dir = self.root / "bin"
        bin_dir.mkdir()
        (bin_dir / "gh").write_text(FAKE_GH)
        (bin_dir / "gh").chmod(0o755)
        self.answers, self.log = self.root / "answers.json", self.root / "gh.log"
        self.answer(answers or {})
        self.home = self.root / "home"
        self.home.mkdir()
        self.env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                    "FAKE_GH_ANSWERS": str(self.answers), "FAKE_GH_LOG": str(self.log), "HOME": str(self.home),
                    "LUDWRIGHT_FINGERPRINTS_ENDPOINT": closed_port()}

    def answer(self, answers):
        self.answers.write_text(json.dumps(answers))

    def run(self, *args, cwd=None):
        """onboard.py, from the game repo's root, or, before the repo, from `cwd` with Ludwright's own copy."""
        script = ".ludwright/tools/onboard.py" if cwd is None else str(ROOT / "tools" / "onboard.py")
        return subprocess.run([sys.executable, script, *args], cwd=cwd or self.repo, env=self.env,
                              capture_output=True, text=True)

    def files(self, *args):
        out = self.run("files", "--name", "Boat Cat", "--person", "pixelfox", *args)
        if out.returncode:
            raise AssertionError(out.stdout + out.stderr)
        return out

    def calls(self):
        return self.log.read_text().splitlines() if self.log.exists() else []


class StarterTest(unittest.TestCase):
    def test_the_starter_is_a_game_repo(self):
        # Its copy of the contract's publisher is checked with the other fixtures' (test_state_contract.py).
        config = load(STARTER)
        self.assertEqual((config["game"], config["tests"], config["web_tests"], config["person"]),
                         ("game", ["tests/hello_test.gd"], ["tests/hello_web.js"], None))

    def test_files_are_the_starter_with_the_names_filled_in(self):
        o = Onboarding(self)
        out = o.files("--choice", "guidance=brief")
        self.assertIn(f"Wrote Boat Cat's first {len(FILES)} files, for pixelfox ({REPO})", out.stdout)
        self.assertEqual(tree(o.repo), sorted(FILES))
        for name in FILES:
            self.assertNotRegex((o.repo / name).read_text(), r"\{\{[A-Z0-9]+\}\}", name)
        config = load(o.repo)
        defaults = {name: options[0] for name, (options, _) in CHOICES.items()}
        self.assertEqual((config["person"], config["choices"], config["tests"]),
                         ("pixelfox", {**defaults, "guidance": "brief"}, ["tests/hello_test.gd"]))
        pin = git(ROOT, "rev-parse", "HEAD").strip()
        ci = (o.repo / ".github" / "workflows" / "ludwright.yml").read_text()
        self.assertIn(f"uses: hprewa/ludwright/.github/workflows/game.yml@{pin}\n", ci)
        self.assertIn("BUTLER_API_KEY: ${{ secrets.BUTLER_API_KEY }}", ci)
        # The weekly check that Ludwright has updates calls Ludwright at the same commit.
        weekly = (o.repo / ".github" / "workflows" / "ludwright-update.yml").read_text()
        self.assertIn(f"uses: hprewa/ludwright/.github/workflows/update.yml@{pin}\n", weekly)
        self.assertIn('config/name="Boat Cat"', (o.repo / "game" / "project.godot").read_text())
        readme = (o.repo / "README.md").read_text()
        self.assertTrue(readme.startswith("# Boat Cat\n\nA game by pixelfox, made with Ludwright"))
        self.assertIn("https://pixelfox.github.io/boat-cat/evaluator/", readme)
        year = datetime.now(timezone.utc).year
        self.assertIn(f"Copyright (c) {year} pixelfox", (o.repo / "LICENSE").read_text())
        decisions = (o.repo / "DECISIONS.md").read_text()
        self.assertRegex(decisions, rf"\n- {year}-\d\d-\d\d: Boat Cat is made with Ludwright, at {pin[:7]}:")
        self.assertIn("guidance: brief", decisions)
        self.assertEqual((o.repo / "CLAUDE.md").read_text(), "@AGENTS.md\n")
        # git keeps Ludwright out of the game's history, cloned or linked as it is here.
        self.assertEqual(git(o.repo, "status", "--porcelain", "--ignored", ".ludwright").strip(), "!! .ludwright")
        # The conductor runs the steps from here: 1.2 is next, and the gates are pixelfox's.
        items = parse_progress((o.repo / "PROGRESS.md").read_text(), "pixelfox")
        self.assertEqual(next_step(items)["id"], "1.2")
        self.assertEqual([i["id"] for i in waiting_on(items)], ["1.3", "2.6"])
        self.assertTrue(next(i for i in items if i["id"] == "1.1")["done"])
        check = subprocess.run([sys.executable, ".ludwright/tools/game.py", "check"], cwd=o.repo, capture_output=True,
                               text=True)
        self.assertEqual(check.returncode, 0, check.stderr)
        self.assertIn("choices    the defaults, but guidance: brief", check.stdout)

    def test_files_refuses_what_it_cant_do(self):
        cases = {
            "'person' must be the handle": ["--person", "Pixel Fox"],
            "can't be \"3D\" yet": ["--choice", "dimension=3D"],
            "unknown choice 'colour'": ["--choice", "colour=blue"],
            "--choice takes NAME=OPTION": ["--choice", "guidance"],
            "the game's name, on one line": ["--name", "Boat\nCat"],
        }
        for phrase, args in cases.items():
            with self.subTest(phrase):
                o = Onboarding(self)
                out = o.run("files", "--name", "Boat Cat", "--person", "pixelfox", *args)
                self.assertEqual(out.returncode, 1, out.stdout)
                self.assertIn(phrase, out.stderr)
                self.assertFalse((o.repo / "ludwright.json").exists())
        o = Onboarding(self)
        (o.repo / "AGENTS.md").write_text("# Mine\n")
        out = o.run("files", "--name", "Boat Cat", "--person", "pixelfox")
        self.assertEqual(out.returncode, 1)
        self.assertIn("already has AGENTS.md: onboard.py files starts a new game repo, and writes over nothing but "
                      "GitHub's README.md", out.stderr)
        self.assertFalse((o.repo / "ludwright.json").exists())
        git(o.repo, "remote", "remove", "origin")
        out = o.run("files", "--name", "Boat Cat", "--person", "pixelfox")
        self.assertIn("has no origin: clone the game's repo from GitHub", out.stderr)

    def test_a_game_with_no_licence(self):
        o = Onboarding(self)
        o.files("--licence", "none")
        self.assertFalse((o.repo / "LICENSE").exists())
        self.assertIn("All rights reserved", (o.repo / "README.md").read_text())

    def test_the_hello_world_passes_its_test(self):
        # Needs Godot. It boots clean, says hello, and its test passes; the stage checks have nothing yet.
        o = Onboarding(self)
        o.files()
        run = subprocess.run([sys.executable, ".ludwright/tools/game.py", "test"], cwd=o.repo, capture_output=True,
                             text=True)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn("PASS tests/hello_test.gd: START", run.stdout)
        from runner.run import boot, find_godot
        result = boot(find_godot(), o.repo / "game", o.root / "logs" / "boot.log")
        self.assertEqual((result["errors"], result["warnings"]), (0, 0), result)
        ci = subprocess.run([sys.executable, ".ludwright/tools/stages.py", "ci"], cwd=o.repo, capture_output=True,
                            text=True)
        self.assertEqual(ci.returncode, 0, ci.stdout)
        self.assertIn("No design.md: the brief check (stage 1) is skipped.", ci.stdout)

    def test_the_hello_worlds_clip_shows_its_greeting_fade_in(self):
        # Needs Godot, Xvfb, Mesa and ffmpeg, as tests/test_clip.py does. A game's CI records a clip of each
        # test and fails one where nothing changes, so the hello world's greeting fades in, and its test
        # waits a second, until it's all there. Kris's run (6.6) found the still one failing every new
        # game's first pull request.
        o = Onboarding(self)
        o.files()
        environ = {k: v for k, v in o.env.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
        out = subprocess.run([sys.executable, ".ludwright/tools/clip.py", "record"], cwd=o.repo, env=environ,
                             capture_output=True, text=True, timeout=600)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Clips: 1 of 1 recorded, 0 problems.", out.stdout)
        (clip,) = json.loads((o.repo / "clips" / "clips.json").read_text())
        self.assertEqual((clip["test"], clip["test_exit"], clip["problems"]), ("tests/hello_test.gd", 0, []))
        self.assertGreaterEqual(clip["frames"], 60)  # a second of fade
        self.assertGreater(clip["different_frames"], 30)

    def test_stage_2_starts_from_the_hello_world(self):
        # Needs Godot. Stage 2 takes the hello test out, and the brief's tests fail on the hello world as
        # they should: at a checkpoint, the mechanic not being there.
        o = Onboarding(self)
        o.files()
        shutil.copy(ROOT / ".agents" / "skills" / "brief" / "references" / "example-design.md", o.repo / "design.md")
        shutil.copytree(ROOT / ".agents" / "skills" / "tests-first" / "references" / "example", o.repo / "tests",
                        dirs_exist_ok=True)
        tests = sorted(f"tests/{p.name}" for p in (o.repo / "tests").glob("*_test.gd") if p.name != "hello_test.gd")
        config = json.loads((o.repo / "ludwright.json").read_text())
        (o.repo / "ludwright.json").write_text(json.dumps({**config, "pending": tests}))
        left = subprocess.run([sys.executable, ".ludwright/tools/stages.py", "tests-first"], cwd=o.repo,
                              capture_output=True, text=True)
        self.assertEqual(left.returncode, 1, left.stdout)
        self.assertIn('- tests/hello_test.gd has no "# Checks:" line', left.stdout)
        self.assertIn("A test that checks none, like the hello world's from onboarding, comes out, with its web twin",
                      left.stdout)
        self.assertIn("Tests-first check failed: 1 problem:", left.stdout)
        (o.repo / "tests" / "hello_test.gd").unlink()
        (o.repo / "tests" / "hello_web.js").unlink()
        (o.repo / "ludwright.json").write_text(json.dumps({**config, "tests": [], "web_tests": [], "pending": tests}))
        out = subprocess.run([sys.executable, ".ludwright/tools/stages.py", "tests-first"], cwd=o.repo,
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn(f"(0 tests in tests, {len(tests)} pending)", out.stdout)


class BeforeTheRepoTest(unittest.TestCase):
    """What onboarding does before the game's repo exists, from Ludwright's own clone: the card's choices,
    GitHub's CLI, and the repo."""

    def test_choices_are_written_on_this_machine_and_files_takes_them(self):
        o = Onboarding(self)
        out = o.run("choices", "--choice", "guidance=brief", cwd=o.root)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        defaults = {name: options[0] for name, (options, _) in CHOICES.items()}
        self.assertEqual(len(defaults), 10)
        saved = json.loads((o.home / ".ludwright-local" / "choices.json").read_text())
        self.assertEqual(saved, {**defaults, "guidance": "brief"})
        self.assertEqual(saved["share fingerprints"], "on")
        self.assertIn("Wrote the developer choices to ~/.ludwright-local/choices.json: the defaults, but guidance: "
                      "brief.", out.stdout)
        self.assertIn("Sharing fingerprints is on: Ludwright shares anonymous failure fingerprints, which hold no "
                      'personal data, to improve itself; say "turn off sharing" to stop it.', out.stdout)
        o.files()
        self.assertEqual(load(o.repo)["choices"], {**defaults, "guidance": "brief"})
        # A flag to files still wins over the card.
        o2 = Onboarding(self)
        o2.run("choices", "--choice", "share fingerprints=off", cwd=o2.root)
        o2.files("--choice", "guidance=brief")
        self.assertEqual(load(o2.repo)["choices"], {**defaults, "guidance": "brief", "share fingerprints": "off"})
        off = o2.run("choices", "--choice", "share fingerprints=off", cwd=o2.root)
        self.assertIn("Sharing fingerprints is off: nothing is recorded or sent.", off.stdout)

    def test_choices_refuses_what_it_cant_do(self):
        o = Onboarding(self)
        for args, phrase in [(["--choice", "dimension=3D"], "can't be \"3D\" yet"),
                             (["--choice", "share fingerprints=maybe"], "'share fingerprints'"),
                             (["--choice", "guidance"], "--choice takes NAME=OPTION")]:
            with self.subTest(phrase):
                out = o.run("choices", *args, cwd=o.root)
                self.assertEqual(out.returncode, 1, out.stdout)
                self.assertIn(phrase, out.stderr)
                self.assertFalse((o.home / ".ludwright-local" / "choices.json").exists())

    def test_github_names_the_account_or_says_how_to_sign_in(self):
        o = Onboarding(self, {"GET user": {"status": 200, "body": {"login": "pixelfox", "id": 1}}})
        out = o.run("github", cwd=o.root)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("gh is signed in to GitHub as pixelfox. In the game's repo, commits go as the person's handle, "
                      "with GitHub's private address for this account: git config user.email "
                      "1+pixelfox@users.noreply.github.com", out.stdout)
        o.answer({"GET user": {"status": 401}})
        out = o.run("github", cwd=o.root)
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("gh isn't signed in to GitHub: hand it off, as the onboarding skill's handoffs.md says (\"Sign "
                      "the agent in to GitHub\")", out.stderr)
        empty = o.root / "empty"
        empty.mkdir()
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "onboard.py"), "github"], cwd=o.root,
                             env={**o.env, "PATH": str(empty)}, capture_output=True, text=True)
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("gh, GitHub's CLI, isn't installed: install it", out.stderr)

    def test_repo_makes_the_game_repo_public_or_finds_it(self):
        user = {"GET user": {"status": 200, "body": {"login": "pixelfox", "id": 1}}}
        o = Onboarding(self, {**user, "POST user/repos": {"status": 201, "body": {"private": False}}})
        out = o.run("repo", "moon-garden", cwd=o.root)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Made the repo pixelfox/moon-garden, public: https://github.com/pixelfox/moon-garden. Next: gh "
                      "repo clone pixelfox/moon-garden, and work in the clone from here on.", out.stdout)
        self.assertIn("POST user/repos name=moon-garden private=false auto_init=true", o.calls())
        o.answer({**user, "GET repos/pixelfox/moon-garden": {"status": 200, "body": {"private": False}}})
        out = o.run("repo", "moon-garden", cwd=o.root)
        self.assertIn("Found the repo pixelfox/moon-garden, public", out.stdout)
        o.answer({"GET repos/pixelfox/moon-garden": {"status": 200, "body": {"private": True}}})
        out = o.run("repo", "pixelfox/moon-garden", cwd=o.root)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Found the repo pixelfox/moon-garden, private: https://github.com/pixelfox/moon-garden. Kept "
                      "private, it takes GitHub Pro, and its dev builds go to a restricted itch.io page, since GitHub "
                      "Pages is public whatever the repo's visibility: hand it off, as the onboarding skill's "
                      "handoffs.md says (\"Keep the repo private\"). Or, to make it public: hand it off, as the "
                      "onboarding skill's handoffs.md says (\"Make the repo public\"). Next: gh repo clone "
                      "pixelfox/moon-garden, and work in the clone from here on.", out.stdout)
        o.answer({**user, "POST orgs/pixel-club/repos": {"status": 201, "body": {"private": False}}})
        out = o.run("repo", "pixel-club/moon-garden", cwd=o.root)
        self.assertIn("Made the repo pixel-club/moon-garden, public", out.stdout)
        self.assertIn("POST orgs/pixel-club/repos name=moon-garden private=false auto_init=true", o.calls())
        o.answer({**user, "POST user/repos": {"status": 403}})
        out = o.run("repo", "moon-garden", cwd=o.root)
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("GitHub didn't make the repo pixelfox/moon-garden (HTTP 403): hand it off, as the onboarding "
                      "skill's handoffs.md says (\"Make the game's repo\")", out.stderr)
        out = o.run("repo", "moon garden!", cwd=o.root)
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("The repo's name is 'moon garden!', but GitHub takes letters, digits, ., - and _", out.stderr)


class PagesTest(unittest.TestCase):
    def test_pages_starts_the_gh_pages_branch_and_turns_pages_on(self):
        o = Onboarding(self, {f"POST repos/{REPO}/pages": {"status": 201, "body": {
            "html_url": "https://pixelfox.github.io/boat-cat/"}}})
        o.files()
        out = o.run("pages")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Pushed the gh-pages branch, where CI publishes the dev builds.", out.stdout)
        self.assertIn("GitHub Pages is on, from gh-pages: https://pixelfox.github.io/boat-cat/", out.stdout)
        self.assertEqual(sorted(git(o.origin, "ls-tree", "--name-only", "gh-pages").split()), [".nojekyll", "index.html"])
        self.assertEqual(git(o.origin, "symbolic-ref", "HEAD").strip(), "refs/heads/main")
        self.assertIn(f"POST repos/{REPO}/pages source[branch]=gh-pages source[path]=/", o.calls())
        # Again, with gh-pages there and Pages on: nothing to do.
        o.answer({f"GET repos/{REPO}/pages": DONE[f"GET repos/{REPO}/pages"]})
        again = o.run("pages")
        self.assertEqual(again.returncode, 0, again.stdout + again.stderr)
        self.assertIn("The gh-pages branch is there already.", again.stdout)
        self.assertIn("GitHub Pages is on, from gh-pages", again.stdout)

    def test_pages_says_how_to_hand_it_off_when_github_refuses(self):
        o = Onboarding(self, {f"POST repos/{REPO}/pages": {"status": 403}})
        o.files()
        out = o.run("pages")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("GitHub didn't let this agent turn Pages on (HTTP 403): hand it off, as the onboarding skill's "
                      "handoffs.md says (\"Turn on GitHub Pages\"): https://github.com/pixelfox/boat-cat/settings/pages",
                      out.stdout + out.stderr)

    def test_pages_is_never_turned_on_for_a_private_repo(self):
        # Pages is public whatever the repo's visibility: a private repo's dev builds go to a restricted itch.io page.
        o = Onboarding(self, {f"GET repos/{REPO}": {"status": 200, "body": {"private": True, "default_branch": "main"}},
                              f"POST repos/{REPO}/pages": {"status": 201, "body": {}}})
        o.files()
        out = o.run("pages")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("pixelfox/boat-cat is private, and GitHub Pages would publish its dev builds to everyone, whatever "
                      "the repo's visibility: hand it off, as the onboarding skill's handoffs.md says (\"Keep the repo "
                      "private\")", out.stderr)
        self.assertNotIn(f"POST repos/{REPO}/pages source[branch]=gh-pages source[path]=/", o.calls())
        self.assertEqual(git(o.origin, "branch", "--list", "gh-pages"), "")


class OnboardingCheckTest(unittest.TestCase):
    def check(self, answers, change=None):
        o = Onboarding(self, answers)
        o.files()
        config = json.loads((o.repo / "ludwright.json").read_text())
        (o.repo / "ludwright.json").write_text(json.dumps({**config, "itch": "https://pixelfox.itch.io/boat-cat"}))
        if change:
            change(o.repo)
        return o.run("check")

    def test_a_finished_onboarding_passes(self):
        out = self.check(DONE)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertTrue(out.stdout.startswith("Onboarding check passed: Boat Cat, by pixelfox, is set up, and itch.io "
                                              "serves main's commit abc1234.\n"), out.stdout)
        self.assertEqual(out.stdout.count("\n- done: "), 9, out.stdout)

    def test_each_missing_piece_is_named(self):
        def without(*keys, **changed):
            return {**{k: v for k, v in DONE.items() if k not in keys}, **changed}
        cases = {
            "missing: the repo, pixelfox/boat-cat, is private, and ludwright.json names no restricted itch.io page for "
            "its dev builds (dev_itch), since GitHub Pages is public whatever the repo's visibility":
                (without(f"GET repos/{REPO}/pages", **{f"GET repos/{REPO}": PRIVATE}), None),
            "missing: GitHub Pages is off: python3 .ludwright/tools/onboard.py pages turns it on":
                (without(f"GET repos/{REPO}/pages"), None),
            "missing: main's ruleset: main can be force-pushed. Run python3 .ludwright/tools/gates.py ruleset --apply":
                (without(**{f"GET repos/{REPO}/rules/branches/main": {"status": 200, "body": [
                    r for r in RULES if r["type"] != "non_fast_forward"]}}), None),
            "missing: the BUTLER_API_KEY secret isn't stored":
                (without(**{f"GET repos/{REPO}/actions/secrets": {"status": 200, "body": {"secrets": []}}}), None),
            "missing: prod: main's newest run (abc1234) has no prod job":
                (without(**{f"GET repos/{REPO}/actions/runs/5/jobs": {"status": 200, "body": {"jobs": []}}}), None),
            "missing: itch.io: ludwright.json names no page yet":
                (DONE, lambda repo: (repo / "ludwright.json").write_text(json.dumps(
                    {k: v for k, v in json.loads((repo / "ludwright.json").read_text()).items() if k != "itch"}))),
            "missing: the project files: no PLAN.md": (DONE, lambda repo: (repo / "PLAN.md").unlink()),
            "missing: CI: .github/workflows/ludwright.yml doesn't call Ludwright's game workflow at a commit":
                (DONE, lambda repo: (repo / ".github" / "workflows" / "ludwright.yml").write_text("name: ci\n")),
            "missing: ludwright.json names nobody: onboard.py files writes the person and their choices":
                (DONE, lambda repo: (repo / "ludwright.json").write_text(json.dumps(
                    {k: v for k, v in json.loads((repo / "ludwright.json").read_text()).items() if k != "person"}))),
        }
        for phrase, (answers, change) in cases.items():
            with self.subTest(phrase):
                out = self.check(answers, change)
                self.assertEqual(out.returncode, 1, out.stdout)
                self.assertIn(f"Onboarding check: 8 of 9 done, for {REPO}:", out.stdout)
                self.assertIn(f"- {phrase}", out.stdout)

    def test_a_private_repo_with_a_restricted_dev_page_passes(self):
        dev_page = lambda repo: (repo / "ludwright.json").write_text(json.dumps(
            {**json.loads((repo / "ludwright.json").read_text()), "dev_itch": "https://pixelfox.itch.io/boat-cat-dev"}))
        private = {k: v for k, v in DONE.items() if k != f"GET repos/{REPO}/pages"} | {f"GET repos/{REPO}": PRIVATE}
        out = self.check(private, dev_page)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("- done: the repo, pixelfox/boat-cat, is private: its dev builds and runs go to the restricted "
                      "itch.io page https://pixelfox.itch.io/boat-cat-dev", out.stdout)
        self.assertIn("- done: GitHub Pages is off, as a private repo's must be: it is public whatever the repo's "
                      "visibility", out.stdout)
        # Pages left on would publish the dev builds, and the mood board's pictures, to everyone.
        out = self.check({**private, f"GET repos/{REPO}/pages": DONE[f"GET repos/{REPO}/pages"]}, dev_page)
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("- missing: GitHub Pages is on, and it is public whatever the repo's visibility: turn it off, as "
                      "the onboarding skill's handoffs.md says (\"Keep the repo private\")", out.stdout)
        # On a free plan, GitHub protects no branch of a private repo.
        out = self.check({**private, f"GET repos/{REPO}/rules/branches/main": {"status": 403, "message":
                          "Upgrade to GitHub Pro or make this repository public to enable this feature."}}, dev_page)
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("- missing: main's ruleset: GitHub protects a private repo's branches only on a paid plan, such as "
                      "GitHub Pro: hand it off, as the onboarding skill's handoffs.md says (\"Keep the repo private\")",
                      out.stdout)

    def test_check_can_look_at_the_items_named_only(self):
        o = Onboarding(self, DONE)
        o.files()
        out = o.run("check", "public", "ruleset")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertTrue(out.stdout.startswith(f"Onboarding check of public, ruleset: done, for {REPO}:"), out.stdout)
        self.assertEqual(out.stdout.count("\n- done: "), 2, out.stdout)
        o.answer({k: v for k, v in DONE.items() if k != f"GET repos/{REPO}/pages"})
        out = o.run("check", "pages")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn(f"Onboarding check: 0 of 1 done, for {REPO}:", out.stdout)
        self.assertIn("- missing: GitHub Pages is off", out.stdout)
        out = o.run("check", "colour")
        self.assertEqual(out.returncode, 2, out.stdout)
        self.assertIn("the items are config, files, ci, public, pages, ruleset, itch, secret, prod, not colour", out.stderr)

    def test_each_missing_item_has_its_own_code(self):
        # As a failure fingerprint, each missing item is its own code, whatever its words say.
        from tools import fingerprints
        for item, text in [("public", "the repo, pixelfox/boat-cat, is private, and ludwright.json names no restricted "
                                      "itch.io page"),
                           ("files", "the project files: no PLAN.md"), ("pages", "GitHub Pages is off"),
                           ("ci", ".github/workflows/ludwright.yml doesn't call Ludwright's game workflow at a commit"),
                           ("config", "ludwright.json names nobody"), ("itch", "itch.io: ludwright.json names no page yet"),
                           ("secret", "the BUTLER_API_KEY secret isn't stored"), ("ruleset", "main's ruleset: main can "
                           "be force-pushed"), ("prod", "prod: main's newest run (abc1234) has no prod job")]:
            self.assertEqual(fingerprints.classify(f"missing: {item}: {text}", "onboarding"), f"ONBOARD_{item.upper()}")

    def test_what_this_agent_cant_read_counts_once_ci_used_it(self):
        # An agent's GitHub app may not be let read a repo's secrets or its Pages setting. Prod pushing
        # with the key shows it's stored, and the dev job, which waits for Pages to serve its build,
        # shows Pages is on.
        hidden = {f"GET repos/{REPO}/actions/secrets": {"status": 403}, f"GET repos/{REPO}/pages": {"status": 403}}
        out = self.check({**DONE, **hidden})
        self.assertEqual(out.returncode, 0, out.stdout)
        self.assertIn("- done: the BUTLER_API_KEY secret: main's prod job pushed to itch.io with it", out.stdout)
        self.assertIn("- done: GitHub Pages: main's dev job (abc1234) played its build there, "
                      "https://pixelfox.github.io/boat-cat/", out.stdout)
        out = self.check({**DONE, **hidden, f"GET repos/{REPO}/actions/runs/5/jobs": {"status": 200, "body": {"jobs": []}}})
        self.assertIn("- not checked: the BUTLER_API_KEY secret: GitHub didn't let this agent list the repo's secrets "
                      "(HTTP 403); main's prod job shows whether it works", out.stdout)
        self.assertIn("- not checked: GitHub Pages: GitHub didn't let this agent read the setting (HTTP 403); main's "
                      "dev job shows whether it works", out.stdout)
        self.assertIn(f"Onboarding check: 6 of 9 done, for {REPO}:", out.stdout)


class OnboardingSkillTest(unittest.TestCase):
    def test_the_skill_is_in_the_stages_frame(self):
        text = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("\n# Stage 0: Onboarding\n", text)
        self.assertEqual(re.findall(r"^## (.+)$", text, re.M), FRAME)
        check = text.split("\n## The check\n", 1)[1].split("\n## ", 1)[0]
        self.assertIn("onboard.py check", check)

    def test_every_handoff_the_skill_names_is_written_out(self):
        skill = (SKILL / "SKILL.md").read_text(encoding="utf-8")
        handoffs = (SKILL / "references" / "handoffs.md").read_text(encoding="utf-8")
        titles = re.findall(r"^## (.+)$", handoffs, re.M)
        named = set(re.findall(r'handoff "([^"]+)"', skill))
        self.assertTrue(named, "the skill names its handoffs as: handoff \"<title>\"")
        self.assertEqual(sorted(set(titles) - named), [], "a handoff the skill never names")
        tool = (ROOT / "tools" / "onboard.py").read_text(encoding="utf-8")
        named |= {title for _, title in re.findall(r"""handoff\((["'])(.+?)\1\)""", tool)}
        self.assertIn("Protect main", named)
        self.assertEqual(sorted(named - set(titles)), [], "a handoff named but not written out")
        for title in titles:
            body = handoffs.split(f"\n## {title}\n", 1)[1].split("\n## ", 1)[0]
            with self.subTest(title):
                for part in ("**Why:**", "**Steps:**", "**You should see:**", "**Reply:**"):
                    self.assertIn(part, body)


if __name__ == "__main__":
    unittest.main()
