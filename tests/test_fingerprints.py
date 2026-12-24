"""Failure fingerprints (SPEC.md, "Failure fingerprints"; tools/fingerprints.py): each failure Ludwright's
own scripts find becomes a row of values from fixed lists, kept on the machine it was found on and sent
as that run ends.

Here a machine is a home folder of its own, and the endpoint a stand-in on this machine that keeps what
it's sent and answers as the Apps Script does; a port nothing listens on stands in for a blocked
network. The game's runs need Godot 4.8 (GODOT), and the Apps Script's own tests need node.
"""

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import unittest
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from tools import fingerprints
from tools.game import CHOICES, ConfigError, load

ROOT = Path(__file__).resolve().parent.parent
FIXTURE = ROOT / "tests" / "fixtures" / "game_repo"
LISTS = ROOT / "fingerprints"
# The fields SPEC.md's table lists, in its order; the batch ID goes with a request, not in a row.
SPEC_FIELDS = ["schema", "week", "ludwright", "godot", "agent", "stage", "slot", "module", "check", "verdict",
               "code", "engine_error", "attempts", "minutes"]
PATTERNS = {"week": r"^\d{4}-W(0[1-9]|[1-4][0-9]|5[0-3])$", "ludwright": r"^([0-9a-f]{40}|unknown)$",
            "godot": r"^([0-9]+\.[0-9]+|unknown)$"}
SIGNATURE = ("slot", "check", "code", "engine_error")
LINE = re.compile(r'^Ludwright sent (\d+) anonymous failure fingerprints?, to improve its skills \(.*preview.*\)\. '
                  r'To stop it, say "turn off sharing", or set LUDWRIGHT_TELEMETRY=off\.$', re.M)
SWITCHES = ("LUDWRIGHT_TELEMETRY", "DO_NOT_TRACK", "GITHUB_ACTIONS", "LUDWRIGHT_AGENT", "LUDWRIGHT_FINGERPRINTS_ENDPOINT")
AGENT_MARKS = ("CLAUDECODE", "CLAUDE_CODE", "CODEX_", "CURSOR_", "ANTIGRAVITY")

# Planted failures in the fixture game.
NO_CHECK = ("edit", "design.md", "| Holding `move_right` moves the box | `progress.x` rises once it is held |",
            "| Holding `move_right` moves the box |  |")
WRONG_CHECK = ("edit", "tests/game_test.gd", "state.progress.x > 0, 60", "state.progress.x < 0, 60")
PHYSICS = "func _physics_process(delta):\n"


def noise(error, warning):
    return ("edit", "game/main.gd", PHYSICS,
            f'func _ready():\n\tpush_warning("{warning}")\n\tpush_error("{error}")\n\n\n' + PHYSICS)


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.is_file() else []


class Endpoint:
    """A stand-in for the collection endpoint: keeps each request's body, and answers as the Apps Script
    does when it takes a batch."""

    def __init__(self, case):
        bodies = self.bodies = []
        raw = self.raw = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self):
                data = self.rfile.read(int(self.headers["Content-Length"]))
                raw.append(data.decode())
                bodies.append(json.loads(data))
                answer = json.dumps({"ok": True, "stored": len(bodies[-1]["rows"]), "rejected": 0}).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(answer)))
                self.end_headers()
                self.wfile.write(answer)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        case.addCleanup(self.server.server_close)
        case.addCleanup(self.server.shutdown)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/exec"

    def rows(self):
        return [row for body in self.bodies for row in body["rows"]]


def blocked():
    """An address nothing listens on, as a machine with its network blocked sees the endpoint."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    return f"http://127.0.0.1:{port}/exec"


class Machine:
    """A person's machine: a home folder of its own, where Ludwright keeps its rows, and the endpoint's address."""

    def __init__(self, case, url=None):
        self.root = Path(tempfile.mkdtemp(prefix="ludwright-fingerprints-"))
        case.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.home = self.root / "home"
        self.home.mkdir()
        self.local = self.home / ".ludwright-local"
        # Without the switches, and without what tells which agent runs the scripts: these runs set it.
        self.env = {k: v for k, v in os.environ.items() if k not in SWITCHES and not k.startswith(AGENT_MARKS)}
        self.env.update(HOME=str(self.home), LUDWRIGHT_FINGERPRINTS_ENDPOINT=url or blocked())

    def run(self, script, *args, cwd=None, **env):
        """One of Ludwright's scripts, as the agent runs it: from the game repo's own .ludwright/ there is one."""
        cwd = Path(cwd or self.root)
        path = f".ludwright/{script}" if (cwd / ".ludwright").exists() else str(ROOT / script)
        return subprocess.run([sys.executable, path, *args], cwd=cwd, capture_output=True, text=True,
                              env={**self.env, **env})

    def game(self, where, share="on", steps=()):
        """The fixture game repo at `where`, Ludwright in its .ludwright/, its developer choices all at their
        defaults but "share fingerprints", which is `share` (None: a game onboarded before it was a choice)."""
        repo = self.root / where
        shutil.copytree(FIXTURE, repo, ignore=shutil.ignore_patterns(".godot"))
        (repo / ".ludwright").symlink_to(ROOT)
        choices = {name: options[0] for name, (options, _) in CHOICES.items()}
        if share is None:
            del choices[fingerprints.CHOICE]
        else:
            choices[fingerprints.CHOICE] = share
        config = json.loads((repo / "ludwright.json").read_text())
        (repo / "ludwright.json").write_text(json.dumps({**config, "person": "pixelfox", "choices": choices}, indent=2))
        plant(repo, steps)
        return repo

    def waiting(self):
        return [entry["row"] for entry in lines(self.local / "waiting.jsonl")]

    def sent(self):
        return [entry["row"] for entry in lines(self.local / "sent.jsonl")]


def plant(repo, steps):
    for step in steps:
        if step[0] == "edit":
            path = repo / step[1]
            text = path.read_text()
            assert text.count(step[2]) == 1, step
            path.write_text(text.replace(step[2], step[3]))
        elif step[0] == "rename":
            (repo / step[1]).rename(repo / step[2])
        elif step[0] == "config":
            config = json.loads((repo / "ludwright.json").read_text())
            (repo / "ludwright.json").write_text(json.dumps({**config, **step[1]}, indent=2))


def signatures(rows):
    return sorted(tuple(row[field] for field in SIGNATURE) for row in rows)


class ListsTest(unittest.TestCase):
    """The closed schema and the lists it takes its values from."""

    def test_the_schema_is_the_specs_and_closed(self):
        schema = json.loads((LISTS / "schema.json").read_text())
        self.assertEqual(schema["fields"], SPEC_FIELDS)
        # Only these three take a value by pattern, and only these patterns: any other field, or a looser
        # pattern, could carry something that points to a person, and needs a new decision first.
        self.assertEqual(schema["patterns"], PATTERNS)
        self.assertEqual(sorted(schema["values"]), sorted(set(SPEC_FIELDS) - set(PATTERNS)))
        for field, values in schema["values"].items():
            self.assertTrue(values and isinstance(values, list), field)
        self.assertEqual(schema["values"]["agent"], ["claude-code", "codex", "cursor", "antigravity", "other", "unknown"])
        self.assertEqual(schema["values"]["verdict"], ["FAIL", "REPLAN", "BLOCKED", "REJECTED"])
        self.assertEqual(schema["values"]["attempts"], ["1", "2-3", "4-10", "more"])
        self.assertEqual(schema["values"]["minutes"], ["under 10", "10-30", "30-120", "more"])
        self.assertEqual(schema["values"]["stage"], list(range(8)))
        self.assertEqual(schema["batch"], {"pattern": "^[0-9a-f]{32}$", "rows": 50})

    def test_the_schema_is_made_from_the_lists(self):
        self.assertEqual(json.loads((LISTS / "schema.json").read_text()), fingerprints.schema(),
                         "python3 tools/fingerprints.py schema writes it again")

    def test_the_codes_and_the_catalogue_are_well_formed(self):
        codes = json.loads((LISTS / "codes.json").read_text())["codes"]
        names = [c["code"] for c in codes]
        self.assertEqual(len(names), len(set(names)))
        for c in codes:
            with self.subTest(c["code"]):
                self.assertRegex(c["code"], r"^[A-Z][A-Z0-9_]+$")
                self.assertRegex(c["check"], r"^[a-z][a-z-]*\.[a-z][a-z-]*$")
                self.assertIn(c["verdict"], ("FAIL", "REPLAN", "BLOCKED", "REJECTED"))
                if c["match"] is not None:
                    re.compile(c["match"])
        for area in fingerprints.AREAS:
            fallback = next(c for c in codes if c["code"] == fingerprints.other(area))
            self.assertEqual((fallback["check"], fallback["match"]), (f"{area}.other", None))
        rejections = [c for c in codes if c["verdict"] == "REJECTED"]
        self.assertTrue(rejections)
        for c in rejections:
            self.assertEqual((c["check"], c["match"], c["code"]), ("gate.review", None, "REJECT_" + c["key"].upper().replace("-", "_")))
            self.assertTrue(c["label"])
        types = [m["type"] for m in json.loads((LISTS / "godot.json").read_text())["messages"]]
        self.assertEqual(len(types), len(set(types)))
        self.assertNotIn("NONE", types)
        self.assertNotIn("OTHER", types)

    def test_a_repos_stage_is_what_its_files_show(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            self.assertEqual(fingerprints.slot_of(repo), "onboarding")
            (repo / "design.md").write_text("# Design\n")
            self.assertEqual(fingerprints.slot_of(repo), "brief")
            (repo / "style-guide.md").write_text("# Style guide\n")
            self.assertEqual(fingerprints.slot_of(repo), "style-guide")
            (repo / "ludwright.json").write_text(json.dumps({"pending": []}))
            self.assertEqual(fingerprints.slot_of(repo), "tests-first")

    def test_every_slot_has_its_stage(self):
        from tools.modules import SLOTS
        from tools.stages import STAGES

        self.assertEqual(list(fingerprints.STAGE_OF), list(SLOTS))
        self.assertEqual(fingerprints.STAGE_OF["onboarding"], 0)
        for name, stage in STAGES.items():
            self.assertEqual(fingerprints.STAGE_OF[name], stage["number"])


class ClassifyTest(unittest.TestCase):
    """Each failure's code, from its message, and Godot's own message's type."""

    def test_a_message_no_code_matches_is_its_areas_other(self):
        for area in fingerprints.AREAS:
            self.assertEqual(fingerprints.classify("something no check has ever said", area), fingerprints.other(area))

    def test_ludwright_json_s_errors_each_have_a_code(self):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        good = json.loads((FIXTURE / "ludwright.json").read_text())
        broken = {
            "CONFIG_MISSING": None,
            "CONFIG_NOT_JSON": "{",
            "CONFIG_NOT_OBJECT": "[]",
            "CONFIG_UNKNOWN_FIELD": {**good, "colour": "red"},
            "CONFIG_NO_GAME": {k: v for k, v in good.items() if k != "game"},
            "CONFIG_NO_PROJECT": {**good, "game": "tests"},
            "CONFIG_PATH": {**good, "game": "../elsewhere"},
            "CONFIG_NO_TEST_LIST": {k: v for k, v in good.items() if k != "tests"},
            "CONFIG_TEST_SUFFIX": {**good, "tests": ["tests/game_web.js"]},
            "CONFIG_TEST_NOT_FOUND": {**good, "tests": ["tests/gone_test.gd"]},
            "CONFIG_TEST_BOTH": {**good, "pending": ["tests/game_test.gd"]},
            "CONFIG_NO_TESTS": {**good, "tests": [], "pending": []},
            "CONFIG_ITCH": {**good, "itch": "somewhere"},
            "CONFIG_PERSON": {**good, "person": "Ada Lovelace"},
            "CONFIG_CHOICES_SHAPE": {**good, "choices": ["2D"]},
            "CONFIG_CHOICE_UNKNOWN": {**good, "choices": {"colour": "red"}},
            "CONFIG_CHOICE_MISSING": {**good, "choices": {"dimension": "2D"}},
            "CONFIG_CHOICE_INVALID": {**good, "choices": {**{n: o[0] for n, (o, _) in CHOICES.items()}, "dimension": "4D"}},
            "CONFIG_CHOICE_NOT_YET": {**good, "choices": {**{n: o[0] for n, (o, _) in CHOICES.items()}, "dimension": "3D"}},
            "CONFIG_MODULES_SHAPE": {**good, "modules": ["brief"]},
            "CONFIG_MODULE_SLOT": {**good, "modules": {"art": "brief"}},
            "CONFIG_MODULE_MISSING": {**good, "modules": {"brief": "nothing-like-it"}},
            "CONFIG_MODULE_WRONG_SLOT": {**good, "modules": {"brief": "feature-loop"}},
        }
        for code, config in broken.items():
            with self.subTest(code):
                repo = root / code
                shutil.copytree(FIXTURE, repo, ignore=shutil.ignore_patterns(".godot"))
                if config is None:
                    (repo / "ludwright.json").unlink()
                else:
                    (repo / "ludwright.json").write_text(config if isinstance(config, str) else json.dumps(config))
                with self.assertRaises(ConfigError) as e:
                    load(repo)
                self.assertEqual(fingerprints.classify(str(e.exception), "config"), code, str(e.exception))

    def test_the_runners_verdicts_each_have_a_code(self):
        # As the runner gives them (runner/run.py: find_godot, run_test and judge).
        for (verdict, reason), code in {
            ("BLOCKED", "Godot not found ('godot'). Run tools/get_godot.sh, then set GODOT to the binary it prints, "
                        "or pass --godot."): "GODOT_MISSING",
            ("BLOCKED", "Godot did not start: [Errno 8] Exec format error"): "GODOT_WONT_START",
            ("BLOCKED", "Godot --version exited 1"): "GODOT_WONT_START",
            ("BLOCKED", "test script not found: /home/ada/games/x/tests/a_test.gd"): "TEST_FILE_MISSING",
            ("BLOCKED", "no project.godot in /home/ada/games/x/game"): "PROJECT_MISSING",
            ("BLOCKED", "Invalid project path specified: \"/home/ada\", aborting."): "PROJECT_INVALID",
            ("REPLAN", "the test script did not load: Failed to load script \"res://../tests/a_test.gd\""): "TEST_NOT_LOADED",
            ("REPLAN", "the plan presses a control the game doesn't have"): "TEST_SAYS_REPLAN",
            ("FAIL", "READY not reached within 120 frames"): "CHECKPOINT_FAILED",
            ("FAIL", "the game crashed"): "GAME_CRASHED",
            ("FAIL", "still running after 60 s"): "GAME_TIMEOUT",
            ("FAIL", "exit code 1"): "GAME_EXIT_CODE",
        }.items():
            with self.subTest(code):
                self.assertEqual(fingerprints.classify(f"{verdict}: {reason}", "runner"), code)

    def test_the_scripts_own_messages_each_have_a_code(self):
        # The messages tools/onboard.py and tools/conductor.py stop with, and onboarding's check's items.
        for area, message, code in [
            ("onboarding", "gh, GitHub's CLI, isn't installed: install it (https://cli.github.com), then run this "
                           "again", "GH_MISSING"),
            ("onboarding", "gh isn't signed in to GitHub: hand it off, as the onboarding skill's handoffs.md says "
                           "(\"Sign the agent in to GitHub\")", "GH_SIGNED_OUT"),
            ("onboarding", "GitHub didn't make the repo pixelfox/moon-garden (HTTP 403): hand it off",
             "REPO_NOT_MADE"),
            ("onboarding", "This repo has no origin: clone the game's repo from GitHub, and run this in the "
                           "clone's root.", "ONBOARD_NO_ORIGIN"),
            ("onboarding", "Run this from the root of the game's repo, /home/ada/games/moon-garden.", "ONBOARD_NOT_ROOT"),
            ("onboarding", "not a GitHub repo URL: '/home/ada/elsewhere'", "ORIGIN_NOT_GITHUB"),
            ("onboarding", "--name is the game's name, on one line, as players will see it, without \" or \\: like "
                           "\"Moon Garden\", not 'x\"'", "ONBOARD_NAME"),
            ("onboarding", "--choice takes NAME=OPTION, like guidance=brief, not 'brief'", "ONBOARD_CHOICE_FORM"),
            ("onboarding", "This repo already has README.md: onboard.py files starts a new game repo",
             "ONBOARD_FILES_THERE"),
            ("onboarding", "Ludwright in /home/ada/.ludwright must be a clone of its GitHub repo, and git says: x",
             "ONBOARD_NO_LUDWRIGHT"),
            ("onboarding", "Couldn't start the gh-pages branch: rejected", "PAGES_BRANCH_FAILED"),
            ("onboarding", "GitHub didn't let this agent turn Pages on (HTTP 403)", "PAGES_NOT_ALLOWED"),
            ("onboarding", "GitHub Pages is on, but from main /docs, not gh-pages /", "PAGES_WRONG_SOURCE"),
            ("onboarding", "missing: pages: GitHub Pages is off: python3 .ludwright/tools/onboard.py pages turns it on",
             "ONBOARD_PAGES"),
            ("onboarding", "missing: secret: the BUTLER_API_KEY secret isn't stored", "ONBOARD_SECRET"),
            ("conductor", "The working tree has changes: commit or drop them first.", "TREE_DIRTY"),
            ("conductor", "No open step of ours on main: see `next`. Is the pull request that adds it merged?",
             "NO_STEP_ON_MAIN"),
            ("conductor", "No open step of ours: see `next`.", "NO_OPEN_STEP"),
            ("conductor", "No step 9.9 in PROGRESS.md.", "NO_SUCH_STEP"),
            ("conductor", "No run on main yet.", "PROD_NO_RUN"),
            ("conductor", "Prod does not serve main's commit.", "PROD_NOT_SERVING"),
            ("conductor", "gh api repos/pixelfox/moon-garden/pulls failed:\nHTTP 404", "GH_FAILED"),
            ("conductor", "git fetch -q origin main failed:\nfatal: unable to access", "GIT_FAILED"),
            ("conductor", "not a GitHub repo URL: 'x'", "ORIGIN_NOT_GITHUB"),
        ]:
            with self.subTest(code):
                self.assertEqual(fingerprints.classify(message, area), code)

    def test_godots_messages_each_have_their_type(self):
        # Godot 4.8's own lines, as a headless run prints them, with the "at:" line under each.
        for (line, at), kind in {
            ("SCRIPT ERROR: Parse Error: Expected end of statement after expression.", "   at: GDScript::reload (res://main.gd:7)"): "PARSE_ERROR",
            ('ERROR: Failed to load script "res://main.gd" with error "Parse error".', "   at: load (modules/gdscript/gdscript.cpp:3041)"): "SCRIPT_LOAD_FAILED",
            ("SCRIPT ERROR: Invalid call. Nonexistent function 'call_me' in base 'Nil'.", "          at: _ready (res://main.gd:5)"): "NULL_CALL",
            ("SCRIPT ERROR: Invalid call. Nonexistent function 'call_me' in base 'previously freed'.", "          at: _ready (res://main.gd:5)"): "FREED_INSTANCE",
            ("SCRIPT ERROR: Invalid call. Nonexistent function 'call_me' in base 'Node2D (main.gd)'.", "          at: _ready (res://main.gd:5)"): "NONEXISTENT_FUNCTION",
            ('ERROR: Node not found: "AdaLovelace" (relative to "/root/Main").', "   at: get_node (scene/main/node.cpp:1792)"): "NODE_NOT_FOUND",
            ("SCRIPT ERROR: Out of bounds get index '5' (on base: 'Array')", "          at: _ready (res://main.gd:5)"): "OUT_OF_BOUNDS",
            ("ERROR: Resource file not found: res://ada.png (expected type: unknown)", "   at: _load (core/io/resource_loader.cpp:345)"): "RESOURCE_NOT_FOUND",
            ("ERROR: Cannot open file 'res://ada.tscn'.", "   at: load (scene/resources/resource_format_text.cpp:1500)"): "FILE_NOT_OPENED",
            ("ERROR: Failed loading resource: res://ada.tscn.", "   at: _load (core/io/resource_loader.cpp:353)"): "RESOURCE_LOAD_FAILED",
            ("SCRIPT ERROR: Attempt to call function 'instantiate' in base 'null instance' on a null instance.", "          at: _ready (res://main.gd:5)"): "NULL_INSTANCE",
            ("SCRIPT ERROR: Trying to assign value of type 'String' to a variable of type 'int'.", "          at: _ready (res://main.gd:5)"): "TYPE_MISMATCH",
            ("SCRIPT ERROR: Invalid operands 'int' and 'String' in operator '+'.", "          at: _ready (res://main.gd:5)"): "INVALID_OPERANDS",
            ('ERROR: The InputMap action "jump" doesn\'t exist.', "   at: is_action_pressed (core/input/input.cpp:320)"): "INPUT_ACTION_MISSING",
            ("SCRIPT ERROR: Division by zero error in operator '/'.", "          at: _ready (res://main.gd:5)"): "DIVISION_BY_ZERO",
            ("SCRIPT ERROR: Stack overflow. Check for infinite recursion in your script.", "          at: f (res://main.gd:5)"): "STACK_OVERFLOW",
            ("WARNING: 1 ObjectDB instance was leaked at exit (run with `--verbose` for details).", "   at: cleanup (core/object/object.cpp:2513)"): "OBJECTDB_LEAK",
            ("ERROR: Can't add child '@Node@2' to 'Main', already has a parent 'Main'.", "   at: add_child (scene/main/node.cpp:1650)"): "CHILD_HAS_PARENT",
            ("SCRIPT ERROR: Invalid assignment of property or key 'x' with value of type 'int' on a base object of type 'int'.", "          at: _ready (res://main.gd:5)"): "INVALID_ASSIGNMENT",
            ("SCRIPT ERROR: Invalid access to property or key 'missing' on a base object of type 'Dictionary'.", "          at: _ready (res://main.gd:5)"): "INVALID_ACCESS",
            ('ERROR: Parameter "data.tree" is null.', "   at: get_tree (scene/main/node.h:500)"): "NULL_PARAMETER",
            ("SCRIPT ERROR: Assertion failed: boom", "          at: _ready (res://main.gd:5)"): "ASSERTION_FAILED",
            ("ERROR: Signal 'tree_exiting' is already connected to given callable 'Node2D::f' in that object.", "   at: connect (core/object/object.cpp:1450)"): "SIGNAL_ALREADY_CONNECTED",
            ("SCRIPT ERROR: Invalid cast: can't convert a non-object value to an object type.", "          at: _ready (res://main.gd:5)"): "INVALID_CAST",
            ('ERROR: Condition "child->data.parent != this" is true.', "   at: remove_child (scene/main/node.cpp:1700)"): "CONDITION_FAILED",
            ("ERROR: Unable to start the timer because it's not inside the scene tree. Either add it or set autostart to true.", "   at: start (scene/main/timer.cpp:110)"): "NOT_IN_TREE",
            ("WARNING: Ada's own warning", "   at: push_warning (core/variant/variant_utility.cpp:1034)"): "USER_WARNING",
            ("ERROR: Node not found: Ada said so", "   at: push_error (core/variant/variant_utility.cpp:1024)"): "USER_ERROR",
            ("ERROR: Ada's crash", "   at: crash (core/core_bind.cpp:520)"): "USER_CRASH",
            ("[boot] Godot crashed (signal 11)", ""): "ENGINE_CRASH",
            ("[boot] still running after 60 s", ""): "BOOT_TIMEOUT",
            ("[boot] Godot exited with code 1", ""): "BOOT_EXIT_CODE",
        }.items():
            with self.subTest(kind):
                self.assertEqual(fingerprints.godot_type(line, at), kind)

    def test_a_line_not_in_the_catalogue_is_other(self):
        self.assertEqual(fingerprints.godot_type("ERROR: Ada's brand new trouble, which no catalogue has.",
                                                 "   at: something (core/somewhere.cpp:1)"), "OTHER")


class RowsTest(unittest.TestCase):
    """Rows as the scripts make them, on a machine, and where they go."""

    def setUp(self):
        self.endpoint = Endpoint(self)
        self.machine = Machine(self, self.endpoint.url)

    def assertValid(self, rows):
        self.assertTrue(rows)
        for row in rows:
            self.assertEqual(list(row), SPEC_FIELDS)
            self.assertEqual(fingerprints.validate(row), [], row)

    def test_a_failing_local_test_gives_a_row_sent_as_that_run_ends(self):
        repo = self.machine.game("moon-garden", steps=[WRONG_CHECK])
        out = self.machine.run("tools/game.py", "test", cwd=repo)
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertEqual(len(self.endpoint.bodies), 1)
        (row,) = self.endpoint.rows()
        self.assertValid([row])
        self.assertEqual({k: row[k] for k in ("stage", "slot", "module", "check", "verdict", "code", "engine_error",
                                              "attempts", "minutes", "agent")},
                         {"stage": 4, "slot": "feature-loop", "module": "feature-loop", "check": "runner.test",
                          "verdict": "FAIL", "code": "CHECKPOINT_FAILED", "engine_error": "NONE", "attempts": "1",
                          "minutes": "under 10", "agent": "unknown"})
        self.assertRegex(row["godot"], r"^4\.\d+$")
        self.assertEqual(self.machine.waiting(), [])
        self.assertEqual(self.machine.sent(), [row])
        self.assertEqual(LINE.findall(out.stderr), ["1"], out.stderr)
        # The same failure again: a second attempt at it, and the agent that ran it named. Another
        # command passing in between doesn't end the streak; the same command passing does.
        self.assertEqual(self.machine.run("tools/game.py", "check", cwd=repo).returncode, 0)
        out = self.machine.run("tools/game.py", "test", cwd=repo, CLAUDECODE="1")
        self.assertEqual((self.endpoint.rows()[-1]["attempts"], self.endpoint.rows()[-1]["agent"]), ("2-3", "claude-code"))
        out = self.machine.run("tools/game.py", "test", cwd=repo, LUDWRIGHT_AGENT="some-new-agent")
        self.assertEqual((self.endpoint.rows()[-1]["agent"], self.endpoint.rows()[-1]["attempts"]), ("other", "2-3"))
        plant(repo, [WRONG_CHECK[:2] + WRONG_CHECK[:1:-1]])
        self.assertEqual(self.machine.run("tools/game.py", "test", cwd=repo).returncode, 0)
        plant(repo, [WRONG_CHECK])
        self.machine.run("tools/game.py", "test", cwd=repo)
        self.assertEqual(self.endpoint.rows()[-1]["attempts"], "1")

    def test_one_run_that_finds_a_failure_twice_sends_both_as_one_attempt(self):
        repo = self.machine.game("moon-garden", steps=[WRONG_CHECK])
        shutil.copy(repo / "tests" / "game_test.gd", repo / "tests" / "other_test.gd")
        plant(repo, [("config", {"tests": ["tests/game_test.gd", "tests/other_test.gd"]})])
        for attempts in ("1", "2-3"):
            out = self.machine.run("tools/game.py", "test", cwd=repo)
            self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
            self.assertEqual([(r["code"], r["attempts"]) for r in self.endpoint.bodies[-1]["rows"]],
                             [("CHECKPOINT_FAILED", attempts)] * 2)

    def test_a_run_with_nothing_to_send_sends_nothing_and_says_nothing(self):
        repo = self.machine.game("moon-garden")
        out = self.machine.run("tools/game.py", "test", cwd=repo)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual((self.endpoint.bodies, out.stderr), ([], ""))

    def test_the_same_failure_in_two_games_has_the_same_signature(self):
        rows = []
        for where, name, error, warning, test in [
                ("ada/moon-garden", "Moon Garden", "Ada's planted error", "Ada's planted warning", "game"),
                ("grace hopper/games/star farm", "Star Farm", "the boat sank, Grace", "low tide, Grace", "farm")]:
            endpoint = Endpoint(self)
            machine = Machine(self, endpoint.url)
            repo = machine.game(where, steps=[noise(error, warning), WRONG_CHECK,
                                              ("edit", "game/project.godot", 'config/name="', f'config/name="{name} ')])
            if test != "game":
                plant(repo, [("rename", "tests/game_test.gd", f"tests/{test}_test.gd"),
                             ("rename", "tests/game_web.js", f"tests/{test}_web.js"),
                             ("config", {"tests": [f"tests/{test}_test.gd"], "web_tests": [f"tests/{test}_web.js"]})])
            for args in [("tools/stages.py", "walking-skeleton"), ("tools/game.py", "test")]:
                out = machine.run(*args, cwd=repo)
                self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
            self.assertValid(endpoint.rows())
            rows.append(signatures(endpoint.rows()))
        self.assertEqual(rows[0], rows[1])
        self.assertIn(("walking-skeleton", "walking-skeleton.clean-boot", "BOOT_ERROR", "USER_ERROR"), rows[0])
        self.assertIn(("walking-skeleton", "walking-skeleton.clean-boot", "BOOT_WARNING", "USER_WARNING"), rows[0])
        # A test's run: the first error its log has, here the planted one.
        self.assertIn(("feature-loop", "runner.test", "CHECKPOINT_FAILED", "USER_ERROR"), rows[0])
        self.assertIn(("walking-skeleton", "walking-skeleton.tests", "SKELETON_TEST_FAILS", "NONE"), rows[0])

    def test_no_personal_data_gets_into_a_row(self):
        # Planted where failures quote them: a path with a person's name, a node and a file named after
        # a person, an email address, a token and a line of dialogue.
        secret = "ghp_" + "Zq7" * 12
        dialogue = "Hello Ada, welcome home!"
        repo = self.machine.game(
            "Ada Lovelace/games/moon-garden",
            steps=[("edit", "game/main.gd", PHYSICS,
                    f'func _ready():\n\tget_node("AdaLovelace")\n\tpush_error("ada.lovelace@example.com {secret}")\n'
                    f'\tpush_warning("{dialogue}")\n\n\n' + PHYSICS),
                   ("rename", "tests/game_test.gd", "tests/ada_lovelace_test.gd"),
                   ("rename", "tests/game_web.js", "tests/ada_lovelace_web.js"),
                   ("config", {"tests": ["tests/ada_lovelace_test.gd"], "web_tests": ["tests/ada_lovelace_web.js"]})])
        plant(repo, [("edit", "tests/ada_lovelace_test.gd", "state.progress.x > 0, 60", "state.progress.x < 0, 60")])
        for args in [("tools/stages.py", "walking-skeleton"), ("tools/game.py", "test")]:
            out = self.machine.run(*args, cwd=repo, GITHUB_ACTIONS="true", GITHUB_TOKEN=secret)
            self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
            if args[0] == "tools/stages.py":
                self.assertIn('Node not found: "AdaLovelace"', out.stdout)  # the run's own output says it all
        plant(repo, [("edit", "design.md", "| Holding `move_right` moves the box | `progress.x` rises once it is held |",
                      f"| Holding `move_right` moves the box | {dialogue} Mail ada.lovelace@example.com, {secret} |")])
        out = self.machine.run("tools/stages.py", "brief", cwd=repo, GITHUB_ACTIONS="true")
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        rows = self.endpoint.rows()
        self.assertValid(rows)
        self.assertIn("NODE_NOT_FOUND", [row["engine_error"] for row in rows])
        self.assertIn("BRIEF_CHECK_NO_VALUE", [row["code"] for row in rows])
        everything = "\n".join(self.endpoint.raw + [p.read_text() for p in self.machine.local.rglob("*") if p.is_file()]
                               + [(repo / "results" / "fingerprints.jsonl").read_text()])
        # A batch ID is random hex, which spells "ada" in about one run in 45: it holds nothing of the game's.
        everything = re.sub(r'"batch": "[0-9a-f]{32}"', '"batch": ""', everything)
        for planted in ("ada", "lovelace", "@", "example.com", secret, "ghp_", "welcome", "moon", "garden", "games",
                        str(self.machine.root)):
            self.assertNotIn(planted.lower(), everything.lower(), planted)

    def test_a_log_line_not_in_the_catalogue_is_other_with_no_text(self):
        repo = self.machine.game("moon-garden", steps=[
            ("edit", "game/main.gd", PHYSICS, 'func _ready():\n\tEngine.get_singleton("AdaUnheardOf")\n\n\n' + PHYSICS)])
        out = self.machine.run("tools/stages.py", "walking-skeleton", cwd=repo)
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("AdaUnheardOf", out.stdout)
        (row,) = self.endpoint.rows()
        self.assertEqual((row["code"], row["engine_error"]), ("BOOT_ERROR", "OTHER"))
        self.assertNotIn("AdaUnheardOf", self.endpoint.raw[0])
        self.assertNotIn("singleton", self.endpoint.raw[0].lower())

    def test_a_failing_onboarding_check_with_no_repo_yet_is_sent_once_the_choices_are_on_disk(self):
        # gh signed out, on a machine with no game repo yet: the first check onboarding runs.
        gh = self.machine.root / "bin" / "gh"
        gh.parent.mkdir()
        gh.write_text("#!/bin/sh\necho 'To get started with GitHub CLI, please run:  gh auth login' >&2\nexit 4\n")
        gh.chmod(0o755)
        path = f"{gh.parent}{os.pathsep}{os.environ['PATH']}"
        out = self.machine.run("tools/onboard.py", "github", PATH=path)
        self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertIn("gh isn't signed in", out.stderr)
        # Nothing is recorded or sent before onboarding's choices are on disk.
        self.assertEqual((self.endpoint.bodies, self.machine.waiting()), ([], []))
        out = self.machine.run("tools/onboard.py", "choices")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(json.loads((self.machine.local / "choices.json").read_text())[fingerprints.CHOICE], "on")
        out = self.machine.run("tools/onboard.py", "github", PATH=path)
        self.assertEqual(out.returncode, 1)
        (row,) = self.endpoint.rows()
        self.assertEqual({k: row[k] for k in ("stage", "slot", "module", "check", "verdict", "code", "engine_error")},
                         {"stage": 0, "slot": "onboarding", "module": "onboarding", "check": "onboarding.github",
                          "verdict": "BLOCKED", "code": "GH_SIGNED_OUT", "engine_error": "NONE"})
        self.assertEqual(LINE.findall(out.stderr), ["1"])
        # Said at the card, "turn off sharing" holds from the first check.
        machine = Machine(self, self.endpoint.url)
        out = machine.run("tools/onboard.py", "choices", "--choice", f"{fingerprints.CHOICE}=off")
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        machine.run("tools/onboard.py", "github", PATH=path)
        self.assertEqual((len(self.endpoint.bodies), machine.waiting()), (1, []))

    def test_rows_wait_offline_go_with_the_next_run_and_are_deleted_after_30_days(self):
        offline = Machine(self, blocked())
        repo = offline.game("moon-garden", steps=[WRONG_CHECK])
        with_network = self.machine.run("tools/game.py", "test", cwd=self.machine.game("moon-garden", steps=[WRONG_CHECK]))
        out = offline.run("tools/game.py", "test", cwd=repo)
        # The step fails as it would have with the network, and says nothing of the rows.
        self.assertEqual((out.returncode, out.stdout), (with_network.returncode, with_network.stdout))
        self.assertNotIn("fingerprint", out.stderr)
        self.assertEqual(len(offline.waiting()), 1)
        # A row recorded 31 days ago, still waiting: deleted, never sent.
        old = {"recorded": (datetime.now(timezone.utc) - timedelta(days=31)).strftime("%Y-%m-%d"),
               "row": {**offline.waiting()[0], "code": "GAME_TIMEOUT"}}
        store = offline.local / "waiting.jsonl"
        store.write_text(json.dumps(old) + "\n" + store.read_text())
        # The network is back: the next run, passing, sends what waited.
        before = len(self.endpoint.bodies)
        plant(repo, [("edit", "tests/game_test.gd", "state.progress.x < 0, 60", "state.progress.x > 0, 60")])
        offline.env["LUDWRIGHT_FINGERPRINTS_ENDPOINT"] = self.endpoint.url
        out = offline.run("tools/game.py", "test", cwd=repo)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(len(self.endpoint.bodies), before + 1)
        self.assertEqual([row["code"] for row in self.endpoint.bodies[-1]["rows"]], ["CHECKPOINT_FAILED"])
        self.assertEqual(LINE.findall(out.stderr), ["1"])
        self.assertEqual(offline.waiting(), [])

    def test_a_send_carries_at_most_50_rows(self):
        repo = self.machine.game("moon-garden")
        self.machine.local.mkdir()
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        sample = {"schema": 1, "week": "2026-W52", "ludwright": "unknown", "godot": "4.8", "agent": "unknown",
                  "stage": 4, "slot": "feature-loop", "module": "feature-loop", "check": "runner.test",
                  "verdict": "FAIL", "code": "GAME_TIMEOUT", "engine_error": "NONE", "attempts": "1",
                  "minutes": "under 10"}
        (self.machine.local / "waiting.jsonl").write_text("".join(json.dumps({"recorded": today, "row": sample}) + "\n"
                                                                  for _ in range(60)))
        out = self.machine.run("tools/game.py", "check", cwd=repo)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual([len(body["rows"]) for body in self.endpoint.bodies], [50])
        self.assertEqual(len(self.machine.waiting()), 10)
        self.assertEqual(LINE.findall(out.stderr), ["50"])

    def test_each_switch_stops_recording_and_sending_and_deletes_the_rows_waiting(self):
        switches = {
            "the choice, off": ({}, lambda machine, repo: machine.run("tools/fingerprints.py", "off", cwd=repo)),
            "LUDWRIGHT_TELEMETRY=off": ({"LUDWRIGHT_TELEMETRY": "off"}, None),
            "DO_NOT_TRACK=1": ({"DO_NOT_TRACK": "1"}, None),
        }
        for label, (env, switch) in switches.items():
            for ci in (False, True):
                with self.subTest(label, ci=ci):
                    machine = Machine(self, blocked())
                    repo = machine.game("moon-garden", steps=[WRONG_CHECK])
                    machine.run("tools/game.py", "test", cwd=repo)
                    self.assertEqual(len(machine.waiting()), 1)
                    machine.env["LUDWRIGHT_FINGERPRINTS_ENDPOINT"] = self.endpoint.url
                    if switch:
                        out = switch(machine, repo)
                        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
                        self.assertEqual(json.loads((repo / "ludwright.json").read_text())["choices"][fingerprints.CHOICE], "off")
                    before = len(self.endpoint.bodies)
                    extra = {"GITHUB_ACTIONS": "true"} if ci else {}
                    out = machine.run("tools/game.py", "test", cwd=repo, **env, **extra)
                    self.assertEqual(out.returncode, 1)
                    self.assertEqual(len(self.endpoint.bodies), before)
                    self.assertEqual(machine.waiting(), [])
                    self.assertFalse((repo / "results" / "fingerprints.jsonl").exists())
                    self.assertNotIn("fingerprint", out.stderr)
        # Switched back on, it shares again.
        machine = Machine(self, self.endpoint.url)
        repo = machine.game("moon-garden", share="off", steps=[WRONG_CHECK])
        machine.run("tools/game.py", "test", cwd=repo)
        self.assertEqual(machine.sent(), [])
        machine.run("tools/fingerprints.py", "on", cwd=repo)
        machine.run("tools/game.py", "test", cwd=repo)
        self.assertEqual(len(machine.sent()), 1)

    def test_a_game_with_no_share_choice_shares_nothing(self):
        # Games onboarded before the choice was there, Ludwright's own fixtures, and its own repo.
        for repo in (self.machine.game("old-game", share=None, steps=[WRONG_CHECK]),
                     self.machine.game("no-choices", steps=[WRONG_CHECK, ("config", {"choices": None})])):
            out = self.machine.run("tools/game.py", "test", cwd=repo)
            self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        self.assertEqual((self.endpoint.bodies, self.machine.waiting()), ([], []))

    def test_preview_shows_the_rows_waiting_and_those_sent(self):
        offline = Machine(self, blocked())
        repo = offline.game("moon-garden", steps=[WRONG_CHECK])
        offline.run("tools/game.py", "test", cwd=repo)
        out = offline.run("tools/fingerprints.py", "preview", cwd=repo)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn('Sharing is on: "share fingerprints" is on in ludwright.json.', out.stdout)
        self.assertIn("Waiting to go (1), each exactly as it would be sent:", out.stdout)
        self.assertIn(json.dumps(offline.waiting()[0]), out.stdout)
        self.assertIn("Sent from this machine in the last 30 days (0).", out.stdout)
        offline.env["LUDWRIGHT_FINGERPRINTS_ENDPOINT"] = self.endpoint.url
        offline.run("tools/game.py", "check", cwd=repo)
        out = offline.run("tools/fingerprints.py", "preview", cwd=repo, DO_NOT_TRACK="1")
        self.assertIn("Sharing is off: DO_NOT_TRACK is set.", out.stdout)
        self.assertIn("Waiting to go (0).", out.stdout)
        self.assertIn("Sent from this machine in the last 30 days (1):", out.stdout)

    def test_a_turned_down_build_is_a_rejected_row(self):
        repo = self.machine.game("moon-garden")
        out = self.machine.run("tools/conductor.py", "reject", "controls", cwd=repo)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("The controls feel wrong", out.stdout)
        (row,) = self.endpoint.rows()
        self.assertEqual((row["verdict"], row["code"], row["check"], row["engine_error"], row["slot"]),
                         ("REJECTED", "REJECT_CONTROLS", "gate.review", "NONE", "feature-loop"))
        out = self.machine.run("tools/conductor.py", "reject", "boring", cwd=repo)
        self.assertEqual(out.returncode, 2)
        self.assertIn("controls", out.stderr)

    def test_ci_keeps_its_rows_with_the_run_and_no_batch_id_is_kept_anywhere(self):
        repo = self.machine.game("moon-garden", steps=[WRONG_CHECK])
        subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
        for args in [("tools/game.py", "test"), ("tools/stages.py", "ci")]:
            out = self.machine.run(*args, cwd=repo, GITHUB_ACTIONS="true")
            self.assertEqual(out.returncode, 1, out.stdout + out.stderr)
        kept = lines(repo / "results" / "fingerprints.jsonl")
        self.assertEqual(kept, self.endpoint.rows())
        site = self.machine.root / "site"
        out = subprocess.run([sys.executable, ".ludwright/tools/record_run.py", str(site), "--run-id", "77",
                              "--attempt", "1", "--repo", "pixelfox/moon-garden", "--branch", "main",
                              "--commit", "a" * 40, "--ludwright", f"hprewa/ludwright@{'b' * 40}",
                              "--jobs", "tests=failure,web=skipped,dev=skipped"],
                             cwd=repo, capture_output=True, text=True, env=self.machine.env)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertEqual(json.loads((site / "runs" / "77" / "run.json").read_text())["fingerprints"], kept)
        batches = [body["batch"] for body in self.endpoint.bodies]
        self.assertEqual(len(batches), 2)
        for batch in batches:
            self.assertRegex(batch, r"^[0-9a-f]{32}$")
            for folder in (repo, site, self.machine.home):
                for path in folder.rglob("*"):
                    if path.is_file() and ".ludwright" not in path.relative_to(folder).parts:
                        self.assertNotIn(batch, path.read_text(errors="replace"), path)
        for path in ROOT.rglob("*"):
            if path.is_file() and ".git" not in path.parts and path.stat().st_size < 1_000_000:
                self.assertNotIn(batches[0], path.read_text(errors="replace"), path)


class CollectionScriptTest(unittest.TestCase):
    """fingerprints/collect.gs, the Apps Script behind the endpoint, run in node with stand-ins for the
    services Apps Script gives it (tests/collect_gs_test.js)."""

    def test_the_script_takes_only_schema_valid_rows(self):
        out = subprocess.run(["node", str(ROOT / "tests" / "collect_gs_test.js")], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
        self.assertIn("collect.gs: all cases pass", out.stdout)


class DeclaredTest(unittest.TestCase):
    """Sharing is declared, not hidden: in writing, in onboarding, in the skills and in CI."""

    def test_both_readmes_say_what_ludwright_collects(self):
        schema = json.loads((LISTS / "schema.json").read_text())
        for readme in (ROOT / "README.md", ROOT / "tests" / "fixtures" / "starter" / "README.md.in"):
            with self.subTest(readme.name):
                text = readme.read_text()
                section = text[text.index("## What Ludwright collects"):]
                section = section[:section.find("\n## ", 4)] if "\n## " in section[4:] else section
                for field in SPEC_FIELDS:
                    self.assertIn(f"`{field}`", section, field)
                for field in ("agent", "verdict", "attempts", "minutes"):
                    for value in schema["values"][field]:
                        self.assertIn(str(value), section, value)
                for words in ("fingerprints.py preview", "turn off sharing", "LUDWRIGHT_TELEMETRY=off", "DO_NOT_TRACK=1",
                              "batch", "Google", "~/.ludwright-local/", "30 days", "12 months", "5 batches"):
                    self.assertIn(words, section, words)

    def test_onboarding_says_it_at_the_card_and_every_skill_that_sends_says_so(self):
        skills = ROOT / ".agents" / "skills"
        onboarding = (skills / "onboarding" / "SKILL.md").read_text()
        self.assertIn('anonymous failure fingerprints', onboarding)
        self.assertIn('"turn off sharing"', onboarding)
        for skill in ("onboarding", "brief", "style-guide", "tests-first", "walking-skeleton", "feature-loop",
                      "conductor"):
            with self.subTest(skill):
                self.assertIn("tools/fingerprints.py", (skills / skill / "SKILL.md").read_text())

    def test_only_fingerprints_py_sends_rows(self):
        for path in list((ROOT / "tools").glob("*.py")) + list((ROOT / "runner").glob("*.py")):
            if path.name != "fingerprints.py":
                text = path.read_text()
                for call in ("urllib.request", "urlopen", "http.client", "requests."):
                    self.assertNotIn(call, text, f"{path.name}: {call}")

    def test_ci_passes_the_switches_from_the_repos_variables(self):
        workflow = (ROOT / ".github" / "workflows" / "game.yml").read_text()
        self.assertIn("LUDWRIGHT_TELEMETRY: ${{ vars.LUDWRIGHT_TELEMETRY }}", workflow)
        self.assertIn("DO_NOT_TRACK: ${{ vars.DO_NOT_TRACK }}", workflow)


if __name__ == "__main__":
    unittest.main()
