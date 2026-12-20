"""The stages' checks: what each stage of making a game must leave behind, checked the same way in any
agent and in CI.

A game goes through stages (SPEC.md, "The process, end to end"). Each is a skill in .agents/skills/,
in the same frame (README.md, "Stages"), and each has a check here, run from the game repo's root:

    python3 .ludwright/tools/stages.py brief [design.md]     stage 1: the brief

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
"""

import argparse
import re
import sys
from pathlib import Path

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
    facts = {"controls": 0, "values": 0, "mechanics": 0, "checkpoints": {c: 0 for c in CHECKPOINTS}}

    controls = []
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
        facts["controls"] = len(controls)

    win_lose = bodies.get("Win and lose")
    if win_lose:
        if not re.search(r"^- Win:\s*\S", win_lose, re.M):
            problems.append('"## Win and lose" needs a "- Win:" line')
        if not re.search(r"^- Lose:\s*\S", win_lose, re.M):
            problems.append('"## Win and lose" needs a "- Lose:" line (write "- Lose: none." when there '
                            'is no way to lose)')

    declared = set()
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
            facts["mechanics"] += 1
            facts["checkpoints"][checkpoint] += 1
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
    print(f"Brief check passed: {path} has {plural(facts['controls'], 'control')}, "
          f"{plural(facts['values'], 'published value')} and {plural(facts['mechanics'], 'mechanic')} "
          f"with checks ({counts}).")
    return 0


# Each stage: its number and title (SPEC.md), the file it writes, and its check. Its skill is
# .agents/skills/<name>/.
STAGES = {
    "brief": {"number": 1, "title": "Brief", "file": "design.md", "check": check_brief},
}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Check what a stage of making a game left behind.")
    sub = parser.add_subparsers(dest="stage", required=True)
    for name, stage in STAGES.items():
        one = sub.add_parser(name, help=f"stage {stage['number']}: {stage['title']}")
        one.add_argument("path", nargs="?", default=stage["file"], help=f"default: {stage['file']}")
    args = parser.parse_args(argv)
    return STAGES[args.stage]["check"](Path(args.path))


if __name__ == "__main__":
    sys.exit(main())
