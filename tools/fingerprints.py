"""Failure fingerprints (SPEC.md, "Failure fingerprints"): each failure Ludwright's own scripts find, as a
row of values from fixed lists, kept on this machine and sent to Ludwright as each run ends.

A row is made only of values from the lists in fingerprints/: schema.json, every field and its values;
codes.json, Ludwright's reason codes, each found from a failure's message; and godot.json, Godot's own
error and warning messages. Never a message's text, a path, a name, or anything else that could point
to a person, a repo or a machine.

Rows are recorded only while the "share fingerprints" choice is on: in the game's ludwright.json, or,
in onboarding before the game's repo has one, in the choices onboarding wrote to
~/.ludwright-local/choices.json. A game with no such choice shares nothing. LUDWRIGHT_TELEMETRY=off or
DO_NOT_TRACK=1 in the environment, or the choice set to off, stops it at once: nothing is recorded or
sent, and the rows waiting are deleted.

    python3 .ludwright/tools/fingerprints.py preview   the rows waiting to go, exactly as they would be
                                                       sent, and those sent from this machine in the
                                                       last 30 days
    python3 .ludwright/tools/fingerprints.py off       sharing off: the game's choice, or onboarding's
                                                       before the repo exists; deletes the rows waiting
    python3 .ludwright/tools/fingerprints.py on        sharing back on
    python3 tools/fingerprints.py schema [--check]     write fingerprints/schema.json from the lists, or
                                                       check that it's up to date

The scripts that find failures (onboard.py, stages.py, game.py, conductor.py and the runner) run as
run() says: their failures are recorded as they are found, and what waits is sent as the script ends,
in one request of at most 50 rows with a 5-second limit, which never fails the step. Every network call
that sends rows is in send(), here.
"""

import argparse
import functools
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
LISTS = LUDWRIGHT / "fingerprints"
LUDWRIGHTS_REPO = "hprewa/ludwright"
CHOICE = "share fingerprints"
SCHEMA_VERSION = 1
FIELDS = ("schema", "week", "ludwright", "godot", "agent", "stage", "slot", "module", "check", "verdict", "code",
          "engine_error", "attempts", "minutes")
AGENTS = ("claude-code", "codex", "cursor", "antigravity", "other", "unknown")
VERDICTS = ("FAIL", "REPLAN", "BLOCKED", "REJECTED")
ATTEMPTS = ("1", "2-3", "4-10", "more")
MINUTES = ("under 10", "10-30", "30-120", "more")
STAGES = tuple(range(8))  # stage 0, onboarding, to stage 7, live (SPEC.md, "The stages")
STAGE_OF = {"onboarding": 0, "brief": 1, "style-guide": 1, "tests-first": 2, "walking-skeleton": 3,
            "feature-loop": 4}  # each slot's
# Where a failure can be found: what no code of its own matches there is <AREA>_OTHER.
AREAS = ("brief", "style-guide", "tests-first", "walking-skeleton", "feature-loop", "config", "runner", "onboarding",
         "conductor")
PATTERNS = {"week": r"^\d{4}-W(0[1-9]|[1-4][0-9]|5[0-3])$", "ludwright": r"^([0-9a-f]{40}|unknown)$",
            "godot": r"^([0-9]+\.[0-9]+|unknown)$"}
BATCH = {"pattern": "^[0-9a-f]{32}$", "rows": 50}
TIMEOUT = 5  # seconds a send may take
KEEP_DAYS = 30
OFF = ("off", "0", "false", "no")
# The game workflow at a Ludwright commit, as a game repo's CI calls it (tools/onboard.py).
USES = re.compile(r"^[ \t]*uses:[ \t]*([\w.-]+/[\w.-]+)/\.github/workflows/game\.yml@([0-9a-f]{40})[ \t]*$", re.M)
# A Godot line a stage check's problem quotes, and the log it is in.
QUOTED = re.compile(r": ((?:ERROR|SCRIPT ERROR|USER ERROR|Error|WARNING|USER WARNING|\[boot\]).*?)\. "
                    r"(?:A clean boot prints none|No run of the game prints an error or a warning) \(log: ([^)]*)\)$", re.S)
# A script error a stage check's problem carries, without its "SCRIPT ERROR: ".
CARRIED = re.compile(r"(?:a script error at line \d+: |the runner says REPLAN \(line \d+: )(.*)", re.S)
ERROR_LINE = re.compile(r"^(?:ERROR|SCRIPT ERROR|USER ERROR|Error):")
WARNING_LINE = re.compile(r"^(?:WARNING|USER WARNING):")


# ---------- the lists


@functools.lru_cache(maxsize=None)
def lists(name):
    return json.loads((LISTS / name).read_text(encoding="utf-8"))


@functools.lru_cache(maxsize=None)
def codes():
    """codes.json's codes, by code, in its order."""
    return {c["code"]: {**c, "pattern": re.compile(c["match"]) if c["match"] else None}
            for c in lists("codes.json")["codes"]}


@functools.lru_cache(maxsize=None)
def catalogue():
    return [(m["type"], re.compile(m["match"]), re.compile(m["at"]) if m.get("at") else None)
            for m in lists("godot.json")["messages"]]


def other(area):
    """The code of a failure found in `area` that no other code matches."""
    return area.upper().replace("-", "_") + "_OTHER"


def classify(message, area):
    """A failure's code, from its message: the first in codes.json whose pattern the message fits, or
    else the code for what no other code of `area` matches."""
    for code, c in codes().items():
        if c["pattern"] and c["pattern"].search(message):
            return code
    return other(area)


def godot_type(line, at=""):
    """The type of one of Godot's error or warning lines, given the "at:" line under it: the first in
    godot.json that fits both, or OTHER. Only the type is ever kept, never the line."""
    for kind, match, where in catalogue():
        if match.search(line) and (where is None or where.search(at or "")):
            return kind
    return "OTHER"


def _log_lines(log):
    try:
        return Path(log).read_text(encoding="utf-8", errors="replace").splitlines()
    except (OSError, TypeError):
        return []


def _typed(lines, i):
    return godot_type(lines[i], lines[i + 1] if i + 1 < len(lines) else "")


def first_in_log(log):
    """The type of a run's first error, or else its first warning, from its log; NONE when it has neither."""
    lines = _log_lines(log)
    for kind in (ERROR_LINE, WARNING_LINE):
        for i, line in enumerate(lines):
            if kind.match(line):
                return _typed(lines, i)
    return "NONE"


def engine_error(code, message, repo, log=None):
    """Godot's own error type behind a failure: NONE for one that no run of the game gave."""
    if not codes()[code]["game"]:
        return "NONE"
    quoted = QUOTED.search(message)
    if quoted:
        lines = _log_lines(Path(repo) / quoted[2])
        i = next((i for i, line in enumerate(lines) if line == quoted[1]), None)
        return _typed(lines, i) if i is not None else godot_type(quoted[1])
    carried = CARRIED.search(message)
    if carried:
        return godot_type("SCRIPT ERROR: " + carried[1])
    return first_in_log(log) if log else "NONE"


def schema():
    """fingerprints/schema.json: every field of a row, and the values each takes."""
    if str(LUDWRIGHT) not in sys.path:
        sys.path.insert(0, str(LUDWRIGHT))
    from tools.modules import SLOTS, index

    return {
        "version": SCHEMA_VERSION,
        "about": "A fingerprint's closed schema (SPEC.md, \"Failure fingerprints\"), written by python3 "
                 "tools/fingerprints.py schema from its lists, and read by the collection script from Ludwright's "
                 "main. A row has exactly these fields, in this order; each takes a value from its list, or, "
                 "for week, ludwright and godot, one its pattern fits. A code, once released, stays in its list, "
                 "so that rows from games pinned at older commits still fit; a new field, or a looser pattern, "
                 "needs a decision first. A batch carries at most 50 rows, and its ID fits batch's pattern.",
        "fields": list(FIELDS),
        "values": {"schema": [SCHEMA_VERSION], "agent": list(AGENTS), "stage": list(STAGES), "slot": list(SLOTS),
                   "module": sorted(index(LUDWRIGHT)), "check": sorted({c["check"] for c in codes().values()}),
                   "verdict": list(VERDICTS), "code": list(codes()),
                   "engine_error": ["NONE", "OTHER"] + [kind for kind, _, _ in catalogue()],
                   "attempts": list(ATTEMPTS), "minutes": list(MINUTES)},
        "patterns": dict(PATTERNS),
        "batch": dict(BATCH),
    }


def validate(row):
    """What's wrong with a row against schema.json: [] when nothing is."""
    closed = lists("schema.json")
    problems = [] if list(row) == closed["fields"] else [f"its fields are {', '.join(row)}"]
    for field, value in row.items():
        if field in closed["values"]:
            if not any(value == v and type(value) is type(v) for v in closed["values"][field]):
                problems.append(f"{field} isn't one of its values")
        elif field in closed["patterns"]:
            if not isinstance(value, str) or not re.search(closed["patterns"][field], value):
                problems.append(f"{field} doesn't fit its pattern")
        else:
            problems.append(f"{field} isn't a field")
    return problems


# ---------- this machine's store: ~/.ludwright-local/


def local():
    return Path.home() / ".ludwright-local"


def _read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def _entries(name):
    out = []
    try:
        text = (local() / name).read_text(encoding="utf-8")
    except OSError:
        return out
    for line in text.splitlines():
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if isinstance(entry, dict) and isinstance(entry.get("row"), dict):
            out.append(entry)
    return out


def _write_entries(name, entries):
    path = local() / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(entry) + "\n" for entry in entries), encoding="utf-8")


def _append(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(value) + "\n")


def _today():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


def _cutoff():
    return (datetime.now(timezone.utc) - timedelta(days=KEEP_DAYS)).strftime("%Y-%m-%d")


def waiting():
    return [entry["row"] for entry in _entries("waiting.jsonl")]


def prune():
    """Deletes the rows waiting, and the record of those sent, from more than 30 days ago."""
    for name, when in (("waiting.jsonl", "recorded"), ("sent.jsonl", "sent")):
        entries = _entries(name)
        kept = [entry for entry in entries if str(entry.get(when, "")) > _cutoff()]
        if len(kept) != len(entries):
            _write_entries(name, kept)


def clear():
    """Deletes the rows waiting: sharing is off. How many there were."""
    entries = _entries("waiting.jsonl")
    if entries:
        _write_entries("waiting.jsonl", [])
    streaks = local() / "open.json"
    if streaks.exists():
        streaks.unlink()
    return len(entries)


# ---------- whether this run shares


def switched_off():
    """The environment's switch that turns sharing off, in a few words, or None."""
    if os.environ.get("LUDWRIGHT_TELEMETRY", "").strip().lower() in OFF:
        return "LUDWRIGHT_TELEMETRY is off"
    if os.environ.get("DO_NOT_TRACK", "").strip().lower() not in ("", "0", "false", "no"):
        return "DO_NOT_TRACK is set"
    return None


def choice(repo, onboarding=False):
    """The "share fingerprints" choice on disk, and where: the game's ludwright.json, or, in onboarding
    before the repo has one, the choices onboarding wrote. ("on", "off" or None, where or None)."""
    config = Path(repo) / "ludwright.json"
    if config.is_file():
        data = _read_json(config)
        choices = data.get("choices") if isinstance(data, dict) else None
        return (choices.get(CHOICE) if isinstance(choices, dict) else None), "ludwright.json"
    if onboarding:
        data = _read_json(local() / "choices.json")
        return (data.get(CHOICE) if isinstance(data, dict) else None), "~/.ludwright-local/choices.json"
    return None, None


def sharing(repo, onboarding=False):
    """Whether a run in `repo` shares: (True or False, why, whether it is switched off)."""
    off = switched_off()
    if off:
        return False, off, True
    value, where = choice(repo, onboarding)
    if value == "on":
        return True, f'"{CHOICE}" is on in {where}', False
    if value == "off":
        return False, f'"{CHOICE}" is off in {where}', True
    return False, (f'no "{CHOICE}" choice is on disk here, so nothing is recorded' if where is None else
                   f'{where} has no "{CHOICE}" choice, so nothing is recorded'), False


# ---------- a row's other values


def week():
    year, number, _ = datetime.now(timezone.utc).isocalendar()
    return f"{year}-W{number:02d}"


def pin(repo):
    """The Ludwright commit the game pins, in its CI; before it pins one, this Ludwright's own commit, when
    that is a commit of Ludwright's main on GitHub. Otherwise unknown: a commit no one else has would
    single out a machine."""
    ci = Path(repo) / ".github" / "workflows" / "ludwright.yml"
    if ci.is_file():
        m = USES.search(ci.read_text(encoding="utf-8", errors="replace"))
        return m[2] if m and m[1].lower() == LUDWRIGHTS_REPO else "unknown"

    def git(*args):
        return subprocess.run(["git", "-c", "safe.directory=*", "-C", str(LUDWRIGHT), *args], capture_output=True,
                              text=True, timeout=10)

    try:
        if not re.search(r"[/:]" + re.escape(LUDWRIGHTS_REPO) + r"(?:\.git)?/?$", git("remote", "get-url", "origin").stdout.strip(), re.I):
            return "unknown"
        head = git("rev-parse", "HEAD").stdout.strip()
        if re.fullmatch(r"[0-9a-f]{40}", head) and git("merge-base", "--is-ancestor", head, "origin/main").returncode == 0:
            return head
    except (OSError, subprocess.SubprocessError):
        pass
    return "unknown"


def godot():
    """Godot's minor version, from the binary Ludwright's scripts run (GODOT, or godot on the PATH)."""
    path = shutil.which(os.environ.get("GODOT") or "godot")
    if not path:
        return "unknown"
    try:
        out = subprocess.run([path, "--version"], capture_output=True, text=True, timeout=20).stdout
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    m = re.match(r"\s*(\d+)\.(\d+)", out)
    return f"{m[1]}.{m[2]}" if m else "unknown"


def agent():
    """The agent whose shell runs the script, as far as its environment tells; LUDWRIGHT_AGENT names it."""
    named = os.environ.get("LUDWRIGHT_AGENT", "").strip().lower()
    if named:
        return named if named in AGENTS else "other"
    env = os.environ
    if env.get("CLAUDECODE"):
        return "claude-code"
    for prefix, name in (("CODEX_", "codex"), ("CURSOR_", "cursor"), ("ANTIGRAVITY", "antigravity")):
        if any(key.startswith(prefix) for key in env):
            return name
    return "unknown"


def slot_of(repo):
    """The stage a game repo is in, as its files show it, the way `stages.py ci` reads them: onboarding
    until it has a brief, then the brief until it has a style guide, then the style guide until
    ludwright.json has a "pending" list, then tests first until a test of a START or READY mechanic is in
    "tests", then the feature loop. The walking skeleton is named only when its check is run by name."""
    repo = Path(repo)
    if not (repo / "design.md").is_file():
        return "onboarding"
    config = _read_json(repo / "ludwright.json")
    if not isinstance(config, dict) or not isinstance(config.get("pending"), list):
        return "style-guide" if (repo / "style-guide.md").is_file() else "brief"
    try:
        if str(LUDWRIGHT) not in sys.path:
            sys.path.insert(0, str(LUDWRIGHT))
        from tools.stages import read_tests

        facts = read_tests(repo)[1]
        if facts["config"] and any(test in facts["config"]["tests"] for test in facts["skeleton"]):
            return "feature-loop"
    except Exception:  # a broken repo is still in the stage its files show
        pass
    return "tests-first"


def module_of(repo, slot):
    """The module that fills `slot` for the game: the one its ludwright.json names, or the default."""
    config = _read_json(Path(repo) / "ludwright.json")
    modules = config.get("modules") if isinstance(config, dict) else None
    name = modules.get(slot) if isinstance(modules, dict) else None
    return name if name in lists("schema.json")["values"]["module"] else slot


def _bucket(value, edges, names):
    for edge, name in zip(edges, names):
        if value <= edge:
            return name
    return names[-1]


def _streak(signature, command, again=False):
    """The attempts at a failure, this one included, and the minutes since the first, on this machine:
    each bucketed. A run counts once however often it finds the failure (`again`, after its first),
    and a run of the same command that passes ends the streak."""
    path = local() / "open.json"
    streaks = _read_json(path)
    streaks = streaks if isinstance(streaks, dict) else {}
    now = datetime.now(timezone.utc)
    cutoff = (now - timedelta(days=KEEP_DAYS)).isoformat(timespec="minutes")
    streaks = {k: v for k, v in streaks.items() if isinstance(v, dict) and str(v.get("first", "")) > cutoff}
    key = "|".join(signature)
    streak = streaks.setdefault(key, {"command": command, "first": now.isoformat(timespec="minutes"), "attempts": 0})
    if not again or not streak["attempts"]:
        streak["attempts"] = int(streak.get("attempts", 0)) + 1
    _write_json(path, streaks)
    try:
        minutes = (now - datetime.fromisoformat(streak["first"])).total_seconds() / 60
    except (TypeError, ValueError):
        minutes = 0
    return (_bucket(streak["attempts"], (1, 3, 10), ATTEMPTS),
            _bucket(minutes, (9.999, 30, 120), MINUTES))


def _end_streaks(command):
    path = local() / "open.json"
    streaks = _read_json(path)
    if isinstance(streaks, dict) and any(isinstance(v, dict) and v.get("command") == command for v in streaks.values()):
        _write_json(path, {k: v for k, v in streaks.items() if not (isinstance(v, dict) and v.get("command") == command)})


# ---------- a run of one of Ludwright's scripts

_run = None


def run(main, script, area, onboarding=False):
    """One of Ludwright's scripts' main() as one run: the failures it finds are recorded as found() and
    test_run() are given them, as is a message it stops with, or a crash; as it ends, what waits is sent.
    `area` is where a failure it stops with was found; `onboarding` lets the choices onboarding wrote
    decide, before the game's repo has its own. Returns main's exit code, for sys.exit()."""
    global _run
    argv = sys.argv[1:]
    named = script != "runner" and argv and re.fullmatch(r"[a-z][a-z-]*", argv[0])
    _run = {"script": script, "command": f"{script} {argv[0]}" if named else script, "area": area,
            "onboarding": onboarding, "repo": Path.cwd(), "slot": None, "known": {}, "counted": set()}
    code = 1
    try:
        code = main()
        return code
    except SystemExit as e:
        code = e.code
        if isinstance(e.code, str):
            found([e.code])
        raise
    except Exception:
        _keep(f"CRASHED_{script.upper()}", "NONE")
        raise
    finally:
        try:
            _end(code in (0, None))
        except Exception:  # sharing never fails the step
            pass
        _run = None


def repo_of(path):
    """The game repo a path is in: the nearest folder at or above it with a ludwright.json, or here."""
    path = Path(path).resolve()
    return next((folder for folder in (path, *path.parents) if (folder / "ludwright.json").is_file()), Path.cwd())


def place(repo=None, slot=None):
    """Where this run works: the game repo at `repo`, and, for a stage's check run by name, its `slot`."""
    if _run is not None:
        if repo is not None:
            _run["repo"] = Path(repo)
        if slot is not None:
            _run["slot"] = slot


def found(messages, area=None):
    """Records each failure, by its message, as found in `area` (the run's own, if none)."""
    if _run is None:
        return
    for message in messages:
        try:
            code = classify(message, area or _run["area"])
            _keep(code, engine_error(code, message, _run["repo"]))
        except Exception:
            pass


def test_run(record):
    """Records a test's run through the runner (runner/run.py's record), unless it passed."""
    if _run is None or record.get("verdict") in (None, "PASS"):
        return
    try:
        code = classify(f"{record['verdict']}: {record['reason']}", "runner")
        _keep(code, first_in_log(record.get("log")) if codes()[code]["game"] else "NONE")
    except Exception:
        pass


def rejections():
    """The reasons a person can give for turning a dev build down: {key: (code, label)}."""
    return {c["key"]: (code, c["label"]) for code, c in codes().items() if c["verdict"] == "REJECTED"}


def rejected(key):
    """Records a dev build the person turned down, for the reason `key`."""
    if _run is not None:
        _keep(rejections()[key][0], "NONE")


def _known(name, make):
    if name not in _run["known"]:
        _run["known"][name] = make()
    return _run["known"][name]


def _keep(code, engine):
    """A row for the failure, kept to send, if this run shares; with sharing off, the rows waiting go."""
    repo = _run["repo"]
    share, _, off = sharing(repo, _run["onboarding"])
    if not share:
        if off:
            clear()
        return
    c = codes()[code]
    slot = _run["slot"] or ("onboarding" if _run["onboarding"] else _known("slot", lambda: slot_of(repo)))
    signature = (slot, c["check"], code, engine)
    attempts, minutes = _streak(signature, _run["command"], signature in _run["counted"])
    _run["counted"].add(signature)
    row = {"schema": SCHEMA_VERSION, "week": week(), "ludwright": _known("pin", lambda: pin(repo)),
           "godot": _known("godot", godot), "agent": agent(), "stage": STAGE_OF[slot], "slot": slot,
           "module": module_of(repo, slot), "check": c["check"], "verdict": c["verdict"], "code": code,
           "engine_error": engine, "attempts": attempts, "minutes": minutes}
    if validate(row):
        return
    _append(local() / "waiting.jsonl", {"recorded": _today(), "row": row})
    if os.environ.get("GITHUB_ACTIONS") == "true":  # kept with the run, in its artifact and its evaluator page
        _append(Path(repo) / "results" / "fingerprints.jsonl", row)


def _end(passed):
    if passed:
        _end_streaks(_run["command"])
    share, _, off = sharing(_run["repo"], _run["onboarding"])
    if off:
        clear()
    elif share:
        send()


# ---------- sending


def endpoint():
    """Where rows go: the collection script's address, in fingerprints/endpoint.json."""
    return os.environ.get("LUDWRIGHT_FINGERPRINTS_ENDPOINT") or lists("endpoint.json").get("url") or ""


def _post(url, body):
    """POSTs `body`; True when the endpoint said it took the batch. Gives up after TIMEOUT seconds."""
    answer = {}

    def go():
        try:
            request = urllib.request.Request(url, data=body, method="POST",
                                             headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
                said = json.loads(response.read().decode("utf-8") or "null")
            answer["ok"] = isinstance(said, dict) and said.get("ok") is True
        except Exception:
            answer["ok"] = False

    thread = threading.Thread(target=go, daemon=True)
    thread.start()
    thread.join(TIMEOUT)
    return answer.get("ok", False)


def send():
    """Sends the rows waiting, oldest first: one request of at most 50, under a batch ID made for it and
    kept nowhere. What goes is noted in sent.jsonl, without the ID, and the run says so in one line.
    Rows that can't go wait for the next run. Returns how many went."""
    prune()
    entries = _entries("waiting.jsonl")
    url = endpoint()
    if not entries or not url:
        return 0
    batch, rest = entries[:BATCH["rows"]], entries[BATCH["rows"]:]
    body = json.dumps({"batch": uuid.uuid4().hex, "rows": [entry["row"] for entry in batch]}).encode("utf-8")
    if not _post(url, body):
        return 0
    _write_entries("waiting.jsonl", rest + [e for e in _entries("waiting.jsonl")[len(entries):]])
    today = _today()
    for entry in batch:
        _append(local() / "sent.jsonl", {"sent": today, "row": entry["row"]})
    n = len(batch)
    print(f"Ludwright sent {n} anonymous failure fingerprint{'' if n == 1 else 's'}, to improve its skills "
          "(python3 .ludwright/tools/fingerprints.py preview shows them). To stop it, say \"turn off sharing\", "
          "or set LUDWRIGHT_TELEMETRY=off.", file=sys.stderr)
    return n


# ---------- commands


def cmd_preview(args):
    share, why, off = sharing(Path.cwd(), onboarding=True)
    if off:
        clear()
    prune()
    print(f"Sharing is {'on' if share else 'off'}: {why}.")
    rows = waiting()
    print(f"Waiting to go ({len(rows)}), each exactly as it would be sent:" if rows else "Waiting to go (0).")
    for row in rows:
        print(f"- {json.dumps(row)}")
    sent = _entries("sent.jsonl")
    print(f"Sent from this machine in the last {KEEP_DAYS} days ({len(sent)}):" if sent else
          f"Sent from this machine in the last {KEEP_DAYS} days (0).")
    for entry in sent:
        print(f"- {entry.get('sent')}: {json.dumps(entry['row'])}")
    return 0


def cmd_switch(args):
    value = args.cmd
    config = Path("ludwright.json")
    if config.is_file():
        data = _read_json(config)
        if not isinstance(data, dict) or not isinstance(data.get("choices"), dict):
            sys.exit("ludwright.json has no developer choices: onboarding writes them, this one with them")
        data["choices"][CHOICE] = value
        _write_json(config, data)
        where = "ludwright.json"
    else:
        path = local() / "choices.json"
        data = _read_json(path)
        data = data if isinstance(data, dict) else {}
        data[CHOICE] = value
        _write_json(path, data)
        where = "~/.ludwright-local/choices.json, onboarding's choices"
    if value == "off":
        n = clear()
        print(f'Sharing is off: "{CHOICE}" is off in {where}, and the {n} row{"" if n == 1 else "s"} waiting '
              f"{'is' if n == 1 else 'are'} deleted. Nothing is recorded or sent from now on."
              + (" Commit ludwright.json, so the game's CI stops too." if where == "ludwright.json" else ""))
    else:
        print(f'Sharing is on: "{CHOICE}" is on in {where}. Anonymous failure fingerprints are recorded and sent '
              "as each run ends; python3 .ludwright/tools/fingerprints.py preview shows them.")
    return 0


def cmd_schema(args):
    path = LISTS / "schema.json"
    made = schema()
    if args.check:
        if _read_json(path) != made:
            print(f"{path.relative_to(LUDWRIGHT)} is out of date: python3 tools/fingerprints.py schema writes it again")
            return 1
        print(f"{path.relative_to(LUDWRIGHT)} is up to date.")
        return 0
    lines = [f"  {json.dumps(key)}: {json.dumps(value)}" for key, value in made.items() if key != "values"]
    values = [f"    {json.dumps(key)}: {json.dumps(value)}" for key, value in made["values"].items()]
    lines.insert(3, '  "values": {\n' + ",\n".join(values) + "\n  }")
    path.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")
    print(f"Wrote {path.relative_to(LUDWRIGHT)}.")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preview", help="the rows waiting to go, and those sent from this machine in the last 30 days")
    sub.add_parser("off", help="sharing off; deletes the rows waiting")
    sub.add_parser("on", help="sharing on")
    s = sub.add_parser("schema", help="write fingerprints/schema.json from the lists")
    s.add_argument("--check", action="store_true", help="only check that it is up to date")
    args = p.parse_args(argv)
    return {"preview": cmd_preview, "off": cmd_switch, "on": cmd_switch, "schema": cmd_schema}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(main())
