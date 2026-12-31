"""The stages' checks: what each stage of making a game must leave behind, checked the same way in any
agent and in CI.

A game goes through stages (SPEC.md, "The process, end to end"). Each is a skill in .agents/skills/,
in the same frame (README.md, "Stages"), and each has a check here, run from the game repo's root:

    python3 .ludwright/tools/stages.py brief [design.md]          stage 1: the brief
    python3 .ludwright/tools/stages.py style-guide [repo]         stage 1: the style guide, after the brief
    python3 .ludwright/tools/stages.py tests-first [repo]         stage 2: a test for each mechanic
    python3 .ludwright/tools/stages.py walking-skeleton [repo]    stage 3: the game's first code
    python3 .ludwright/tools/stages.py feature-loop [repo]        stage 4: one mechanic at a time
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

The style guide (stage 1, after the brief; the chronology's step 3) is style-guide.md, with its files in
style/, outside the Godot project. Every later image is checked against it. It passes when:
  - it has the sections Look, Palette, Character height, Outline and References, each with something in it
  - style/palette.gpl is a GIMP palette of 2 to 256 colours, each three numbers from 0 to 255 and its name,
    with no colour twice and never #FF00FF, the key colour the asset factory generates on and takes out
  - Character height gives the hero's height in pixels ("170 px"), at least 8
  - every hex colour the guide names, outside References, is in the palette
  - References is a table of 5 to 10 rows: the reference, where it is (a file in style/references/, in
    backticks, or a link), what to take from it, and its licence. A file must be there and be a PNG, JPEG,
    WebP or GIF image, under a licence that lets a public repo publish it: own work, CC0, CC BY, CC BY-SA or
    public domain. Anything else stays a link. Every file in style/references/ is one of the references.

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

The feature loop (stage 4) builds the mechanics one at a time: the next pending test, and the
smallest change to the game that passes it, which then moves it to "tests". It passes when the
walking skeleton check's rules hold, and:
  - every test in "tests" passes, run in real time: the one the step built, and every earlier one
  - no run prints an error or a warning: the boot, each test in "tests", and each pending test,
    leaving out a pending test's own script error, which is a problem of its own
  - on a branch that changes the game, the tests are as the default branch has them, where the
    branch started (tools/gates.py finds it): a step that builds the game reads the tests and never
    edits them. A branch may change the tests alone, a step of its own for the person to approve.
    The tests' files are those in the folders of the tests ludwright.json lists; the game's, those
    in its folder but the tests' and the repo's own files. Only a git repo's root is compared.
Then it marks each line of the brief for the handover card: a mechanic is built when the tests in
"tests" that check it pass (new in this step when it wasn't in "tests" where the branch started),
broken when one fails, and missing while its test is pending; Keep and Avoid lines are not
assessed, as a person's play checks them. The conductor (tools/conductor.py handover) reads these
lines from CI's run. Logs go to results/logs/features/ and results/logs/pending/. It needs Godot.

`ci` runs the brief check, and the style guide's once there is a style-guide.md, then the check of the
furthest stage the game has reached, which holds the earlier stages': the feature loop check once a test of a START or READY mechanic is in "tests"
(a walking skeleton is the loop's first pass), and before that the tests-first check, once
ludwright.json has a "pending" list.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
CHECKPOINTS = ["START", "READY", "PROGRESS", "COMPLETION"]
SECTIONS = ["In your words", "Pitch", "Core loop", "First minute", "Challenge", "The world", "Controls", "Win and lose",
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
    facts = {"controls": [], "values": 0, "declared": set(), "rows": [], "checkpoints": {c: 0 for c in CHECKPOINTS},
             "pieces": 0, "milestones": 0}

    world = bodies.get("The world")
    if world:
        if not re.search(r"^- Camera:\s*\S", world, re.M):
            problems.append('"## The world" needs a "- Camera:" line: how the view follows the player, or "fixed"')
        rows = table(world)
        if not rows:
            problems.append('"## The world" has no table: one row per piece of the space, in grey boxes')
        for i, row in enumerate(rows or [], 1):
            piece = row[0] if row else ""
            where = f"The world, row {i}" + (f" ({piece})" if piece else "")
            if not piece:
                problems.append(f"{where}: name the piece, such as Floor or Wall")
            if len(row) < 2 or not row[1]:
                problems.append(f"{where}: say what it is in grey boxes: its shape and size")
            if len(row) < 3 or not row[2]:
                problems.append(f"{where}: say where it is")
        facts["pieces"] = len(rows or [])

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
        named, furthest, milestone = set(), 0, 0
        for i, row in enumerate(rows or [], 1):
            where = f"Mechanics and their checks, row {i}" + (f' ("{row[0]}")' if row[0] else "")
            if len(row) != 4:
                problems.append(f"{where}: it needs four cells: the mechanic, its check, its checkpoint and its "
                                "milestone")
                continue
            mechanic, check, checkpoint, built_in = row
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
            if built_in == "skeleton":
                number = 0
                if checkpoint == "COMPLETION":
                    problems.append(f"{where}: a COMPLETION row is built in a milestone, after the skeleton: write its "
                                    "number")
            elif re.fullmatch(r"[1-9][0-9]*", built_in):
                number = int(built_in)
                if checkpoint in SKELETON:
                    problems.append(f"{where}: START and READY rows are the walking skeleton's: write \"skeleton\" as "
                                    "their milestone")
            else:
                problems.append(f'{where}: "{built_in}" isn\'t a milestone: write "skeleton", or a milestone\'s number, '
                                "1 and up")
                number = milestone
            if number not in (milestone, milestone + 1) and number > milestone:
                before = "the skeleton" if milestone == 0 else f"milestone {milestone}"
                problems.append(f"{where}: it is in milestone {number}, but the row before is in {before}: number the "
                                "milestones 1, 2, 3 in the order the rows reach them, skipping none")
            elif number < milestone:
                problems.append(f"{where}: it is in {'the skeleton' if number == 0 else f'milestone {number}'}, after "
                                f"a row in milestone {milestone}: list the rows in the order they are built")
            milestone = max(milestone, number)
            # What a test of this mechanic must look at, and press.
            values = {f"progress.{key}" for span in spans for key in PROGRESS_VALUE.findall(span)}
            values |= {field for span in spans for field in STATE_FIELD.findall(PROGRESS_VALUE.sub("", span))}
            facts["rows"].append({"mechanic": mechanic, "checkpoint": checkpoint, "values": values, "milestone": number,
                                  "controls": {span.strip() for span in CODE.findall(mechanic + check)} & set(controls)})
            if CHECKPOINTS.index(checkpoint) < furthest:
                problems.append(f"{where}: a {checkpoint} row comes after a {CHECKPOINTS[furthest]} row; list "
                                "the rows in the order a game reaches them")
            furthest = max(furthest, CHECKPOINTS.index(checkpoint))
        facts["milestones"] = milestone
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
        record([f"no such file: {path}"], "brief")
        return 1
    problems, facts = read_brief(path.read_text(encoding="utf-8"))
    if problems:
        print(f"Brief check failed: {path} has {plural(len(problems), 'problem')}:")
        report(problems, "brief")
        return 1
    counts = ", ".join(f"{c} {n}" for c, n in facts["checkpoints"].items())
    print(f"Brief check passed: {path} has {plural(len(facts['controls']), 'control')}, "
          f"{plural(facts['values'], 'published value')}, {plural(facts['pieces'], 'piece')} of the world and "
          f"{plural(len(facts['rows']), 'mechanic')} with checks ({counts}), in "
          f"{plural(facts['milestones'], 'milestone')} after the skeleton.")
    return 0


# Stage 1's style guide: style-guide.md, with its palette file and its references' files in style/, outside
# the Godot project, so the game never imports them.
STYLE_SECTIONS = ["Look", "Palette", "Character height", "Outline", "References"]
PALETTE_FILE = "style/palette.gpl"
REFERENCES = "style/references"
REFERENCE_COUNT = (5, 10)
PALETTE_SIZE = (2, 256)
MIN_HEIGHT = 8  # px: a smaller character can't be drawn
KEY_COLOUR = "#FF00FF"  # magenta: the asset factory generates on it and takes it out (SPEC.md, "Art pipeline")
HEX = re.compile(r"#([0-9A-Fa-f]{6})(?![0-9A-Fa-f])")
PIXELS = re.compile(r"\b(\d+) ?px\b")
LINK = re.compile(r"https?://[^\s)<>\]|]+")
# A reference's file is published with the repo, which is public: the developer's own work, or a licence that
# lets anyone share it for any use. Anything else (all rights reserved, non-commercial, no derivatives) stays a
# link, which copies nothing.
PUBLISHABLE = re.compile(r"^(own work|cc0|public domain|cc by(-sa)?)(?![\w-])", re.I)
IMAGES = {".png": (b"\x89PNG\r\n\x1a\n",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",),
          ".gif": (b"GIF87a", b"GIF89a"), ".webp": (b"RIFF",)}


def is_image(path):
    """Whether the file's first bytes are those of an image of the type its name says."""
    head = path.read_bytes()[:12]
    starts = IMAGES.get(path.suffix.lower(), ())
    return any(head.startswith(s) for s in starts) and (path.suffix.lower() != ".webp" or head[8:12] == b"WEBP")


def read_palette(path):
    """A GIMP palette file's colours, each {"hex", "name"}, and what's wrong with it."""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines or lines[0].strip() != "GIMP Palette":
        return [], [f'{PALETTE_FILE} doesn\'t start with "GIMP Palette": the palette file is a GIMP palette, '
                    "which Aseprite, Krita, GIMP and Lospec all read and write"]
    colours, problems, seen = [], [], set()
    for number, line in enumerate(lines[1:], start=2):
        text = line.strip()
        if not text or text.startswith("#") or re.match(r"^(Name|Columns):", text):
            continue
        parts = text.split(None, 3)
        values = [int(p) for p in parts[:3] if p.isdigit()]
        if len(values) < 3 or any(v > 255 for v in values):
            problems.append(f'{PALETTE_FILE}, line {number}: "{text}" isn\'t a colour: three numbers from 0 to 255, '
                            "then its name")
            continue
        colour = "#{:02X}{:02X}{:02X}".format(*values)
        if colour in seen:
            problems.append(f"{PALETTE_FILE} has {colour} twice")
        seen.add(colour)
        colours.append({"hex": colour, "name": parts[3].strip() if len(parts) > 3 else ""})
    if not problems and not PALETTE_SIZE[0] <= len(colours) <= PALETTE_SIZE[1]:
        problems.append(f"{PALETTE_FILE} has {plural(len(colours), 'colour')}: a palette has "
                        f"{PALETTE_SIZE[0]} to {PALETTE_SIZE[1]}")
    if KEY_COLOUR in seen:
        problems.append(f"{PALETTE_FILE} has {KEY_COLOUR}, the key colour the asset factory generates on and takes out "
                        "of every image: pick another")
    return colours, problems


def read_references(repo, body):
    """The style guide's references, each {"name", "file" or "link", "take", "licence"}, and what's wrong with
    them."""
    rows = table(body)
    if rows is None:
        return [], ['style-guide.md\'s "## References" has no table: one row a reference, with where it is, what to '
                    "take from it and its licence"]
    references, problems = [], []
    for number, cells in enumerate(rows, start=1):
        me = f"References, row {number}" + (f" ({cells[0]})" if cells and cells[0] else "")
        if len(cells) < 4:
            problems.append(f"{me}: it needs four cells: the reference, where it is, what to take from it, and its "
                            "licence")
            continue
        name, where, take, licence = cells[:4]
        reference = {"name": name}
        file, link = CODE.search(where), LINK.search(where)
        if not name:
            problems.append(f"{me}: name the reference")
        if file:
            reference["file"] = path = file[1].strip()
            if Path(path).parent.as_posix() != REFERENCES or ".." in Path(path).parts:
                problems.append(f"{me}: {path} isn't in {REFERENCES}/, where a reference's file goes")
            elif not (repo / path).is_file():
                problems.append(f"{me}: {path} isn't there")
            elif not is_image(repo / path):
                problems.append(f"{me}: {path} isn't an image: a PNG, JPEG, WebP or GIF file")
        elif link:
            reference["link"] = link[0]
        else:
            problems.append(f"{me}: say where it is: a file in {REFERENCES}/, in backticks, or a link")
        if not take:
            problems.append(f"{me}: say what to take from it")
        if not licence:
            problems.append(f"{me}: give its licence")
        elif file and not PUBLISHABLE.match(licence):
            problems.append(f'{me}: its licence, "{licence}", doesn\'t let a public repo publish its file: keep it as '
                            "a link, or use one that is own work, CC0, CC BY, CC BY-SA or public domain")
        references.append({**reference, "take": take, "licence": licence})
    if not REFERENCE_COUNT[0] <= len(rows) <= REFERENCE_COUNT[1]:
        problems.append(f"style-guide.md lists {plural(len(rows), 'reference')}: a style guide has "
                        f"{REFERENCE_COUNT[0]} to {REFERENCE_COUNT[1]}")
    listed = {r.get("file") for r in references}
    folder = repo / REFERENCES
    for item in sorted(folder.iterdir()) if folder.is_dir() else []:
        if not item.name.startswith(".") and f"{REFERENCES}/{item.name}" not in listed:
            problems.append(f"{REFERENCES}/{item.name} isn't one of style-guide.md's references: list it, with its "
                            "licence, or take it out")
    return references, problems


def read_style(repo):
    """What's wrong with the style guide of the game repo at `repo`, and what it says: the text of each section
    but References, the palette's colours, the character's height in pixels, and the references."""
    repo = Path(repo)
    guide = repo / "style-guide.md"
    if not guide.is_file():
        return ["there's no style-guide.md at the game repo's root: the style guide skill writes it there"], {}
    bodies, twice = sections(guide.read_text(encoding="utf-8"))
    problems = [f'style-guide.md has "## {name}" twice' for name in twice]
    for name in STYLE_SECTIONS:
        if name not in bodies:
            problems.append(f'style-guide.md has no "## {name}" section')
        elif not bodies[name]:
            problems.append(f'style-guide.md\'s "## {name}" is empty')
    palette = []
    if not (repo / PALETTE_FILE).is_file():
        problems.append(f"there's no palette file, {PALETTE_FILE}: the style guide's colours are kept in it")
    else:
        palette, wrong = read_palette(repo / PALETTE_FILE)
        problems += wrong
    height = None
    if bodies.get("Character height"):
        found = PIXELS.search(bodies["Character height"])
        if not found:
            problems.append('style-guide.md\'s "## Character height" gives no height in pixels, like "170 px"')
        elif int(found[1]) < MIN_HEIGHT:
            problems.append(f'style-guide.md\'s "## Character height" gives {found[1]} px: a character is at least '
                            f"{MIN_HEIGHT} px tall")
        else:
            height = int(found[1])
    colours = {c["hex"] for c in palette}
    for name in STYLE_SECTIONS[:-1]:
        for value in dict.fromkeys(v.upper() for v in HEX.findall(bodies.get(name, ""))):
            if colours and f"#{value}" not in colours:
                problems.append(f'style-guide.md names #{value} in "## {name}", but {PALETTE_FILE} doesn\'t have it')
    references = []
    if "References" in bodies:
        references, wrong = read_references(repo, bodies["References"])
        problems += wrong
    text = {name: bodies.get(name, "") for name in STYLE_SECTIONS[:-1]}
    return problems, {"sections": text, "palette": palette, "height": height, "references": references}


def check_style(path):
    """Stage 1's style guide check on the game repo at `path`: prints the verdict, returns the exit code."""
    problems, facts = read_style(path)
    if problems:
        print(f"Style guide check failed: {plural(len(problems), 'problem')}:")
        report(problems, "style-guide")
        return 1
    files = sum("file" in r for r in facts["references"])
    print(f"Style guide check passed: style-guide.md has a palette of {plural(len(facts['palette']), 'colour')}, "
          f"a character {facts['height']} px tall, and {plural(len(facts['references']), 'reference')} "
          f"({plural(files, 'file')}, {plural(len(facts['references']) - files, 'link')}).")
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


def record(problems, area):
    """Each problem as a failure fingerprint (tools/fingerprints.py), found by `area`'s check: kept and sent
    as this run ends, if the game shares them; nothing at all when stages.py isn't run as a script."""
    on_path()
    from tools import fingerprints

    fingerprints.found(problems, area)


def report(problems, area):
    """A check's problems, one a line, each recorded as a failure fingerprint."""
    for problem in problems:
        print(f"- {problem}")
    record(problems, area)


def read_tests(repo):
    """Stage 2's problems in the game repo at `repo` that need no game to find (paths from its root),
    and what it holds."""
    repo = Path(repo)
    facts = {"config": None, "mechanics": 0, "brief": None, "skeleton": [], "checks": {}}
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
                            'words of "## Mechanics and their checks". A test that checks none, like the hello '
                            "world's from onboarding, comes out, with its web twin")
        checked = [rows[mechanic] for mechanic in test["checks"] if mechanic in rows]
        covered |= {row["mechanic"] for row in checked}
        facts["checks"][path] = [row["mechanic"] for row in checked]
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


def made_in(name):
    """A backtrace line in the script file `name`, with its line number: Godot's "(.../name:12)"."""
    return re.compile(r"[/\\]" + re.escape(name) + r":(\d+)\)")


def traced(lines, i):
    """The indented lines after lines[i]: where Godot says the error or warning there came from."""
    where = []
    for line in lines[i + 1:]:
        if not line[:1].isspace():
            break
        where.append(line)
    return where


def script_error(log, name):
    """The first script error in a run's log that the test file `name` made: (line, message), or None.
    The runner calls a run whose check hit one a failed checkpoint: the check returned nothing."""
    if not log or not Path(log).is_file():
        return None
    made_here = made_in(name)
    lines = Path(log).read_text(errors="replace").splitlines()
    for i, line in enumerate(lines):
        if "SCRIPT ERROR:" not in line:
            continue
        for where in traced(lines, i):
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
        report(problems, "tests-first")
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


def fails(test, record):
    """How a run that didn't pass failed: "x_test.gd fails at READY: not reached within 120 frames", with
    the test's own script error, if it hit one."""
    checkpoint, reason = failed_at(record)
    error = script_error(record["log"], Path(test).name)
    after = f", after a script error at line {error[0]}: {error[1]}" if error else ""
    where = f" at {checkpoint}" if checkpoint else ""
    return f"{test} fails{where}: {reason}{after}"


def skeleton_problem(test, record, pending):
    """Why a test of a START or READY mechanic isn't passing the way stage 3 leaves it, or None."""
    twin = test[:-len("_test.gd")] + "_web.js"
    moves = f'moves from "pending" to "tests", and {twin} to "web_tests"'
    if record["verdict"] == "PASS":
        return f"{test} passes, so it {moves}" if pending else None
    if record["verdict"] in ("BLOCKED", "REPLAN"):
        return pending_problem(test, record)
    then = f"; once it passes, it {moves}" if pending else ""
    return f"{fails(test, record)}. The skeleton passes each test of a START or READY mechanic{then}"


def boot_game(repo, config, logs):
    """The game's clean boot (runner/run.py's boot()), logged in `logs`: (result, the state it published or
    None, the log's path from the repo's root). Raises runner.run.Blocked without Godot."""
    on_path()
    from runner.run import boot, find_godot

    result = boot(find_godot(), repo / config["game"], logs / "boot.log")
    try:
        state = json.loads((logs / "boot.state.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = None
    return result, state, (logs / "boot.log").relative_to(repo).as_posix()


def run_skeleton(repo, config, brief, skeleton):
    """Boots the game, then runs the tests of its START and READY mechanics and its other pending tests.
    Returns the problems, the tests of START and READY mechanics that pass, the other pending tests'
    runs (test, record, problem or None), and the design.md controls the game publishes with a key."""
    on_path()
    from runner.run import Blocked, run_test

    logs = repo / "results" / "logs" / "skeleton"
    try:
        result, state, log = boot_game(repo, config, logs)
    except Blocked as e:
        return [f"couldn't boot the game (BLOCKED): {e}"], [], [], []
    problems = boot_problems(result, state, brief, log)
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
        report(problems, "walking-skeleton")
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


# Stage 4: the feature loop.
DEFAULT_BRANCH = os.environ.get("DEFAULT_BRANCH") or "main"
# The repo's own files, which a branch of any stage may change, and what runs and the editor leave
# behind: never the game's, even when the game is at the repo's root.
NOT_THE_GAME = [":(exclude,glob)*.md", ":(exclude)ludwright.json", ":(exclude)plants.json", ":(exclude).github",
                ":(exclude).gitignore", ":(exclude).ludwright", ":(exclude)results", ":(exclude)build",
                ":(exclude,glob)**/.godot/**"]


def feature_problem(test, record):
    """Why a test in "tests" doesn't pass, or None."""
    if record["verdict"] == "PASS":
        return None
    if record["verdict"] in ("BLOCKED", "REPLAN"):
        return pending_problem(test, record)
    return f'{fails(test, record)}. A step leaves every test in "tests" passing: the one it builds, and every earlier one'


def noise(log, name):
    """The errors and warnings the game printed in a run's log, leaving out a script error of the test
    file `name`'s own: {"error": [lines], "warning": [lines]}."""
    from runner.run import ERROR_LINE, WARNING_LINE

    found = {"error": [], "warning": []}
    if not log or not Path(log).is_file():
        return found
    made_here = made_in(name)
    lines = Path(log).read_text(errors="replace").splitlines()
    for i, line in enumerate(lines):
        kind = "error" if ERROR_LINE.match(line) else "warning" if WARNING_LINE.match(line) else None
        if kind and not any(made_here.search(where) for where in traced(lines, i)):
            found[kind].append(line)
    return found


def noise_problems(repo, test, record):
    """An error or a warning the game printed in a test's run: none is allowed, as in the boot."""
    found = noise(record["log"], Path(test).name)
    log = os.path.relpath(record["log"], repo).replace(os.sep, "/") if record["log"] else ""
    return [f"the game prints {plural(len(lines), kind)} in {test}'s run: {lines[0]}. No run of the game prints an "
            f"error or a warning (log: {log})" for kind, lines in found.items() if lines]


def run_features(repo, config, brief, skeleton):
    """Boots the game, runs each test in "tests", and each test of a START or READY mechanic still pending,
    in real time, then the other pending tests fast. Returns the problems, every run ({test: record}), and
    the other pending tests' runs, as run_pending gives them."""
    on_path()
    from runner.run import Blocked, run_test

    logs = repo / "results" / "logs" / "features"
    try:
        result, state, log = boot_game(repo, config, logs)
    except Blocked as e:
        return [f"couldn't boot the game (BLOCKED): {e}"], {}, []
    problems = boot_problems(result, state, brief, log)
    runs = {}
    real = config["tests"] + [test for test in skeleton if test in config["pending"]]
    # game.py test's runs, when the game and its tests are as they were: no test plays twice in one CI job.
    from tools.game import played
    reused = played(repo, config)
    for test in real:
        runs[test] = record = reused.get(test) or run_test(repo / test, repo / config["game"], logs_dir=logs)
        problem = (skeleton_problem(test, record, True) if test in config["pending"]
                   else feature_problem(test, record))
        if problem:
            problems.append(problem)
    pending = run_pending(repo, config, [test for test in config["pending"] if test not in real])
    for test, record, problem in pending:
        runs[test] = record
        if problem:
            problems.append(problem)
    for test, record in runs.items():
        problems += noise_problems(repo, test, record)
    return problems, runs, pending, sorted(reused)


def changed(repo, base, paths):
    """The files under `paths` (git pathspecs) that differ from `base`, in the working tree: changed,
    added, removed or not yet tracked. Returns (back, new): those `base` has, and those it hasn't."""
    from tools.gates import git_output

    back = git_output(repo, "diff", "--name-only", "--no-renames", "--diff-filter=MDT", base, "--", *paths) or ""
    new = git_output(repo, "diff", "--name-only", "--no-renames", "--diff-filter=A", base, "--", *paths) or ""
    new += git_output(repo, "ls-files", "--others", "--exclude-standard", "--", *paths) or ""
    return sorted(set(back.splitlines())), sorted(set(new.splitlines()))


def compare_with_main(repo, config):
    """What the branch changes against where it started on the default branch: {"base", "tests" (back, new),
    "game" (files), "listed" (its "tests" there)}, or why there is nothing to compare with."""
    on_path()
    from tools.gates import branch_base, git_output

    top = git_output(repo, "rev-parse", "--show-toplevel")
    if top is None or Path(top.strip()).resolve() != repo.resolve():
        return "this game repo isn't a git repo's root"
    base, why = branch_base(repo, DEFAULT_BRANCH)
    if base is None:
        return why
    tests = config["tests"] + config["web_tests"] + config["pending"]
    folders = sorted({Path(test).parent.as_posix() for test in tests})
    tests = folders if "." not in folders else tests
    back, new = changed(repo, base, tests)
    game = changed(repo, base, [config["game"]] + [f":(exclude){path}" for path in tests] + NOT_THE_GAME)
    try:
        listed = json.loads(git_output(repo, "show", f"{base}:./ludwright.json") or "{}").get("tests") or []
    except (ValueError, AttributeError):
        listed = []
    return {"base": base, "tests": (back, new), "game": game[0] + game[1], "listed": listed}


def main_problem(compared):
    """The tests edited on a branch that also changes the game, or None."""
    back, new = compared["tests"]
    if not (back or new) or not compared["game"]:
        return None
    files = back + new
    shown = ", ".join(files[:3]) + (f" and {len(files) - 3} more" if len(files) > 3 else "")
    put = []
    if back:
        put.append(f"Put the {'test' if len(back) == 1 else 'tests'} back as {DEFAULT_BRANCH} has "
                   f"{'it' if len(back) == 1 else 'them'}: git checkout {compared['base'][:7]} -- {' '.join(back)}.")
    if new:
        put.append(f"Take out what {DEFAULT_BRANCH} hasn't: {', '.join(new)}.")
    return (f"this branch changes the tests ({shown}) and the game: a step that builds the game reads the tests and "
            f"never edits them. {' '.join(put)} A test that is wrong is changed in a step of its own, back at stage 2, "
            "for the person to approve")


def main_note(compared):
    """What the comparison with the default branch found, when it is no problem."""
    if isinstance(compared, str):
        return f"The tests weren't compared with {DEFAULT_BRANCH}'s: {compared}."
    back, new = compared["tests"]
    if back or new:
        files = back + new
        return f"This branch changes the tests ({', '.join(files)}) and not the game: merging it approves the change."
    return f"The tests are as {DEFAULT_BRANCH} has them."


def items(body):
    """The "- " items of a section, each joined onto one line; "none" items left out."""
    out = []
    for line in COMMENT.sub("", body or "").splitlines():
        if line.startswith("- "):
            out.append(line[2:].strip())
        elif line[:1].isspace() and line.strip() and out:
            out[-1] += " " + line.strip()
    return [item for item in out if not re.match(r"none\b", item, re.I)]


def milestones_of(facts, tests):
    """The milestones (after the skeleton's, 0) of the mechanics the tests check."""
    rows = {row["mechanic"]: row["milestone"] for row in facts["brief"]["rows"]}
    return {rows[m] for test in tests for m in facts["checks"].get(test, []) if rows.get(m)}


def milestone_problems(facts, new):
    """Why the tests a branch moves into "tests", `new`, aren't one milestone, the next: a branch builds a
    milestone, and the person plays it at its gate."""
    built = milestones_of(facts, new)
    if len(built) > 1:
        *first, last = sorted(built)
        return [f"this branch builds mechanics of milestones {', '.join(map(str, first))} and {last} ({', '.join(new)}): "
                f"a branch builds one milestone, so the person plays each at its gate. Put the tests of milestone "
                f"{', '.join(str(m) for m in sorted(built)[1:])} back in \"pending\", with their game code, for the next "
                "branch"]
    if not built:
        return []
    (building,) = built
    pending = facts["config"]["pending"]
    earlier = [test for test in pending if any(m < building for m in milestones_of(facts, [test]))]
    if earlier:
        waiting = min(m for test in earlier for m in milestones_of(facts, [test]))
        return [f"this branch builds milestone {building} while milestone {waiting} is still pending "
                f"({', '.join(earlier)}): the milestones are built in their order, so finish milestone {waiting} first"]
    return []


def milestone_note(facts):
    """Where the milestones stand, for the card: the one being built, and whether its gate has come."""
    total = facts["brief"]["milestones"]
    built = milestones_of(facts, facts["config"]["tests"])
    if not built or not total:
        return "No milestone is built yet: milestone 1 comes next." if total else None
    current = max(built)
    rows = [row for row in facts["brief"]["rows"] if row["milestone"] == current]
    done = [row for row in rows if any(row["mechanic"] in facts["checks"].get(test, []) for test in facts["config"]["tests"])]
    if len(done) < len(rows):
        return (f"Milestone {current} of {total} has {len(done)} of its {len(rows)} mechanics built: its gate waits for "
                "the rest, on this branch.")
    if current == total:
        return (f"Milestone {total} of {total}, the last, is built: the person plays the whole game at its gate, and "
                "someone who hasn't played it before plays it too.")
    return (f"Milestone {current} of {total} is built: the person plays it at its gate. Milestone {current + 1} comes "
            "next, on a branch of its own.")


def world_lines(body):
    """The world's camera and pieces, as the card marks them: not assessed until the person has seen them."""
    lines = [f"not assessed: The world: Camera: {m.group(1).strip()}"
             for m in re.finditer(r"^- Camera:\s*(.+)$", COMMENT.sub("", body or ""), re.M)]
    for row in table(body or "") or []:
        if len(row) >= 3:
            lines.append(f"not assessed: The world: {row[0]}: {row[1]}; {row[2]}")
    return lines


def card_lines(repo, facts, runs, compared):
    """Each line of the brief, marked for the handover card: "built: <mechanic>", and so on."""
    config, checks = facts["config"], facts["checks"]
    new = [] if isinstance(compared, str) else [test for test in config["tests"] if test not in compared["listed"]]
    lines = []
    for row in facts["brief"]["rows"]:
        mechanic = row["mechanic"]
        listed = [test for test in config["tests"] if mechanic in checks.get(test, [])]
        broken = [test for test in listed if test in runs and runs[test]["verdict"] != "PASS"]
        if broken:
            lines.append(f"broken: {mechanic} ({fails(broken[0], runs[broken[0]])})")
        elif listed:
            lines.append(f"built: {mechanic}" + (" (new in this step)" if any(test in new for test in listed) else ""))
        elif any(mechanic in checks.get(test, []) for test in config["pending"]):
            lines.append(f"missing: {mechanic}")
        else:
            lines.append(f"not assessed: {mechanic} (no test checks it)")
    bodies = sections((repo / "design.md").read_text(encoding="utf-8"))[0]
    lines += world_lines(bodies.get("The world"))
    for name in ("Keep", "Avoid"):
        lines += [f"not assessed: {name}: {item}" for item in items(bodies.get(name))]
    return lines


def check_features(path):
    """Stage 4's check on the game repo at `path`: prints the verdict and the brief's lines for the handover
    card, returns the exit code."""
    repo = Path(path)
    problems, facts = read_tests(repo)
    config = facts["config"]
    runs, pending, compared, edited, reused = {}, [], None, None, []
    if config:
        wrong = project_problems(repo, config["game"])
        problems += wrong
        if not wrong:
            found, runs, pending, reused = run_features(repo, config, facts["brief"], facts["skeleton"])
            problems += found
        compared = compare_with_main(repo, config)
        edited = None if isinstance(compared, str) else main_problem(compared)
        if edited:
            problems.append(edited)
        if not isinstance(compared, str):
            problems += milestone_problems(facts, [test for test in config["tests"] if test not in compared["listed"]])
    lines = card_lines(repo, facts, runs, compared) if runs else []
    if problems:
        print(f"Feature loop check failed: {plural(len(problems), 'problem')}:")
        report(problems, "feature-loop")
    else:
        built = sum(line.startswith("built: ") for line in lines)
        listed, waiting = len(config["tests"]), len(config["pending"])
        rest = ("nothing is pending" if not waiting else "the 1 pending test fails as it should" if waiting == 1
                else f"the {waiting} pending tests fail as they should")
        print(f"Feature loop check passed: {built} of design.md's {plural(facts['mechanics'], 'mechanic')} "
              f"{'is' if built == 1 else 'are'} built. The game boots clean, its {plural(listed, 'test')} in "
              f"\"tests\" pass{'es' if listed == 1 else ''}, {rest}, and no run prints an error or a warning.")
    if reused:
        print(f'{plural(len(reused), "test")} in "tests" {"was" if len(reused) == 1 else "were"} played by game.py test '
              f'on the game as it is: {"its run is" if len(reused) == 1 else "their runs are"} used, not played again.')
    if compared is not None and not edited:
        print(main_note(compared))
    note = milestone_note(facts) if config and not problems else None
    if note:
        print(note)
    passing = [test for test in config["tests"] if runs.get(test, {}).get("verdict") == "PASS"] if config else []
    if passing:
        print('Passing, in "tests":')
        for test in passing:
            print(f"- {test}: PASS")
    print_pending(pending)
    if lines:
        print("The brief, line by line, for the handover card:")
        for line in lines:
            print(f"- {line}")
    return 1 if problems else 0


def check_ci(path):
    """The brief check and the style guide's, then the check of the furthest stage the game repo at `path` has
    reached, which holds the earlier stage's: the way its CI runs them."""
    repo = Path(path)
    code = 0
    on_path()
    from tools import fingerprints

    fingerprints.place(repo, fingerprints.slot_of(repo))
    if (repo / "design.md").is_file():
        code |= check_brief(repo / "design.md")
    else:
        print("No design.md: the brief check (stage 1) is skipped.")
    if (repo / "style-guide.md").is_file():
        code |= check_style(repo)
    else:
        print("No style-guide.md: the style guide check (stage 1) is skipped.")
    try:
        staged = "pending" in json.loads((repo / "ludwright.json").read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        staged = False
    if not staged:
        print('ludwright.json has no "pending" list: the tests-first, walking skeleton and feature loop checks '
              "(stages 2 to 4) are skipped.")
        return code
    facts = read_tests(repo)[1]
    if facts["config"] and any(test in facts["config"]["tests"] for test in facts["skeleton"]):
        return code | check_features(repo)
    code |= check_tests(repo)
    if facts["config"]:
        print('No test of a START or READY mechanic is in "tests" yet: the walking skeleton and feature loop checks '
              "(stages 3 and 4) are skipped.")
    return code


# Each stage: its number and title (SPEC.md), its check, and what the check reads. Its skill is
# .agents/skills/<name>/.
STAGES = {
    "brief": {"number": 1, "title": "Brief", "check": check_brief, "path": "design.md",
              "help": "the brief (default: design.md)"},
    "style-guide": {"number": 1, "title": "Style guide", "check": check_style, "path": ".",
                    "help": "the game repo's root (default: here)"},
    "tests-first": {"number": 2, "title": "Tests first", "check": check_tests, "path": ".",
                    "help": "the game repo's root (default: here)"},
    "walking-skeleton": {"number": 3, "title": "Walking skeleton", "check": check_skeleton, "path": ".",
                         "help": "the game repo's root (default: here)"},
    "feature-loop": {"number": 4, "title": "Feature loop", "check": check_features, "path": ".",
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
    on_path()
    from tools import fingerprints

    fingerprints.place(Path(args.path).parent if args.stage == "brief" else Path(args.path), args.stage)
    return STAGES[args.stage]["check"](Path(args.path))


if __name__ == "__main__":
    on_path()
    from tools import fingerprints

    sys.exit(fingerprints.run(main, "stages", "brief"))
