"""The scout's tools (SPEC.md, "Plug and play: slots and modules", The scout). The scout itself is a
maintainer skill, run from chat (.agents/maintainer/scout/SKILL.md); no agent runs in CI.

    python3 tools/scout.py check [REPORT ...]
        Each report (default: every scout/<date>.md but the seed) has a table of candidates, each with
        a link to where it lives, its slot (one SPEC.md names), what it does, a link to the licence file
        it read, its last update, security notes and a verdict with its reason; a module candidate's
        licence is MIT, Apache-2.0, BSD-2-Clause or BSD-3-Clause, by its SPDX id, or it is a service
        nothing is copied from. CI runs it.
    python3 tools/scout.py due [--issue] [--today YYYY-MM-DD]
        Whether the monthly scout is due: no report is from this month. With --issue, opens or updates
        the "Scout due" issue while it is, and closes it once a report is (.github/workflows/scout.yml).
"""

import argparse
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
if str(LUDWRIGHT) not in sys.path:
    sys.path.insert(0, str(LUDWRIGHT))
from tools.modules import COPYABLE  # noqa: E402
from tools.upstream import Issues, UpstreamError, this_repo  # noqa: E402

REPORTS = LUDWRIGHT / "scout"
# Done by hand before the skill and this check: its licences weren't read from each source's own
# licence file. The skill's references come from it, and the next report reads its candidates again.
SEED = "2026-12-21.md"
NAME = re.compile(r"(\d{4}-\d{2}-\d{2})\.md")
CANDIDATES = ["Candidate", "Slot", "What it does", "Licence", "Last update", "Security", "Verdict"]
VERDICTS = ("Module candidate", "Trial first", "Ideas only", "Not adopted")
VERDICT = re.compile(rf"({'|'.join(VERDICTS)})\s*:?\s*(.*)", re.S)
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")
CELL = re.compile(r"(?<!\\)\|")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
NONCOMMERCIAL = re.compile(r"non-?commercial|\bNC\b", re.I)
SERVICE = re.compile(r"\bservices?\b", re.I)
SLOT_TABLE = "| Slot | Stage | Default module | Comes in |"
DUE = "<!-- ludwright: scout due -->"
DUE_TITLE = "Scout due"


def slots(root=LUDWRIGHT):
    """Every slot SPEC.md names, those built and those to come, from its table of slots."""
    lines = (root / "SPEC.md").read_text(encoding="utf-8").splitlines()
    names = []
    for line in lines[lines.index(SLOT_TABLE) + 2:]:
        if not line.startswith("|"):
            break
        names += [s.strip() for s in line.split("|")[1].split(",") if s.strip()]
    return names


def cells(line):
    return [c.strip() for c in CELL.split(line.strip().strip("|"))]


def plain(text):
    """A cell's text with its links as their words."""
    return LINK.sub(r"\1", text).strip()


def candidate_rows(text):
    """Each row of the report's candidate tables, as (line number, cells)."""
    lines, rows, inside = text.splitlines(), [], False
    for n, line in enumerate(lines, 1):
        if not line.startswith("|"):
            inside = False
        elif cells(line) == CANDIDATES:
            inside = True
        elif inside and not re.fullmatch(r"\|[\s|:-]+\|?", line.strip()):
            rows.append((n, cells(line)))
    return rows


def row_problems(row, known):
    candidate = row[0]
    name = (LINK.search(candidate)[1] if LINK.search(candidate) else plain(candidate)) or "A candidate with no name"
    if len(row) != len(CANDIDATES):
        return [f"{name}: {len(row)} cells, not {len(CANDIDATES)} ({', '.join(CANDIDATES)})"]
    _, slot, what, licence, updated, security, verdict = row
    problems = []
    if not LINK.search(candidate):
        problems.append(f"{name}: no link to where it lives, its repo or its site")
    given = [s.strip() for s in plain(slot).split(",") if s.strip()]
    if not given:
        problems.append(f"{name}: no slot: name the slot it would fill, one of SPEC.md's")
    problems += [f"{name}: {s} isn't a slot SPEC.md names ({', '.join(known)})" for s in given if s not in known]
    if not plain(what):
        problems.append(f"{name}: doesn't say what it does")
    if not LINK.search(licence):
        problems.append(f"{name}: no link to the licence file it read, in the source's own repo (or a service's terms)")
    if not DATE.fullmatch(plain(updated)):
        problems.append(f"{name}: no last update, the date of its latest commit or release (YYYY-MM-DD)")
    if not plain(security):
        problems.append(f"{name}: no security notes: what reading every file found")
    said = VERDICT.fullmatch(plain(verdict))
    if not said:
        problems.append(f"{name}: no verdict: {', '.join(VERDICTS)}, then its reason")
    elif not said[2].strip():
        problems.append(f"{name}: its verdict gives no reason")
    elif said[1] == "Module candidate":
        words = plain(licence)
        copyable = any(re.search(rf"(?<![\w-]){re.escape(c)}(?![\w-])", words) for c in COPYABLE)
        if NONCOMMERCIAL.search(words) or not (copyable or SERVICE.search(words)):
            problems.append(f"{name}: a module candidate's licence must be {', '.join(COPYABLE[:-1])} or "
                            f"{COPYABLE[-1]}, by its SPDX id, or it must be a service nothing is copied from "
                            f"(SPEC.md, \"Licences\"), not {words}")
    return problems


def report_problems(path, known):
    """What's wrong with one report: [problem], and how many candidates it has."""
    text = path.read_text(encoding="utf-8")
    problems = []
    named = NAME.fullmatch(path.name)
    heading = re.match(r"# Scout report, (\d{4}-\d{2}-\d{2})\n", text)
    if not named:
        problems.append("its name isn't scout/<date>.md, the day it was written (YYYY-MM-DD)")
    if not heading:
        problems.append("it doesn't start with its heading: # Scout report, YYYY-MM-DD")
    elif named and heading[1] != named[1]:
        problems.append(f"its heading says {heading[1]}, but its name says {named[1]}")
    rows = candidate_rows(text)
    if not rows:
        problems.append("no table of candidates: | " + " | ".join(CANDIDATES) + " |")
    for _, row in rows:
        problems += row_problems(row, known)
    return problems, len(rows)


def shown(path):
    try:
        return path.resolve().relative_to(LUDWRIGHT).as_posix()
    except ValueError:
        return str(path)


def cmd_check(args):
    known = slots()
    paths = [Path(p) for p in args.reports] or sorted(p for p in REPORTS.glob("*.md") if p.name != SEED)
    if not args.reports and (REPORTS / SEED).exists():
        print(f"scout/{SEED} is the seed, done by hand before this check: its licences weren't read from each "
              "source's own licence file, so the next report reads its candidates again.")
    failed = 0
    for path in paths:
        problems, count = report_problems(path, known)
        failed += bool(problems)
        print(f"{shown(path)}: {count} candidate{'s' * (count != 1)}, {len(problems)} problem"
              f"{'s' * (len(problems) != 1)}")
        for problem in problems:
            print(f"- {problem}")
    if failed:
        print(f"Scout report check failed: {failed} of {len(paths)} reports.")
        return 1
    print(f"Scout report check passed: {len(paths)} report{'s' * (len(paths) != 1)}.")
    return 0


def newest():
    """The newest report's date and name, or (None, None)."""
    found = sorted((date.fromisoformat(m[1]), p.name) for p in REPORTS.glob("*.md") if (m := NAME.fullmatch(p.name)))
    return found[-1] if found else (None, None)


def due_body(repo, last, name):
    where = (f"the newest report, [scout/{name}](https://github.com/{repo}/blob/main/scout/{name}), is from "
             f"{last:%B %Y}" if last else "there's no report yet")
    return "\n".join([
        f"The monthly scout is due: {where}.", "",
        'To run it, say "run the scout" in chat, in Ludwright\'s repo. The scout skill '
        "(`.agents/maintainer/scout/SKILL.md`) searches the directories in its references, slot by slot; reads "
        "each candidate's licence file and every file, without installing or running anything; and writes "
        "`scout/<date>.md`, which `python3 tools/scout.py check` checks. Its pull request closes this issue.", "",
        f"The slots, from SPEC.md: {', '.join(slots())}.", "",
        "`.github/workflows/scout.yml` opens this issue on the first of each month while no report is from that "
        "month, and closes it once one is."])


def cmd_due(args):
    today = date.fromisoformat(args.today) if args.today else datetime.now(timezone.utc).date()
    last, name = newest()
    is_due = last is None or (last.year, last.month) < (today.year, today.month)
    if is_due:
        print(f"The scout is due: the newest report, scout/{name}, is from {last:%B %Y}." if last else
              "The scout is due: there's no report yet.")
    else:
        print(f"Not due: scout/{name} is this month's report.")
    if not args.issue:
        return 0
    issues = Issues(this_repo())
    if is_due:
        print(issues.keep(DUE, DUE_TITLE, due_body(this_repo(), last, name)) or "The issue already says so.")
    else:
        print(issues.close(DUE, f"scout/{name} is this month's report, so the scout isn't due until next month.")
              or "No issue open about it.")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    check = sub.add_parser("check", help="check scout reports: every scout/<date>.md but the seed, by default")
    check.add_argument("reports", nargs="*")
    due = sub.add_parser("due", help="whether the monthly scout is due")
    due.add_argument("--issue", action="store_true", help="open, update or close the \"Scout due\" issue")
    due.add_argument("--today", help="the day to judge it on, YYYY-MM-DD (default: today, in UTC)")
    args = p.parse_args(argv)
    try:
        return {"check": cmd_check, "due": cmd_due}[args.cmd](args)
    except UpstreamError as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
