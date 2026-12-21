"""The stages' checks: what each stage of making a game must leave behind, checked the same way in any
agent and in CI.

A game goes through stages (SPEC.md, "The process, end to end"). Each is a skill in .agents/skills/,
in the same frame (README.md, "Stages"), and each has a check here, run from the game repo's root:

    python3 .ludwright/tools/stages.py brief [design.md]          stage 1: the brief
    python3 .ludwright/tools/stages.py tests-first [repo]         stage 2: a test for each mechanic
    python3 .ludwright/tools/stages.py walking-skeleton [repo]    stage 3: the game's first code
    python3 .ludwright/tools/stages.py ci [repo]                  every check that applies, as CI runs them

Exit 0 when the check passes; 1 when it fails, with one line per problem, in plain words.

The brief (stage 1) is design.md. It passes when it has every section of the brief, and every
mechanic has a check a test can see:
  - the sections, each with something in it: In your words, Pitch, Core loop, First minute,
    Challenge, Controls, Win and lose, Published state, Mechanics and their checks, and Out of
    scope; and Keep and Avoid, which may be empty until the game is played (HTML comments,
    such as the template's notes, don't count as content)
  - Controls: a table, one row per control: its ID in backticks, its key, and its touch or mouse
    way to play, as Ludwright's games play on phones too
  - Win and lose: a "- Win:" line and a "- Lose:" line ("- Lose: none." when there is no way to lose)
  - Published state: a table of the values the game publishes (contract/CONTRACT.md): a `screen`
    row with its screens, and at least one `progress.<name>` row, as a test needs a value that moves
  - Mechanics and their checks: a table, one row per mechanic, with its check and its checkpoint.
    Every check names a value of the state in backticks (`screen`, `session_active`,
    `input_enabled`, `controls` or a `progress.` value that Published state lists). Every
    checkpoint is START, READY, PROGRESS or COMPLETION, each has a row, and the rows follow the
    order a game reaches them. Every control is named in some row, so some test presses it.

Tests first (stage 2) is a headless test for each mechanic of design.md, and its web twin, written
before the mechanic is built. It passes when design.md passes the brief check, and:
  - each test says which mechanics it checks, in their words in design.md: a "# Checks: <mechanic>"
    line in <name>_test.gd, and the same "// Checks:" lines in its twin, <name>_web.js, beside it
  - every mechanic is checked by some test
  - ludwright.json has a "pending" list: a test is pending until its mechanic is built, and then
    moves to "tests", its twin to "web_tests"; a pending test checks one mechanic, and its twin
    stays out of "web_tests"; every file with a Checks line is listed
  - a test's plan has the checkpoint of each mechanic it checks, and stops at the furthest one;
    its twin has the same checkpoints, in the same order
  - a test reads only `progress.` values that Published state lists, and presses only controls
    Controls lists; for each mechanic it checks, it reads some value that mechanic's check names,
    and presses (its twin holds) each control the mechanic names
  - each pending test, run through the runner on the game as it is, fails at a checkpoint, as a
    test of a missing mechanic should: never passes, never BLOCKED or REPLAN, and never a script
    error in the test, which the runner alone would count as a failed checkpoint. It runs fast, at
    a fixed 60 frames a second but as fast as the machine goes, since only where it fails matters.
    Its log goes to results/logs/pending/, and nothing goes to results/results.jsonl. This part
    needs Godot.

The walking skeleton (stage 3) is the game's first code: the Godot project, its main scene, the
player, one input, and the published state. It passes when the tests-first check's rules about the
tests still hold, and:
  - the game's project.godot names a main scene that is there
  - the game boots clean: its first 2 seconds, run alone, print no error and no warning
    (runner/run.py's boot(), the bench's measure too)
  - the state it has published by then has every `progress.` value design.md's Published state
    lists, and at least one of its controls with a key
  - each test of a START or READY mechanic passes, and is in "tests", not "pending"
  - each other pending test fails at a checkpoint, as in the tests-first check
A test the skeleton passes beyond those, such as the one input's, moves to "tests" too. The boot's
log and the runs' go to results/logs/skeleton/ and results/logs/pending/, and nothing goes to
results/results.jsonl. It needs Godot.

`ci` runs the brief check, then the check of the furthest stage the game has reached, which holds
the earlier stage's: the walking skeleton check once a test of a START or READY mechanic is in
"tests", and before that the tests-first check, once ludwright.json has a "pending" list.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
CHECKPOINTS = ["START", "READY", "PROGRESS", "COMPLETION"]
SECTIONS = ["In your words", "Pitch", "Core loop", "First minute", "Challenge", "Controls", "Win and lose",
            "Published state", "Mechanics and their checks", "Keep", "Avoid", "Out of scope"]
MAY_BE_EMPTY = {"Keep", "Avoid"}
STATE_NAMES = ("screen", "session_active", "input_enabled", "controls")
COMMENT = re.compile(r"<!--.*?-->", re.S)
CODE = re.compile(r"`([^`]+)`")
NAME = re.compile(r"[a-z_][a-z0-9_]*")
PROGRESS_VALUE = re.compile(r"\bprogress\.([a-z_][a-z0-9_]*)")
STATE_VALUE = re.compile(r"\b(" + "|".join(STATE_NAMES) + r")\b|\bprogress\.[a-z_]")
STATE_FIELD = re.compile(r"\b(" + "|".join(STATE_NAMES) + r")\b")
SEPARATOR = re.compile(r"^:?-{3,}:?$")


def sections(text):
    """Each `## ` section's body, with HTML comments taken out, and the names that appear twice."""
    bodies, twice, current = {}, [], None
    for line in COMMENT.sub("", text).split("\n"):
        heading = re.match(r"^## (.+?)\s*$", line)
        if heading:
            current = heading.group(1)
            if current in bodies:
                twice.append(current)
            bodies[current] = []
        elif current is not None:
            bodies[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in bodies.items()}, twice


def table(body):
    """The rows of a section's first table, each a list of its cells, without the header and the
    separator; None when the section has no table."""
    rows = []
    for line in body.split("\n"):
        line = line.strip()
        if not line.startswith("|"):
            if rows:
                break
            continue
        line = line[1:-1] if line.endswith("|") and len(line) > 1 else line[1:]
        cells = [cell.strip() for cell in line.split("|")]
        if not all(SEPARATOR.match(cell) for cell in cells):
            rows.append(cells)
    return rows[1:] if rows else None


def plural(n, word):
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def read_brief(text):
    """The brief's problems, and what it holds, for the summary line."""
    bodies, twice = sections(text)
    problems = [f'design.md has "## {name}" twice' for name in twice]
    for name in SECTIONS:
        if name not in bodies:
            problems.append(f'design.md has no "## {name}" section')
        elif not bodies[name] and name not in MAY_BE_EMPTY:
            problems.append(f'"## {name}" is empty' + (": name at least one thing this game won't do"
                                                        if name == "Out of scope" else ""))
    facts = {"controls": [], "values": 0, "declared": set(), "rows": [], "checkpoints": {c: 0 for c in CHECKPOINTS}}

    controls = facts["controls"]
    if bodies.get("Controls"):
        rows = table(bodies["Controls"])
        if rows is None:
            problems.append('"## Controls" has no table: one row per control, with its key and its touch '
                            'or mouse way to play')
        elif not rows:
            problems.append('"## Controls" lists no control; a game needs at least one')
        for i, row in enumerate(rows or [], 1):
            codes = CODE.findall(row[0])
            if not codes or not NAME.fullmatch(codes[0].strip()):
                problems.append(f"Controls, row {i}: name its control ID in backticks, such as `move_right`")
                continue
            control = codes[0].strip()
            controls.append(control)
            where = f"Controls, row {i} (`{control}`)"
            if len(row) < 2 or not row[1]:
                problems.append(f"{where}: it gives no key")
            if len(row) < 3 or not row[2]:
                problems.append(f"{where}: it gives no touch or mouse way to play it; Ludwright's games "
                                "play on phones too")

    win_lose = bodies.get("Win and lose")
    if win_lose:
        if not re.search(r"^- Win:\s*\S", win_lose, re.M):
            problems.append('"## Win and lose" needs a "- Win:" line')
        if not re.search(r"^- Lose:\s*\S", win_lose, re.M):
            problems.append('"## Win and lose" needs a "- Lose:" line (write "- Lose: none." when there '
                            'is no way to lose)')

    declared = facts["declared"]
    if bodies.get("Published state"):
        rows = table(bodies["Published state"])
        if rows is None:
            problems.append('"## Published state" has no table: one row for `screen`, and one for each '
                            '`progress.` value')
        else:
            facts["values"] = len(rows)
            screens = False
            for i, row in enumerate(rows, 1):
                codes = CODE.findall(row[0])
                if not codes:
                    problems.append(f"Published state, row {i}: name the value in backticks, such as `progress.x`")
                    continue
                value = codes[0].strip()
                key = re.fullmatch(r"progress\.([a-z_][a-z0-9_]*)", value)
                if key:
                    declared.add(key.group(1))
                elif value == "screen":
                    screens = True
                elif value not in STATE_NAMES:
                    example = value if NAME.fullmatch(value) else "score"
                    problems.append(f"Published state, row {i}: `{value}` isn't in the state file; a game's own "
                                    f"values go under `progress.`, such as `progress.{example}`")
                if len(row) < 2 or not row[1]:
                    problems.append(f"Published state, row {i} (`{value}`): say what it holds")
            if not screens:
                problems.append("Published state has no `screen` row; list the screens the game shows")
            if not declared:
                problems.append("Published state lists no `progress.` value; a test needs one to see the game move")

    if bodies.get("Mechanics and their checks"):
        rows = table(bodies["Mechanics and their checks"])
        if rows is None:
            problems.append('"## Mechanics and their checks" has no table: one row per mechanic, with its '
                            'check and its checkpoint')
        named, furthest = set(), 0
        for i, row in enumerate(rows or [], 1):
            where = f"Mechanics and their checks, row {i}" + (f' ("{row[0]}")' if row[0] else "")
            if len(row) != 3:
                problems.append(f"{where}: it needs three cells: the mechanic, its check and its checkpoint")
                continue
            mechanic, check, checkpoint = row
            spans = [span.strip() for span in CODE.findall(check)]
            named |= {span.strip() for span in CODE.findall(mechanic)} | set(spans)
            if not mechanic:
                problems.append(f"{where}: it names no mechanic")
            if not check:
                problems.append(f"{where}: it has no check")
            elif not any(STATE_VALUE.search(span) for span in spans):
                problems.append(f"{where}: its check names no state value; write one in backticks, such as "
                                "`progress.x` or `screen`")
            for span in spans:
                for key in PROGRESS_VALUE.findall(span):
                    if key not in declared:
                        problems.append(f"{where}: its check names `progress.{key}`, which Published state "
                                        "doesn't list")
            if checkpoint not in CHECKPOINTS:
                problems.append(f'{where}: "{checkpoint}" isn\'t a checkpoint; use START, READY, PROGRESS or '
                                'COMPLETION')
                continue
            facts["checkpoints"][checkpoint] += 1
            # What a test of this mechanic must look at, and press.
            values = {f"progress.{key}" for span in spans for key in PROGRESS_VALUE.findall(span)}
            values |= {field for span in spans for field in STATE_FIELD.findall(PROGRESS_VALUE.sub("", span))}
            facts["rows"].append({"mechanic": mechanic, "checkpoint": checkpoint, "values": values,
                                  "controls": {span.strip() for span in CODE.findall(mechanic + check)} & set(controls)})
            if CHECKPOINTS.index(checkpoint) < furthest:
                problems.append(f"{where}: a {checkpoint} row comes after a {CHECKPOINTS[furthest]} row; list "
                                "the rows in the order a game reaches them")
            furthest = max(furthest, CHECKPOINTS.index(checkpoint))
        if rows is not None:
            problems += [f"Mechanics and their checks has no {c} row"
                         for c in CHECKPOINTS if not facts["checkpoints"][c]]
            problems += [f"Controls: no row of Mechanics and their checks names `{c}`, so no test would press it"
                         for c in controls if c not in named]
    return problems, facts


def brief_problems(text):
    """Why design.md's text fails the brief check; an empty list when it passes."""
    return read_brief(text)[0]


def check_brief(path):
    """Stage 1's check on the design.md at `path`: prints the verdict, returns the exit code."""
    if not path.is_file():
        print(f"Brief check failed: no such file: {path}. Stage 1 writes design.md at the game repo's root.")
        return 1
    problems, facts = read_brief(path.read_text(encoding="utf-8"))
    if problems:
        print(f"Brief check failed: {path} has {plural(len(problems), 'problem')}:")
        for problem in problems:
            print(f"- {problem}")
        return 1
    counts = ", ".join(f"{c} {n}" for c, n in facts["checkpoints"].items())
    print(f"Brief check passed: {path} has {plural(len(facts['controls']), 'control')}, "
          f"{plural(facts['values'], 'published value')} and {plural(len(facts['rows']), 'mechanic')} "
          f"with checks ({counts}).")
    return 0


# Stage 2: tests first.
CHECKS_LINE = {".gd": re.compile(r"^[ \t]*#[ \t]*Checks:[ \t]*(.*?)[ \t]*$", re.M),
               ".js": re.compile(r"^[ \t]*//[ \t]*Checks:[ \t]*(.*?)[ \t]*$", re.M)}
COMMENT_MARK = {".gd": "#", ".js": "//"}
CHECKPOINT_CALL = re.compile(r"""\bcheckpoint\(\s*["']([^"']*)["']""")
PRESS = {".gd": re.compile(r"""\bpress\(\s*["']([^"']+)["']"""), ".js": re.compile(r"""\bhold\(\s*["']([^"']+)["']""")}
RELEASE = re.compile(r"""\brelease\(\s*["']([^"']+)["']""")
READS_FIELD = re.compile(r"""(?:\.|\[\s*["'])(""" + "|".join(STATE_NAMES) + r")\b")
READS_KEY = re.compile(r"""\bprogress(?:\.([A-Za-z_]\w*)\b(?!\s*\()|\[\s*["'](\w+)["']|\.(?:get|has)\(\s*["'](\w+)["'])""")
NOT_TESTS = {".git", ".godot", ".ludwright", "results", "build", "web", "node_modules"}
SKELETON = ("START", "READY")  # the checkpoints of the mechanics the walking skeleton builds


def code(text, mark):
    """`text` without its comments: from `mark` (# or //) to the end of a line, outside strings."""
    if mark == "//":
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    lines = []
    for line in text.split("\n"):
        quote, i = None, 0
        while i < len(line):
            if quote:
                if line[i] == "\\":
                    i += 1
                elif line[i] == quote:
                    quote = None
            elif line[i] in "\"'`":
                quote = line[i]
            elif line.startswith(mark, i):
                line = line[:i]
                break
            i += 1
        lines.append(line)
    return "\n".join(lines)


def read_test(path):
    """What a test file says it checks, its plan, the values it reads and the controls it uses."""
    text = path.read_text(encoding="utf-8", errors="replace")
    body = code(text, COMMENT_MARK[path.suffix])
    keys = {next(group for group in m.groups() if group) for m in READS_KEY.finditer(body)}
    presses = set(PRESS[path.suffix].findall(body))
    return {"checks": CHECKS_LINE[path.suffix].findall(text), "plan": CHECKPOINT_CALL.findall(body),
            "reads": set(READS_FIELD.findall(body)) | {f"progress.{key}" for key in keys},
            "presses": presses, "controls": presses | set(RELEASE.findall(body))}


def marked(repo, game):
    """The files in the repo with a Checks line, outside the game, Ludwright and what CI makes."""
    found = []
    for folder, dirs, files in os.walk(repo):
        here = Path(folder).relative_to(repo)
        dirs[:] = sorted(d for d in dirs if d not in NOT_TESTS and (here / d).as_posix() != game)
        for name in sorted(files):
            suffix = Path(name).suffix
            if suffix in CHECKS_LINE and CHECKS_LINE[suffix].search(
                    (Path(folder) / name).read_text(encoding="utf-8", errors="replace")):
                found.append((here / name).as_posix())
    return found


def plan_problems(path, plan, checked):
    """A test's plan against the mechanics it checks."""
    if not plan:
        return [f"{path}'s plan adds no checkpoints: it starts with START"]
    problems = [f'{path} checks "{row["mechanic"]}", a {row["checkpoint"]} mechanic, but its plan has no '
                f'{row["checkpoint"]} checkpoint' for row in checked if row["checkpoint"] not in plan]
    if checked and plan[-1] in CHECKPOINTS:
        furthest = max((row["checkpoint"] for row in checked), key=CHECKPOINTS.index)
        if CHECKPOINTS.index(plan[-1]) > CHECKPOINTS.index(furthest):
            problems.append(f"{path}'s plan goes on to {plan[-1]}, past what it checks ({furthest}): stop at "
                            f"{furthest}, or say which {plan[-1]} mechanic it checks")
    return problems


def name_problems(path, test, checked, brief, verb, call):
    """The values and controls a test (or its twin) names, against the brief."""
    problems = [f'{path} reads `{value}`, which "## Published state" doesn\'t list' for value in sorted(test["reads"])
                if value.startswith("progress.") and value[len("progress."):] not in brief["declared"]]
    problems += [f'{path} {verb} `{control}`, which "## Controls" doesn\'t list'
                 for control in sorted(test["controls"] - set(brief["controls"]))]
    for row in checked:
        if row["values"] and not row["values"] & test["reads"]:
            names = ", ".join(f"`{value}`" for value in sorted(row["values"]))
            problems.append(f'{path} checks "{row["mechanic"]}" but reads none of the values its check names ({names})')
        problems += [f'{path} checks "{row["mechanic"]}" but never {verb} `{control}`: {call}("{control}")'
                     for control in sorted(row["controls"] - test["presses"])]
    return problems


def on_path():
    """Ludwright's root on the import path, for tools.game and runner.run when this runs as a script."""
    if str(LUDWRIGHT) not in sys.path:
        sys.path.insert(0, str(LUDWRIGHT))


def read_tests(repo):
    """Stage 2's problems in the game repo at `repo` that need no game to find (paths from its root),
    and what it holds."""
    repo = Path(repo)
    facts = {"config": None, "mechanics": 0, "brief": None, "skeleton": []}
    if not (repo / "design.md").is_file():
        return ["no design.md: stage 2 writes its tests from the brief, so stage 1 comes first"], facts
    wrong, brief = read_brief((repo / "design.md").read_text(encoding="utf-8"))
    if wrong:
        return [f"design.md doesn't pass the brief check ({plural(len(wrong), 'problem')}): run stages.py brief, "
                "and fix the brief first"], facts
    on_path()
    from tools.game import ConfigError, load
    try:
        config = load(repo)
    except ConfigError as e:
        return [str(e)], facts
    if config["pending"] is None:
        return ['ludwright.json has no "pending" list: stage 2 lists there the tests it writes, until their '
                'mechanics are built'], facts
    facts.update(config=config, mechanics=len(brief["rows"]), brief=brief)
    rows = {row["mechanic"]: row for row in brief["rows"]}
    listed, pending, web = config["tests"], config["pending"], config["web_tests"]
    found = marked(repo, config["game"])
    tests = list(dict.fromkeys(listed + pending + [path for path in found if path.endswith(".gd")]))
    problems, covered = [], set()
    for path in tests:
        test = read_test(repo / path)
        if path not in listed and path not in pending:
            problems.append(f'{path} says which mechanic it checks, but ludwright.json lists it in neither "tests" '
                            'nor "pending"')
        if not test["checks"]:
            problems.append(f'{path} has no "# Checks:" line: say which mechanic of design.md it checks, in the '
                            'words of "## Mechanics and their checks"')
        checked = [rows[mechanic] for mechanic in test["checks"] if mechanic in rows]
        covered |= {row["mechanic"] for row in checked}
        if (path in listed or path in pending) and any(row["checkpoint"] in SKELETON for row in checked):
            facts["skeleton"].append(path)
        problems += [f'{path} checks "{mechanic}", which isn\'t a mechanic of design.md: copy its words from '
                     '"## Mechanics and their checks"' for mechanic in test["checks"] if mechanic not in rows]
        if path in pending and len(test["checks"]) > 1:
            problems.append(f'{path} is pending and checks {len(test["checks"])} mechanics: a pending test checks '
                            'one, so it can move to "tests" once that mechanic is built')
        problems += plan_problems(path, test["plan"], checked)
        problems += name_problems(path, test, checked, brief, "presses", "press")
        if not path.endswith("_test.gd"):
            problems.append(f"{path}: name it <name>_test.gd, so its web twin is <name>_web.js")
            continue
        twin = path[:-len("_test.gd")] + "_web.js"
        if not (repo / twin).is_file():
            problems.append(f"{path} has no web twin: write {twin}, the same plan played in a browser")
            continue
        played = read_test(repo / twin)
        if sorted(played["checks"]) != sorted(test["checks"]):
            problems.append(f'{twin}\'s "// Checks:" lines don\'t match {path}\'s: a twin checks the same mechanics')
        if played["plan"] != test["plan"]:
            problems.append(f"{twin}'s plan is {', '.join(played['plan']) or 'empty'}, but {path}'s is "
                            f"{', '.join(test['plan']) or 'empty'}: a twin has the same checkpoints, in the same order")
        problems += name_problems(twin, played, checked, brief, "holds", "hold")
        if path in listed and twin not in web:
            problems.append(f'{twin} isn\'t in ludwright.json\'s "web_tests", though {path} is in "tests": add it, so '
                            'the browser plays it too')
        if path in pending and twin in web:
            problems.append(f'{twin} is in "web_tests", but {path} is pending: a twin moves to "web_tests" with its '
                            'test, once its mechanic is built')
    for twin in dict.fromkeys(web + [path for path in found if path.endswith(".js")]):
        if not twin.endswith("_web.js"):
            problems.append(f"{twin}: name it <name>_web.js, the web twin of <name>_test.gd")
            continue
        path = twin[:-len("_web.js")] + "_test.gd"
        if path in tests:
            continue
        if not (repo / path).is_file():
            problems.append(f"{twin} has no headless test beside it: write {path}, or take {twin} out")
        elif twin in web:
            problems.append(f'{twin} is in "web_tests", but its headless test, {path}, isn\'t in "tests"')
        else:
            problems.append(f'{twin} says which mechanic it checks, but ludwright.json lists {path} in neither '
                            '"tests" nor "pending"')
    problems += [f'no test checks "{row["mechanic"]}" ({row["checkpoint"]}): stage 2 writes a test for each mechanic'
                 for row in brief["rows"] if row["mechanic"] not in covered]
    return problems, facts


def script_error(log, name):
    """The first script error in a run's log that the test file `name` made: (line, message), or None.
    The runner calls a run whose check hit one a failed checkpoint: the check returned nothing."""
    if not log or not Path(log).is_file():
        return None
    made_here = re.compile(r"[/\\]" + re.escape(name) + r":(\d+)\)")
    lines = Path(log).read_text(errors="replace").splitlines()
    for i, line in enumerate(lines):
        if "SCRIPT ERROR:" not in line:
            continue
        for where in lines[i + 1:]:
            if not where[:1].isspace():
                break
            m = made_here.search(where)
            if m:
                return m.group(1), line.split("SCRIPT ERROR:", 1)[1].strip()
    return None


def pending_problem(test, record):
    """Why a pending test's run isn't the failure a test of a missing mechanic should be, or None."""
    if record["verdict"] == "BLOCKED":
        return f"{test} couldn't run (BLOCKED): {record['reason']}"
    error = script_error(record["log"], Path(test).name)
    if record["verdict"] == "REPLAN":
        return f"{test} is wrong: the runner says REPLAN ({f'line {error[0]}: {error[1]}' if error else record['reason']})"
    if record["verdict"] == "PASS":
        return (f'{test} passes, though it is pending: if its mechanic is built, move it to "tests" and its twin to '
                '"web_tests"; if not, it checks nothing.')
    if error:
        return (f"{test} has a script error at line {error[0]}: {error[1]} A pending test must fail at a "
                "checkpoint, not on an error.")
    if not record["failed_checkpoint"]:
        return f"{test} fails without failing a checkpoint ({record['reason']}): a pending test fails at one"
    return None


def run_pending(repo, config, tests):
    """Each of `tests`, pending, through the runner on the game as it is: (test, record, problem or None)."""
    on_path()
    from runner.run import run_test

    runs = []
    for test in tests:
        record = run_test(repo / test, repo / config["game"], logs_dir=repo / "results" / "logs" / "pending",
                          fast=True)
        runs.append((test, record, pending_problem(test, record)))
    return runs


def check_tests(path):
    """Stage 2's check on the game repo at `path`: prints the verdict, returns the exit code."""
    repo = Path(path)
    problems, facts = read_tests(repo)
    config = facts["config"]
    runs = run_pending(repo, config, config["pending"]) if config else []
    problems += [problem for _, _, problem in runs if problem]
    if problems:
        print(f"Tests-first check failed: {plural(len(problems), 'problem')}:")
        for problem in problems:
            print(f"- {problem}")
    else:
        print(f"Tests-first check passed: each of design.md's {plural(facts['mechanics'], 'mechanic')} has a test "
              f"with its web twin ({plural(len(config['tests']), 'test')} in tests, {len(config['pending'])} pending).")
    print_pending(runs)
    return 1 if problems else 0


def failed_at(record):
    """Where a run failed and why: ("READY", "not reached within 120 frames"), or (None, why)."""
    checkpoint, reason = record["failed_checkpoint"], record["reason"] or ""
    if checkpoint and reason.startswith(checkpoint + " "):
        reason = reason[len(checkpoint) + 1:]
    return checkpoint, reason


def print_pending(runs):
    """The pending tests that fail as they should."""
    good = [(test, record) for test, record, problem in runs if not problem]
    if good:
        print("Pending, and failing as they should on the game as it is:")
        for test, record in good:
            checkpoint, reason = failed_at(record)
            print(f"- {test}: FAIL at {checkpoint}, as it should: {reason}")


# Stage 3: the walking skeleton.
MAIN_SCENE = re.compile(r'^run/main_scene\s*=\s*"([^"]*)"', re.M)


def listing(items):
    """`a`, `b` and `c`."""
    names = [f"`{item}`" for item in items]
    return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)


def project_problems(repo, game):
    """The game's main scene: named in its project.godot, which ludwright.json's check finds, and there."""
    scene = MAIN_SCENE.search((repo / game / "project.godot").read_text(encoding="utf-8", errors="replace"))
    if not scene or not scene.group(1):
        return [f"{game}/project.godot names no main scene: set run/main_scene, under [application], to the "
                "scene the game starts in"]
    if scene.group(1).startswith("res://") and not (repo / game / scene.group(1)[len("res://"):]).is_file():
        return [f"{game}/project.godot's main scene, {scene.group(1)}, isn't there"]
    return []


def boot_problems(result, state, brief, log):
    """The clean boot, and the state the game published in it, against the brief."""
    problems = [f"the game's first 2 seconds print {plural(result[kind + 's'], kind)}: {result['first_' + kind]}. "
                f"A clean boot prints none (log: {log})" for kind in ("error", "warning") if result[kind + "s"]]
    if not isinstance(state, dict):
        return problems + ["after its first 2 seconds the game has published no state: call publish() every physics "
                           "frame, from a copy of contract/wright_state.gd in the game (contract/CONTRACT.md)"]
    progress = state.get("progress") if isinstance(state.get("progress"), dict) else {}
    missing = sorted(brief["declared"] - set(progress))
    if missing:
        problems.append(f"the game doesn't publish {listing(f'progress.{key}' for key in missing)}, which "
                        "design.md's Published state lists: publish every value from the first frame, with its "
                        "starting value, so every test can read it")
    controls = state.get("controls") if isinstance(state.get("controls"), dict) else {}
    if not any(controls.get(control) for control in brief["controls"]):
        problems.append(f"the game publishes none of design.md's controls with a key ({listing(brief['controls'])}): "
                        "stage 3 wires one in the input map, with its key and its touch way from Controls")
    return problems


def skeleton_problem(test, record, pending):
    """Why a test of a START or READY mechanic isn't passing the way stage 3 leaves it, or None."""
    twin = test[:-len("_test.gd")] + "_web.js"
    moves = f'moves from "pending" to "tests", and {twin} to "web_tests"'
    if record["verdict"] == "PASS":
        return f"{test} passes, so it {moves}" if pending else None
    if record["verdict"] in ("BLOCKED", "REPLAN"):
        return pending_problem(test, record)
    checkpoint, reason = failed_at(record)
    error = script_error(record["log"], Path(test).name)
    after = f", after a script error at line {error[0]}: {error[1]}" if error else ""
    then = f"; once it passes, it {moves}" if pending else ""
    where = f" at {checkpoint}" if checkpoint else ""
    return f"{test} fails{where}: {reason}{after}. The skeleton passes each test of a START or READY mechanic{then}"


def run_skeleton(repo, config, brief, skeleton):
    """Boots the game, then runs the tests of its START and READY mechanics and its other pending tests.
    Returns the problems, the tests of START and READY mechanics that pass, the other pending tests'
    runs (test, record, problem or None), and the design.md controls the game publishes with a key."""
    on_path()
    from runner.run import Blocked, boot, find_godot, run_test

    logs = repo / "results" / "logs" / "skeleton"
    try:
        result = boot(find_godot(), repo / config["game"], logs / "boot.log")
    except Blocked as e:
        return [f"couldn't boot the game (BLOCKED): {e}"], [], [], []
    try:
        state = json.loads((logs / "boot.state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = None
    problems = boot_problems(result, state, brief, (logs / "boot.log").relative_to(repo).as_posix())
    passing = []
    for test in skeleton:
        record = run_test(repo / test, repo / config["game"], logs_dir=logs)
        problem = skeleton_problem(test, record, test in config["pending"])
        if problem:
            problems.append(problem)
        elif record["verdict"] == "PASS":
            passing.append(test)
    runs = run_pending(repo, config, [test for test in config["pending"] if test not in skeleton])
    problems += [problem for _, _, problem in runs if problem]
    published = state.get("controls") if isinstance(state, dict) else None
    controls = [c for c in brief["controls"] if isinstance(published, dict) and published.get(c)]
    return problems, passing, runs, controls


def check_skeleton(path):
    """Stage 3's check on the game repo at `path`: prints the verdict, returns the exit code."""
    repo = Path(path)
    problems, facts = read_tests(repo)
    config, brief, skeleton = facts["config"], facts["brief"], facts["skeleton"]
    passing, runs, controls = [], [], []
    if config:
        wrong = project_problems(repo, config["game"])
        problems += wrong
        if not wrong:
            found, passing, runs, controls = run_skeleton(repo, config, brief, skeleton)
            problems += found
    if problems:
        print(f"Walking skeleton check failed: {plural(len(problems), 'problem')}:")
        for problem in problems:
            print(f"- {problem}")
    else:
        pending = len(config["pending"])  # none of them the skeleton's: that would be a problem
        rest = ("nothing is pending" if not pending else "the 1 pending test fails as it should" if pending == 1
                else f"the {pending} pending tests fail as they should")
        print(f"Walking skeleton check passed: the game boots clean (0 errors and 0 warnings in its first 2 seconds), "
              f"publishes design.md's {plural(len(brief['declared']), 'progress value')} and its "
              f"{'control' if len(controls) == 1 else 'controls'} {listing(controls)}, and passes its "
              f"{plural(len(skeleton), 'test')} of START and READY mechanics; {rest}.")
    if passing:
        print("The skeleton's tests, passing as they should:")
        for test in passing:
            print(f"- {test}: PASS")
    print_pending(runs)
    return 1 if problems else 0


def check_ci(path):
    """The brief check, then the check of the furthest stage the game repo at `path` has reached, which
    holds the earlier stage's: the way its CI runs them."""
    repo = Path(path)
    code = 0
    if (repo / "design.md").is_file():
        code |= check_brief(repo / "design.md")
    else:
        print("No design.md: the brief check (stage 1) is skipped.")
    try:
        staged = "pending" in json.loads((repo / "ludwright.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        staged = False
    if not staged:
        print('ludwright.json has no "pending" list: the tests-first check (stage 2) and the walking skeleton check '
              "(stage 3) are skipped.")
        return code
    facts = read_tests(repo)[1]
    if facts["config"] and any(test in facts["config"]["tests"] for test in facts["skeleton"]):
        return code | check_skeleton(repo)
    code |= check_tests(repo)
    if facts["config"]:
        print('No test of a START or READY mechanic is in "tests" yet: the walking skeleton check (stage 3) is '
              "skipped.")
    return code


# Each stage: its number and title (SPEC.md), its check, and what the check reads. Its skill is
# .agents/skills/<name>/.
STAGES = {
    "brief": {"number": 1, "title": "Brief", "check": check_brief, "path": "design.md",
              "help": "the brief (default: design.md)"},
    "tests-first": {"number": 2, "title": "Tests first", "check": check_tests, "path": ".",
                    "help": "the game repo's root (default: here)"},
    "walking-skeleton": {"number": 3, "title": "Walking skeleton", "check": check_skeleton, "path": ".",
                         "help": "the game repo's root (default: here)"},
}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check what a stage of making a game left behind.")
    sub = parser.add_subparsers(dest="stage", required=True)
    for name, stage in STAGES.items():
        one = sub.add_parser(name, help=f"stage {stage['number']}: {stage['title']}")
        one.add_argument("path", nargs="?", default=stage["path"], help=stage["help"])
    ci = sub.add_parser("ci", help="every stage's check that applies to the game repo, as its CI runs them")
    ci.add_argument("path", nargs="?", default=".", help="the game repo's root (default: here)")
    args = parser.parse_args(argv)
    if args.stage == "ci":
        return check_ci(args.path)
    return STAGES[args.stage]["check"](Path(args.path))


if __name__ == "__main__":
    sys.exit(main())
