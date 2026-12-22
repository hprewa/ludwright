"""The conductor's mechanics: one PROGRESS.md step through branch, PR, dev link and prod.

Works in any repo with a PROGRESS.md: Ludwright's own, or a game's, which also has a
ludwright.json (tools/game.py), so it has a dev build and, with an itch.io page, prod.
Run from the repo's root; the repo is origin's. Each command prints what it found; the
conductor skill (.agents/skills/conductor/SKILL.md) says when to run which.

    python3 tools/conductor.py next              the next step, and what waits on the person
    python3 tools/conductor.py start             a fresh branch for it from origin/main
    python3 tools/conductor.py pr --title T --body-file F
                                                 the branch's open pull request (opens one if none)
    python3 tools/conductor.py status            the branch's latest CI run, dev link and PR
    python3 tools/conductor.py handover --line "built: ..." [--line ...]
                                                 the message to post with the dev link; in a game
                                                 repo, first a row for each line of the brief, as
                                                 the stage check in CI's run marked it
    python3 tools/conductor.py prod              after the merge: main's run for it, and the itch.io build
    python3 tools/conductor.py reject REASON     the person turned the dev build down, for one of the
                                                 evaluator's reasons (controls, looks, ...): recorded
                                                 as a failure fingerprint (tools/fingerprints.py)

The person is who approves each step by merging it: in a game repo, the handle its ludwright.json
names ("person", which onboarding writes); in Ludwright's own repo, and game repos made before
onboarding, Harsh. PROGRESS.md's items that name the person are theirs to do.

GitHub calls go through `gh api`, the only GitHub client this repo uses.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

if str(Path(__file__).resolve().parent.parent) not in sys.path:
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from tools import fingerprints  # noqa: E402

PROGRESS = Path("PROGRESS.md")
LUDWRIGHTS_PERSON = "Harsh"  # who approves Ludwright's own steps, and those of game repos that name nobody
ITEM = re.compile(r"^- \[( |x)\] (.*)$")
STEP_ID = re.compile(r"^(\d+\.\d+[a-z]?) (.*)$")
MARKS = ("built", "missing", "broken", "not assessed")
# The brief's lines, marked, as the feature loop check (tools/stages.py) prints them under this line.
CARD = "The brief, line by line, for the handover card:"
MARKED = re.compile(r"^- (" + "|".join(MARKS) + r"): (.+)$")
MILESTONE = re.compile(r"^(Milestone \d+ of \d+\b|No milestone is built yet)")
LOG_TIME = re.compile(r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z ")  # before each line of a job's log


# ---------- PROGRESS.md


def person_of(config):
    """Who approves the steps: the person the game repo's checked ludwright.json names, or Harsh."""
    return (config or {}).get("person") or LUDWRIGHTS_PERSON


def parse_progress(text, person=LUDWRIGHTS_PERSON):
    """Every checklist item: {part, id, text, done, theirs}. Items naming the person, as a whole word,
    are theirs to do."""
    named = re.compile(rf"\b{re.escape(person)}\b")
    items, part = [], None
    for line in text.splitlines():
        if line.startswith("## "):
            part = line[3:].strip()
            continue
        m = ITEM.match(line)
        if not m:
            continue
        body = m.group(2).strip()
        sid = STEP_ID.match(body)
        items.append({
            "part": part,
            "id": sid.group(1) if sid else None,
            "text": sid.group(2) if sid else body,
            "done": m.group(1) == "x",
            "theirs": bool(named.search(body)),
        })
    return items


def next_step(items):
    """The first open step that is ours (has an id and is not the person's), or None."""
    for item in items:
        if not item["done"] and item["id"] and not item["theirs"]:
            return item
    return None


def waiting_on(items):
    """The open items that are the person's to do."""
    return [i for i in items if not i["done"] and i["theirs"]]


def branch_name(item):
    words = re.findall(r"[a-z0-9]+", item["text"].lower())[:4]
    return f"claude/part{item['id'].replace('.', '-')}-{'-'.join(words)}"


def repo_from_url(url):
    """owner/name from a git remote URL (https, ssh, or a proxy's path ending in owner/name)."""
    m = re.search(r"[/:]([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$", url.strip())
    if not m:
        raise ValueError(f"not a GitHub repo URL: {url!r}")
    return f"{m[1]}/{m[2]}"


def dev_url(repo, branch):
    """The branch's dev build on the repo's GitHub Pages site (tools/deploy_pages.sh)."""
    owner, name = repo.split("/")
    return f"https://{owner.lower()}.github.io/{name}/dev/{re.sub(r'[^A-Za-z0-9._-]', '-', branch)}/"


def evaluator_url(repo, run_id):
    """The run's page in the evaluator on the repo's GitHub Pages site (tools/record_pages.sh)."""
    owner, name = repo.split("/")
    return f"https://{owner.lower()}.github.io/{name}/evaluator/#run={run_id}"


def is_prod_job(name):
    """The prod job, also inside the game workflow, where GitHub names it 'game / prod'."""
    return name.split(" / ")[-1] == "prod"


def game_config():
    """The repo's ludwright.json, checked by tools/game.py, or None in a repo with no game."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from game import CONFIG, ConfigError, load
    if not Path(CONFIG).exists():
        return None
    try:
        return load(".")
    except ConfigError as e:
        sys.exit(str(e))


def handover(step, pr_url, dev, ci, lines, itch=None, evaluator=None, milestone=None):
    """The message posted when a step is ready. `lines` are 'mark: text', mark one of MARKS.
    `dev` is the dev link, None in a repo with no game; `itch` the prod page, if any;
    `evaluator` the run's page in the evaluator, in a game repo."""
    out = [f"**Step {step['id']}: {step['text']}**", ""]
    if dev:
        out.append(f"- Dev build: {dev}")
    if evaluator:
        out.append(f"- This run in the evaluator: {evaluator}")
    out.append(f"- Pull request: {pr_url}")
    out.append("- CI: " + (", ".join(f"{name} {result}" for name, result in ci) if ci else "no run yet"))
    out += ["", "| Check | State |", "| --- | --- |"]
    for line in lines:
        mark, _, text = line.partition(":")
        mark = mark.strip().lower()
        if mark not in MARKS:
            raise ValueError(f"mark must be one of {', '.join(MARKS)}: {line!r}")
        cell = text.strip().replace("|", "\\|")  # a | of its own would end the cell
        out.append(f"| {cell} | {mark} |")
    approval = "Merging the pull request is your approval" + (f": it publishes prod to {itch}." if itch else ".")
    if milestone:
        out += ["", milestone]
    if dev:
        out += ["", "Not yet played by a person.", "", f"Play the dev build. {approval}"]
    else:
        out += ["", approval]
    return "\n".join(out)


def brief_lines(log):
    """The brief's lines, each "mark: text", that the feature loop check printed in a CI job's log."""
    lines, inside = [], False
    for line in log.splitlines():
        line = LOG_TIME.sub("", line)
        if line == CARD:
            lines, inside = [], True
        elif inside:
            m = MARKED.match(line)
            inside = bool(m)
            if m:
                lines.append(f"{m[1]}: {m[2]}")
    return lines


def milestone_line(log):
    """The line the feature loop check printed in a CI job's log saying where the milestones stand, or None."""
    found = None
    for line in log.splitlines():
        line = LOG_TIME.sub("", line)
        if MILESTONE.match(line):
            found = line
    return found


# ---------- git and gh


def sh(*cmd, check=True):
    out = subprocess.run(cmd, capture_output=True, text=True)
    if check and out.returncode != 0:
        sys.exit(f"{' '.join(cmd)} failed:\n{out.stderr.strip()}")
    return out.stdout.strip()


def gh(path, *args):
    return json.loads(sh("gh", "api", path, *args) or "null")


def current_branch():
    return sh("git", "rev-parse", "--abbrev-ref", "HEAD")


def this_repo():
    try:
        return repo_from_url(sh("git", "remote", "get-url", "origin"))
    except ValueError as e:
        sys.exit(str(e))


def open_pr(repo, branch):
    prs = gh(f"repos/{repo}/pulls?state=open&head={repo.split('/')[0]}:{branch}")
    return prs[0] if prs else None


def latest_run(repo, branch):
    runs = gh(f"repos/{repo}/actions/runs?branch={branch}&per_page=1")["workflow_runs"]
    return runs[0] if runs else None


def run_jobs(repo, run):
    jobs = gh(f"repos/{repo}/actions/runs/{run['id']}/jobs")["jobs"]
    return [(j["name"], j["conclusion"] or j["status"]) for j in jobs]


def tests_log(repo, run):
    """The log of the run's tests job (the game workflow's), where the stage check prints, once it ran."""
    jobs = gh(f"repos/{repo}/actions/runs/{run['id']}/jobs")["jobs"]
    tests = next((j for j in jobs if j["name"].split(" / ")[-1] == "tests" and j["conclusion"]), None)
    return sh("gh", "api", f"repos/{repo}/actions/jobs/{tests['id']}/logs", check=False) if tests else ""


# ---------- commands


def cmd_next(args):
    person = person_of(game_config())
    items = parse_progress(PROGRESS.read_text(), person)
    step = next_step(items)
    print(f"Next step: {step['id']} {step['text']} ({step['part']})" if step else "No open step of ours.")
    for item in waiting_on(items):
        print(f"Waiting on {person}: {item['text']} ({item['part']})")


def cmd_start(args):
    if sh("git", "status", "--porcelain"):
        sys.exit("The working tree has changes: commit or drop them first.")
    sh("git", "fetch", "-q", "origin", "main")
    # The step comes from PROGRESS.md as main has it: a step on an unmerged branch isn't started.
    step = next_step(parse_progress(sh("git", "show", f"origin/main:{PROGRESS}"), person_of(game_config())))
    if not step:
        sys.exit("No open step of ours on main: see `next`. Is the pull request that adds it merged?")
    branch = branch_name(step)
    sh("git", "checkout", "-q", "-B", branch, "origin/main")
    print(f"Step {step['id']}: {step['text']}\nBranch {branch}, from origin/main {sh('git', 'rev-parse', '--short', 'HEAD')}")


def cmd_pr(args):
    repo, branch = this_repo(), current_branch()
    pr = open_pr(repo, branch)
    if not pr:
        pr = gh(f"repos/{repo}/pulls", "-X", "POST", "-f", "base=main", "-f", f"head={branch}",
                "-f", f"title={args.title}", "-F", f"body=@{args.body_file}")
    print(pr["html_url"])


def cmd_status(args):
    repo, branch = this_repo(), args.branch or current_branch()
    run = latest_run(repo, branch)
    pr = open_pr(repo, branch)
    print(f"{repo}, branch {branch}")
    if run:
        print(f"CI run {run['html_url']} ({run['head_sha'][:7]}): {run['status']} {run['conclusion'] or ''}".rstrip())
        for name, result in run_jobs(repo, run):
            print(f"  {name}: {result}")
    else:
        print("CI: no run yet")
    if game_config():
        print(f"Dev build: {dev_url(repo, branch)}")
    print(f"Pull request: {pr['html_url'] if pr else 'none open'}")


def cmd_handover(args):
    repo, branch, game = this_repo(), current_branch(), game_config()
    items = parse_progress(PROGRESS.read_text(), person_of(game))
    step = next((i for i in items if i["id"] == args.step), None) if args.step else next_step(items)
    if not step:
        sys.exit(f"No step {args.step} in PROGRESS.md." if args.step else "No open step of ours: see `next`.")
    pr = open_pr(repo, branch)
    run = latest_run(repo, branch)
    log = tests_log(repo, run) if game and run else ""
    lines = brief_lines(log) + args.line
    print(handover(step, pr["html_url"] if pr else "none open", dev_url(repo, branch) if game else None,
                   run_jobs(repo, run) if run else [], lines, itch=game["page"] if game else None,
                   evaluator=evaluator_url(repo, run["id"]) if game and run else None,
                   milestone=milestone_line(log)))


def cmd_prod(args):
    """The newest run on main, its jobs, and the itch.io build its prod job reported."""
    repo, game = this_repo(), game_config()
    run = latest_run(repo, "main")
    if not run:
        sys.exit("No run on main yet.")
    print(f"main {run['head_sha'][:7]}: {run['head_commit']['message'].splitlines()[0]}")
    print(f"CI run {run['html_url']}: {run['status']} {run['conclusion'] or ''}".rstrip())
    jobs = gh(f"repos/{repo}/actions/runs/{run['id']}/jobs")["jobs"]
    for job in jobs:
        print(f"  {job['name']}: {job['conclusion'] or job['status']}")
    prod = next((j for j in jobs if is_prod_job(j["name"])), None)
    if prod and prod["conclusion"] == "success":
        log = sh("gh", "api", f"repos/{repo}/actions/jobs/{prod['id']}/logs", check=False)
        served = [ln.split("prod: ", 1)[1] for ln in log.splitlines() if "prod: " in ln and "serves" in ln]
        print(f"Prod: {served[-1] if served else 'pushed, but no serves line in the log'}")
        if served and not served[-1].endswith(run["head_sha"][:7]):
            sys.exit("Prod does not serve main's commit.")
    if not game:
        print("No game in this repo, so no dev build and no prod: main's run is the check.")
        return
    if not prod and run["status"] != "completed":
        print("Prod: not started yet; the run is still going. Run this again when it ends.")
    elif not prod:
        print("Prod: none in this run" + ("" if game["page"] else ": ludwright.json names no itch.io page"))
    print(f"Dev build of main: {dev_url(repo, 'main')}\nItch.io: {game['page'] or 'none'}")


def cmd_reject(args):
    """A dev build the person turned down, for one of the evaluator's reasons."""
    code, label = fingerprints.rejections()[args.reason]
    fingerprints.rejected(args.reason)
    print(f"Turned down: {label} ({args.reason}). It is recorded as a failure fingerprint, if this game shares them. "
          "Back to the step, with what the person said.")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("next")
    sub.add_parser("start")
    pr = sub.add_parser("pr")
    pr.add_argument("--title", required=True)
    pr.add_argument("--body-file", required=True)
    st = sub.add_parser("status")
    st.add_argument("--branch")
    ho = sub.add_parser("handover")
    ho.add_argument("--line", action="append", default=[], help="'built: text', 'missing: ...', 'broken: ...', 'not assessed: ...'")
    ho.add_argument("--step", help="step id, if not the next open one")
    sub.add_parser("prod")
    rj = sub.add_parser("reject", help="the person turned the dev build down")
    rj.add_argument("reason", choices=list(fingerprints.rejections()), help="the evaluator's reason they gave")
    args = p.parse_args(argv)
    {"next": cmd_next, "start": cmd_start, "pr": cmd_pr, "status": cmd_status,
     "handover": cmd_handover, "prod": cmd_prod, "reject": cmd_reject}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(fingerprints.run(main, "conductor", "conductor"))
