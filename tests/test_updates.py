"""Updates (SPEC.md, "Plug and play: slots and modules", Updates): what's new upstream of Ludwright's
modules and of a game's Ludwright (tools/upstream.py), and the conductor's `update`.

Each test builds its world in a temporary folder: "GitHub" is a folder of git repos there, which git
reaches at their GitHub addresses through url.insteadOf; an upstream repo the modules draw on; a copy of
this Ludwright, as a repo whose main moves on; a game repo with its origin and its .ludwright/ clone;
and a stand-in for `gh api` that holds issues as GitHub's REST API does. Nothing reaches the network.
"""

import hashlib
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
UPSTREAM = "https://github.com/example/game-skills"
LUDWRIGHT_REPO = "hprewa/ludwright"
GAME_REPO = "pixelfox/moon-garden"
MIT = ("MIT License\n\nCopyright (c) 2026 Example\n\nPermission is hereby granted, free of charge, to any person "
       "obtaining a copy of this software.\n")
GIT_ENV = {"GIT_AUTHOR_NAME": "Pixel Fox", "GIT_AUTHOR_EMAIL": "pixelfox@example.com",
           "GIT_COMMITTER_NAME": "Pixel Fox", "GIT_COMMITTER_EMAIL": "pixelfox@example.com"}
# The line `update` ends with, which the newer Ludwright of UpdateTest changes, to show which conductor ran.
NEXT = "Next, as for any step:"

# A stand-in for `gh api` with one thing of GitHub's: issues, kept in FAKE_GH_STATE. It lists them (newest
# first, a page at a time), opens one, edits or closes one, and comments on one, reading each request's
# JSON from stdin (--input -); each call is logged to FAKE_GH_LOG. Anything else is a 404.
FAKE_GH = r'''#!/usr/bin/env python3
import json, os, re, sys
args = sys.argv[1:]
if args[:1] != ["api"]:
    sys.exit("fake gh: only gh api")
path, rest = args[1], args[2:]
method = rest[rest.index("-X") + 1] if "-X" in rest else "GET"
data = json.loads(sys.stdin.read() or "{}") if "--input" in rest else {}
state_path = os.environ["FAKE_GH_STATE"]
state = json.load(open(state_path)) if os.path.exists(state_path) else {"issues": [], "comments": []}
with open(os.environ["FAKE_GH_LOG"], "a") as log:
    log.write(f"{method} {path}\n")
m = re.fullmatch(r"repos/([\w.-]+/[\w.-]+)/issues(?:/(\d+))?(/comments)?(?:\?(.*))?", path)
if not m:
    sys.exit("gh: Not Found (HTTP 404)")
repo, number, comments, query = m.groups()
query = dict(p.split("=", 1) for p in (query or "").split("&") if p)
mine = [i for i in state["issues"] if i["repo"] == repo]
if method == "GET" and not number:
    wanted = query.get("state", "open")
    found = sorted((i for i in mine if wanted == "all" or i["state"] == wanted), key=lambda i: -i["number"])
    size, page = int(query.get("per_page", 30)), int(query.get("page", 1))
    out = found[(page - 1) * size:page * size]
elif method == "POST" and not number:
    n = max((i["number"] for i in mine), default=0) + 1
    out = {"repo": repo, "number": n, "title": data["title"], "body": data.get("body", ""), "state": "open",
           "state_reason": None, "html_url": f"https://github.com/{repo}/issues/{n}"}
    state["issues"].append(out)
elif number and comments and method == "POST":
    out = {"repo": repo, "issue": int(number), "body": data["body"]}
    state["comments"].append(out)
elif number and not comments and method == "PATCH":
    out = next(i for i in mine if i["number"] == int(number))
    out.update({k: v for k, v in data.items() if k in ("title", "body", "state", "state_reason")})
else:
    sys.exit("gh: Not Found (HTTP 404)")
json.dump(state, open(state_path, "w"))
print(json.dumps(out))
'''


def git(where, *args):
    out = subprocess.run(["git", "-c", "init.defaultBranch=main", "-c", "commit.gpgsign=false", *args], cwd=where,
                         capture_output=True, text=True, env={**os.environ, **GIT_ENV})
    if out.returncode:
        raise AssertionError(f"git {' '.join(args)} in {where}: {out.stderr}")
    return out.stdout.strip()


def commit(where, files, message):
    """Writes `files` (name: text, or None to delete it) in the repo at `where`, commits all, returns the commit."""
    for name, text in files.items():
        path = Path(where) / name
        if text is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
    git(where, "add", "-A")
    git(where, "commit", "-q", "-m", message)
    return git(where, "rev-parse", "HEAD")


def ludwright_copy(dest):
    """This Ludwright's files, those git tracks or would, without its history. (In CI's container, the
    checkout is another user's, and only the checkout's own step marks it safe.)"""
    names = subprocess.run(["git", "-c", "safe.directory=*", "ls-files", "-co", "--exclude-standard", "-z"], cwd=ROOT,
                           capture_output=True,
                           text=True, check=True).stdout.split("\0")
    for name in filter(None, names):
        source = ROOT / name
        if source.is_symlink() or not source.is_file():
            continue
        (dest / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest / name)
    return dest


def sha256(text):
    return hashlib.sha256(text.encode()).hexdigest()


class World:
    """A temporary folder: "GitHub" in ./gh/, reached at https://github.com/, and the stand-in gh on PATH."""

    def __init__(self, test):
        self.dir = Path(tempfile.mkdtemp(prefix="ludwright-updates-"))
        test.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.github = self.dir / "gh"
        self.github.mkdir()
        bin_dir = self.dir / "bin"
        bin_dir.mkdir()
        (bin_dir / "gh").write_text(FAKE_GH)
        (bin_dir / "gh").chmod(0o755)
        self.state, self.log = self.dir / "gh.json", self.dir / "gh.log"
        env = {k: v for k, v in os.environ.items() if not k.startswith(("GITHUB_", "GIT_CONFIG"))}
        self.env = {**env, **GIT_ENV, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
                    "FAKE_GH_STATE": str(self.state), "FAKE_GH_LOG": str(self.log), "LUDWRIGHT_TELEMETRY": "off",
                    "HOME": str(self.dir), "GIT_CONFIG_COUNT": "1",
                    "GIT_CONFIG_KEY_0": f"url.{self.github.as_uri()}/.insteadOf",
                    "GIT_CONFIG_VALUE_0": "https://github.com/"}
        os.environ.update({k: self.env[k] for k in ("GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0", "GIT_CONFIG_VALUE_0")})
        test.addCleanup(lambda: [os.environ.pop(k, None) for k in ("GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0",
                                                                  "GIT_CONFIG_VALUE_0")])

    def repo(self, name):
        """An empty repo, as GitHub would hold `name` (owner/name)."""
        path = self.github / name
        path.mkdir(parents=True)
        git(path, "init", "-q")
        return path

    def run(self, script, *args, cwd, **env):
        return subprocess.run([sys.executable, str(script), *args], cwd=cwd, capture_output=True, text=True,
                              env={**self.env, **env}, timeout=300)

    def data(self):
        return json.loads(self.state.read_text()) if self.state.exists() else {"issues": [], "comments": []}

    def issues(self, repo):
        return [i for i in self.data()["issues"] if i["repo"] == repo]

    def comments(self, repo, number):
        return [c["body"] for c in self.data()["comments"] if c["repo"] == repo and c["issue"] == number]

    def close(self, repo, number, reason):
        """The person closes an issue: as completed, or as not planned."""
        data = self.data()
        issue = next(i for i in data["issues"] if i["repo"] == repo and i["number"] == number)
        issue.update({"state": "closed", "state_reason": reason})
        self.state.write_text(json.dumps(data))

    def calls(self):
        return self.log.read_text() if self.log.exists() else ""


class Watched(unittest.TestCase):
    """An upstream repo, example/game-skills, and a copy of Ludwright whose adapted modules, brief, style-guide
    and feature-loop, draw on one file of it each, pinned at its first commit. No test changes style-guide's."""

    def setUp(self):
        self.world = World(self)
        self.up = self.world.repo("example/game-skills")
        self.pin = commit(self.up, {"LICENSE": MIT, "skills/brief.md": "# Brief\n\nAsk one round of questions.\n",
                                    "skills/grow.md": "# Grow\n\nOne feature a sitting.\n",
                                    "skills/look.md": "# Look\n\nOne line settles the look.\n",
                                    "README.md": "# Game skills\n"}, "First skills")
        self.lw = ludwright_copy(self.world.dir / "ludwright")
        self.source("brief", ["skills/brief.md"])
        self.source("style-guide", ["skills/look.md"])
        self.source("feature-loop", ["skills/grow.md"])

    def source(self, module, files, commit=None, repo=UPSTREAM):
        path = self.lw / ".agents" / "skills" / module / "module.json"
        manifest = json.loads(path.read_text())
        manifest["sources"] = [{"repo": repo, "commit": commit or self.pin, "licence": "MIT",
                                "licence_sha256": sha256(MIT), "files": files, "took": "an idea or two"}]
        path.write_text(json.dumps(manifest, indent=2))

    def watch(self, *args):
        return self.world.run(self.lw / "tools" / "upstream.py", "watch", *args, cwd=self.lw,
                              GITHUB_REPOSITORY=LUDWRIGHT_REPO)

    def changes(self, module):
        return self.world.run(self.lw / "tools" / "upstream.py", "changes", module, cwd=self.lw,
                              GITHUB_REPOSITORY=LUDWRIGHT_REPO)

    def titled(self):
        return {i["title"]: i for i in self.world.issues(LUDWRIGHT_REPO)}


class WatchTest(Watched):
    def test_nothing_new_upstream_opens_nothing(self):
        out = self.watch("--issues")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("brief: nothing new upstream in the files it draws on", out.stdout)
        self.assertIn("feature-loop: nothing new upstream in the files it draws on", out.stdout)
        self.assertEqual(self.world.issues(LUDWRIGHT_REPO), [])

    def test_a_change_upstream_in_a_file_drawn_on_opens_its_modules_issue(self):
        commit(self.up, {"README.md": "# Game skills\n\nNow with pictures.\n"}, "Pictures in the README")
        out = self.watch("--issues")
        self.assertIn("brief: nothing new upstream in the files it draws on", out.stdout)
        self.assertEqual(self.world.issues(LUDWRIGHT_REPO), [])
        first = commit(self.up, {"skills/brief.md": "# Brief\n\nAsk two rounds of questions.\n"},
                       "Two rounds of questions")
        out = self.watch("--issues")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("brief: 1 commit upstream in the files it draws on", out.stdout)
        self.assertIn("Opened #1: Upstream changes for the brief module", out.stdout)
        (issue,) = self.world.issues(LUDWRIGHT_REPO)
        self.assertEqual(issue["title"], "Upstream changes for the brief module")
        for text in (f"{UPSTREAM}/commit/{first}", "Two rounds of questions", "`skills/brief.md`: changed, +1 -1",
                     f"{UPSTREAM}/compare/{self.pin}...{first}", '"update the brief module"', "module-update"):
            self.assertIn(text, issue["body"])
        self.assertNotIn("Pictures", issue["body"])
        self.assertNotIn("feature-loop", issue["title"])
        # A week with nothing new: the same issue, as it was. Then another commit: the same issue, updated.
        out = self.watch("--issues")
        self.assertEqual(len(self.world.issues(LUDWRIGHT_REPO)), 1)
        self.assertNotIn("PATCH", self.world.calls())
        second = commit(self.up, {"skills/brief.md": "# Brief\n\nAsk two rounds, then pitch.\n"}, "Pitch after them")
        out = self.watch("--issues")
        self.assertIn("Updated #1: Upstream changes for the brief module", out.stdout)
        (issue,) = self.world.issues(LUDWRIGHT_REPO)
        self.assertIn(f"{UPSTREAM}/commit/{first}", issue["body"])
        self.assertIn(f"{UPSTREAM}/commit/{second}", issue["body"])
        self.assertLess(issue["body"].index("Two rounds of questions"), issue["body"].index("Pitch after them"))
        # Once the module takes them, its pin moving on, the watch closes the issue and says why.
        self.source("brief", ["skills/brief.md"], commit=second)
        out = self.watch("--issues")
        self.assertIn("Closed #1: Upstream changes for the brief module", out.stdout)
        (issue,) = self.world.issues(LUDWRIGHT_REPO)
        self.assertEqual((issue["state"], issue["state_reason"]), ("closed", "completed"))
        self.assertIn("nothing new upstream", self.world.comments(LUDWRIGHT_REPO, 1)[0])

    def test_without_issues_it_only_says_what_it_found(self):
        commit(self.up, {"skills/grow.md": "# Grow\n\nTwo features a sitting.\n"}, "Grow faster")
        out = self.watch()
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("feature-loop: 1 commit upstream in the files it draws on", out.stdout)
        self.assertEqual(self.world.calls(), "")

    def test_a_licence_change_upstream_blocks_its_source(self):
        new = MIT.replace("MIT License", "Business Source License 1.1") + "No production use.\n"
        relicensed = commit(self.up, {"LICENSE": new, "skills/brief.md": "# Brief\n\nAsk two rounds.\n"}, "Relicense")
        # Before any issue says so, nothing is taken from it.
        out = self.changes("brief")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("the licence file of https://github.com/example/game-skills changed upstream", out.stdout)
        self.assertNotIn("Ask two rounds", out.stdout)
        out = self.watch("--issues")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("Licence of https://github.com/example/game-skills: changed since the pin, so nothing more is "
                      "taken from it until Harsh settles it", out.stdout)
        titled = self.titled()
        blocking = titled["Licence changed upstream: example/game-skills"]
        for text in ("**Blocking.**", "brief", "feature-loop", "+Business Source License 1.1", "-MIT License",
                     f"{UPSTREAM}/blob/{relicensed}/LICENSE", "close this issue as completed",
                     "close it as not planned", sha256(new)):
            self.assertIn(text, blocking["body"])
        self.assertIn(f"#{blocking['number']}", titled["Upstream changes for the brief module"]["body"])
        # Nothing more is taken from it, for either module, while the issue is open.
        for module in ("brief", "feature-loop"):
            out = self.changes(module)
            self.assertEqual(out.returncode, 1, out.stdout)
            self.assertIn(f"#{blocking['number']}", out.stdout)
            self.assertIn("nothing more is taken from it", out.stdout)
            self.assertNotIn("Ask two rounds", out.stdout)
        # Harsh closes it as not planned: it stays blocked, and the watch doesn't ask again.
        self.world.close(LUDWRIGHT_REPO, blocking["number"], "not_planned")
        out = self.changes("brief")
        self.assertEqual(out.returncode, 1, out.stdout)
        self.assertIn("closed it as not planned", out.stdout)
        out = self.watch("--issues")
        self.assertIn(f"Harsh closed #{blocking['number']} as not planned, so nothing more is taken from it", out.stdout)
        self.assertIn(f"Harsh closed #{blocking['number']} as not planned",
                      self.titled()["Upstream changes for the brief module"]["body"])
        self.assertEqual([t for t in self.titled() if t.startswith("Licence")], [blocking["title"]])
        self.assertEqual(sum(i["title"].startswith("Licence") for i in self.world.issues(LUDWRIGHT_REPO)), 1)
        # Read again and found fine, closed as completed: the changes come, with the new licence's hash.
        self.world.close(LUDWRIGHT_REPO, blocking["number"], "completed")
        out = self.changes("brief")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("+Ask two rounds.", out.stdout)
        self.assertIn(f"commit {relicensed}", out.stdout)
        self.assertIn(f"licence_sha256 {sha256(new)}", out.stdout)

    def test_a_licence_file_renamed_is_the_same_licence_and_one_added_is_a_change(self):
        self.source("brief", ["skills/brief.md"])
        head = commit(self.up, {"LICENSE": None, "LICENSE.md": MIT, "skills/brief.md": "# Brief\n\nAsk once.\n"},
                      "Licence as markdown")
        out = self.watch("--issues")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertNotIn("Licence of", out.stdout)
        self.assertEqual([t for t in self.titled() if t.startswith("Licence")], [])
        out = self.changes("brief")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn(f"commit {head} and licence_sha256 {sha256(MIT)}", out.stdout)
        # A second licence file beside it is a change, though the first is as it was.
        commit(self.up, {"COPYING": "GNU GENERAL PUBLIC LICENSE\nVersion 3\n"}, "Assets under the GPL")
        out = self.watch("--issues")
        self.assertIn("Licence of https://github.com/example/game-skills: changed since the pin", out.stdout)
        self.assertIn("its licence files aren't the ones at the pin: LICENSE then, COPYING and LICENSE.md now",
                      self.titled()["Licence changed upstream: example/game-skills"]["body"])
        self.assertEqual(self.changes("brief").returncode, 1)

    def test_closing_a_modules_issue_by_hand_doesnt_stop_the_watch(self):
        commit(self.up, {"skills/brief.md": "# Brief\n\nAsk once.\n"}, "Ask once")
        self.watch("--issues")
        issue = self.titled()["Upstream changes for the brief module"]
        self.assertIn("Closing this issue by hand doesn't stop the watch", issue["body"])
        self.world.close(LUDWRIGHT_REPO, issue["number"], "not_planned")
        out = self.watch("--issues")
        self.assertIn("Opened #2: Upstream changes for the brief module", out.stdout)

    def test_a_source_that_cant_be_read_is_in_its_modules_issue(self):
        self.source("brief", ["skills/brief.md"], repo="https://github.com/example/gone")
        self.source("feature-loop", ["skills/grow.md"], commit="1" * 40)
        out = self.watch("--issues")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        titled = self.titled()
        self.assertIn("couldn't be read", titled["Upstream changes for the brief module"]["body"])
        self.assertIn("isn't in its history", titled["Upstream changes for the feature-loop module"]["body"])


class ChangesTest(Watched):
    def test_changes_are_the_files_drawn_on_and_nothing_else(self):
        head = commit(self.up, {"skills/brief.md": "# Brief\n\nAsk two rounds.\n", "skills/grow.md": "# Grow\n\nTwo.\n",
                                "README.md": "# Skills\n"}, "Several things")
        out = self.changes("brief")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("-Ask one round of questions.", out.stdout)
        self.assertIn("+Ask two rounds.", out.stdout)
        self.assertNotIn("Two.", out.stdout)
        self.assertNotIn("# Skills", out.stdout)
        self.assertIn(f"commit {head}", out.stdout)
        self.assertIn(f"licence_sha256 {sha256(MIT)}", out.stdout)
        self.assertEqual(self.world.calls(), "")  # the licence is the same: no need to ask GitHub

    def test_nothing_new_and_own_modules_say_so(self):
        out = self.changes("brief")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn(f"Nothing new upstream in the files brief draws on since {self.pin[:7]}", out.stdout)
        out = self.changes("tests-first")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("tests-first is Ludwright's own: it draws on no outside source", out.stdout)
        out = self.changes("no-such-module")
        self.assertEqual(out.returncode, 2)


class BehindTest(unittest.TestCase):
    """A Ludwright whose main has moved on, in two pull requests and a commit, since a game pinned it."""

    def setUp(self):
        self.world = World(self)
        self.lw = self.world.repo(LUDWRIGHT_REPO)
        self.pin = commit(self.lw, {"README.md": "# Ludwright\n"}, "Start")
        self.merge(44, "claude/part6-3-updates", "Part 6.3: Updates", {"tools/upstream.py": "# new\n"})
        self.merge(45, "claude/part6-4-the-scout", "Part 6.4: The scout", {"scout.md": "# Scout\n"})
        self.typo = commit(self.lw, {"README.md": "# Ludwright!\n"}, "Fix a typo in the README")
        self.game = self.world.dir / "moon-garden"
        self.game.mkdir()
        git(self.game, "init", "-q")
        self.pin_at(self.pin)
        git(self.game, "clone", "-q", f"https://github.com/{LUDWRIGHT_REPO}", ".ludwright")
        git(self.game / ".ludwright", "checkout", "-q", self.pin)

    def merge(self, number, branch, title, files):
        git(self.lw, "checkout", "-q", "-b", branch)
        commit(self.lw, files, title)
        git(self.lw, "checkout", "-q", "main")
        git(self.lw, "merge", "-q", "--no-ff", branch, "-m", f"Merge pull request #{number} from hprewa/{branch}\n\n{title}")
        return git(self.lw, "rev-parse", "HEAD")

    def pin_at(self, sha):
        workflows = self.game / ".github" / "workflows"
        workflows.mkdir(parents=True, exist_ok=True)
        (workflows / "ludwright.yml").write_text(
            f"jobs:\n  game:\n    uses: {LUDWRIGHT_REPO}/.github/workflows/game.yml@{sha}\n")

    def behind(self, *args):
        return self.world.run(ROOT / "tools" / "upstream.py", "behind", *args, cwd=self.game,
                              GITHUB_REPOSITORY=GAME_REPO)

    def test_a_game_behind_its_pin_gets_the_issue_until_it_updates(self):
        out = self.behind("--issue")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn(f"Ludwright's main is 3 changes ahead of the commit this game pins, {self.pin[:7]}", out.stdout)
        self.assertIn("Opened #1: Ludwright has updates", out.stdout)
        (issue,) = self.world.issues(GAME_REPO)
        self.assertEqual(issue["title"], "Ludwright has updates")
        lw = f"https://github.com/{LUDWRIGHT_REPO}"
        for text in (f"Part 6.3: Updates ([#44]({lw}/pull/44))", f"Part 6.4: The scout ([#45]({lw}/pull/45))",
                     f"Fix a typo in the README ([{self.typo[:7]}]({lw}/commit/{self.typo}))",
                     f"{lw}/compare/{self.pin}...{self.typo}", 'say "update Ludwright"',
                     "python3 .ludwright/tools/conductor.py update"):
            self.assertIn(text, issue["body"])
        self.assertLess(issue["body"].index("#44"), issue["body"].index("#45"))
        # A week with nothing new: the same issue. Main moves on again: the same issue, updated.
        self.behind("--issue")
        self.assertEqual(len(self.world.issues(GAME_REPO)), 1)
        newest = self.merge(46, "claude/part6-5-art", "Part 6.5: Art sources", {"art.md": "# Art\n"})
        out = self.behind("--issue")
        self.assertIn("Updated #1: Ludwright has updates", out.stdout)
        (issue,) = self.world.issues(GAME_REPO)
        self.assertIn(f"[#46]({lw}/pull/46)", issue["body"])
        # The game pins main's newest commit: up to date, and the issue is closed.
        self.pin_at(newest)
        out = self.behind("--issue")
        self.assertIn(f"Up to date: this game pins Ludwright's newest commit, {newest[:7]}", out.stdout)
        (issue,) = self.world.issues(GAME_REPO)
        self.assertEqual((issue["state"], issue["state_reason"]), ("closed", "completed"))
        self.assertIn(newest[:7], self.world.comments(GAME_REPO, 1)[0])

    def test_without_issue_it_only_says_how_far_behind(self):
        out = self.behind()
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("3 changes ahead", out.stdout)
        self.assertIn("Part 6.4: The scout (#45)", out.stdout)
        self.assertEqual(self.world.calls(), "")

    def test_a_pin_that_isnt_on_main_says_so(self):
        git(self.lw, "checkout", "-q", "-b", "side")
        side = commit(self.lw, {"side.md": "# Side\n"}, "Never merged")
        git(self.lw, "checkout", "-q", "main")
        self.pin_at(side)
        out = self.behind()
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn(f"this game pins {side[:7]}, which isn't on Ludwright's main", out.stdout)

    def test_no_clone_of_ludwright_says_how_to_set_it_up(self):
        shutil.rmtree(self.game / ".ludwright")
        out = self.behind()
        self.assertEqual(out.returncode, 1)
        self.assertIn("no .ludwright/", out.stdout + out.stderr)


class UpdateTest(unittest.TestCase):
    """A game made from the starter, pinned at this Ludwright, before the weekly check existed; then a newer
    Ludwright on main, whose conductor ends its update differently."""

    def setUp(self):
        self.world = World(self)
        self.lw = ludwright_copy(self.world.github / LUDWRIGHT_REPO)
        git(self.lw, "init", "-q")
        self.pin = commit(self.lw, {}, "Ludwright as it is")
        origin = self.world.github / GAME_REPO
        origin.mkdir(parents=True)
        git(origin, "init", "-q", "--bare")
        self.game = self.world.dir / "moon-garden"
        git(self.world.dir, "clone", "-q", f"https://github.com/{GAME_REPO}", str(self.game))
        git(self.game, "clone", "-q", f"https://github.com/{LUDWRIGHT_REPO}", ".ludwright")
        out = self.world.run(self.game / ".ludwright" / "tools" / "onboard.py", "files", "--name", "Moon Garden",
                             "--person", "pixelfox", cwd=self.game)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.workflows = self.game / ".github" / "workflows"
        # Onboarding writes the weekly check, at the same pin as the game's CI.
        self.assertIn(f"{LUDWRIGHT_REPO}/.github/workflows/game.yml@{self.pin}", self.read("ludwright.yml"))
        self.assertIn(f"{LUDWRIGHT_REPO}/.github/workflows/update.yml@{self.pin}", self.read("ludwright-update.yml"))
        # A game onboarded before it existed has ludwright.yml only.
        (self.workflows / "ludwright-update.yml").unlink()
        git(self.game, "add", "-A")
        git(self.game, "commit", "-q", "-m", "Moon Garden's first files")
        git(self.game, "push", "-q", "origin", "HEAD:main")
        git(self.game, "fetch", "-q", "origin")
        conductor = (self.lw / "tools" / "conductor.py").read_text()
        self.assertEqual(conductor.count(NEXT), 1)
        self.newest = commit(self.lw, {"tools/conductor.py": conductor.replace(NEXT, "Next (the newer conductor):")},
                             "A newer conductor")

    def read(self, name):
        return (self.workflows / name).read_text()

    def update(self):
        return self.world.run(self.game / ".ludwright" / "tools" / "conductor.py", "update", cwd=self.game)

    def test_update_moves_both_pins_on_a_branch_of_its_own(self):
        out = self.update()
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        branch = f"claude/update-ludwright-{self.newest[:7]}"
        self.assertEqual(git(self.game, "rev-parse", "--abbrev-ref", "HEAD"), branch)
        self.assertIn(f"{LUDWRIGHT_REPO}/.github/workflows/game.yml@{self.newest}", self.read("ludwright.yml"))
        self.assertNotIn(self.pin, self.read("ludwright.yml"))
        self.assertIn(f"{LUDWRIGHT_REPO}/.github/workflows/update.yml@{self.newest}", self.read("ludwright-update.yml"))
        self.assertEqual(git(self.game / ".ludwright", "rev-parse", "HEAD"), self.newest)
        self.assertEqual(git(self.game, "status", "--porcelain"), "")
        self.assertEqual(git(self.game, "log", "-1", "--format=%s"), f"Update Ludwright to {self.newest[:7]}")
        self.assertEqual(git(self.game, "rev-list", "--count", "origin/main..HEAD"), "1")
        self.assertIn("A newer conductor", git(self.game, "log", "-1", "--format=%b"))
        self.assertIn("- A newer conductor", out.stdout)
        self.assertIn("ludwright-update.yml, new", out.stdout)
        # The newest Ludwright's conductor made the update, not the one the game pinned.
        self.assertIn("Next (the newer conductor):", out.stdout)
        self.assertNotIn(NEXT, out.stdout)
        # Nothing went to GitHub: the branch is pushed, as any step's is, next.
        self.assertEqual(git(self.game, "ls-remote", "--heads", "origin").count("refs/heads/"), 1)

    def test_once_merged_the_game_is_up_to_date(self):
        self.update()
        git(self.game, "push", "-q", "origin", "HEAD:main")
        git(self.game, "checkout", "-q", "main")
        out = self.update()
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn(f"Ludwright is up to date: this game pins {self.newest[:7]}, Ludwright's newest commit",
                      out.stdout)
        self.assertEqual(git(self.game, "rev-parse", "--abbrev-ref", "HEAD"), "main")

    def test_update_needs_a_clean_tree_and_a_clone(self):
        (self.game / "notes.txt").write_text("half done\n")
        out = self.update()
        self.assertEqual(out.returncode, 1)
        self.assertIn("The working tree has changes: commit or drop them before updating Ludwright", out.stderr)
        self.assertEqual(git(self.game / ".ludwright", "rev-parse", "HEAD"), self.pin)
        (self.game / "notes.txt").unlink()
        moved = self.world.dir / "ludwright-elsewhere"
        (self.game / ".ludwright").rename(moved)
        (self.game / ".ludwright").symlink_to(moved)
        out = self.world.run(moved / "tools" / "conductor.py", "update", cwd=self.game)
        self.assertEqual(out.returncode, 1)
        self.assertIn(".ludwright/ is a link", out.stderr)


class WiredTest(unittest.TestCase):
    """The workflows that run these each week, and Dependabot's: read, as GitHub would run them."""

    def read(self, path):
        return (ROOT / path).read_text(encoding="utf-8")

    def test_the_weekly_watch_runs_in_ludwrights_repo(self):
        text = self.read(".github/workflows/upstream.yml")
        for line in ("  schedule:", "  workflow_dispatch:", "  issues: write",
                     "run: python3 tools/upstream.py watch --issues", "GH_TOKEN: ${{ github.token }}"):
            self.assertIn(line, text)

    def test_each_game_checks_weekly_at_its_pin(self):
        starter = self.read("tests/fixtures/starter/.github/workflows/ludwright-update.yml.in")
        for line in ("  schedule:", "  workflow_dispatch:", "uses: {{LUDWRIGHT}}/.github/workflows/update.yml@{{PIN}}",
                     "issues: write"):
            self.assertIn(line, starter)
        called = self.read(".github/workflows/update.yml")
        for line in ("  workflow_call:", "repository: ${{ job.workflow_repository }}", "ref: ${{ job.workflow_sha }}",
                     "fetch-depth: 0", "run: python3 .ludwright/tools/upstream.py behind --issue",
                     "GH_TOKEN: ${{ github.token }}"):
            self.assertIn(line, called)

    def test_dependabot_bumps_the_actions_and_playwright(self):
        text = self.read(".github/dependabot.yml")
        self.assertIn("package-ecosystem: github-actions", text)
        self.assertIn("package-ecosystem: npm", text)
        package = json.loads(self.read("package.json"))
        version = package["dependencies"]["playwright"]
        self.assertRegex(version, r"^\d+\.\d+\.\d+$")  # pinned exactly: Dependabot moves it, nothing else
        lock = json.loads(self.read("package-lock.json"))
        self.assertEqual(lock["packages"]["node_modules/playwright"]["version"], version)
        game = self.read(".github/workflows/game.yml")
        self.assertEqual(game.count("npm ci --prefix .ludwright"), 2)
        self.assertNotRegex(game, r"playwright@\d")  # no second pin that Dependabot can't see


if __name__ == "__main__":
    unittest.main()
