"""The conductor's mechanics: one PROGRESS.md step through branch, PR, dev link and prod.

Run from the repo root. Each command prints what it found; the conductor skill
(.agents/skills/conductor/SKILL.md) says when to run which.

    python3 tools/conductor.py next              the next step, and what waits on Harsh
    python3 tools/conductor.py start             a fresh branch for it from origin/main
    python3 tools/conductor.py pr --title T --body-file F
                                                 the branch's open pull request (opens one if none)
    python3 tools/conductor.py status            the branch's latest CI run, dev link and PR
    python3 tools/conductor.py handover --line "built: ..." [--line ...]
                                                 the message to post with the dev link
    python3 tools/conductor.py prod              after the merge: main's run for it, and the itch.io build

GitHub calls go through `gh api`, the only GitHub client this repo uses.
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = "hprewa/ludwright"
PAGES = "https://hprewa.github.io/ludwright"
PROGRESS = Path("PROGRESS.md")
ITEM = re.compile(r"^- \[( |x)\] (.*)$")
STEP_ID = re.compile(r"^(\d+\.\d+[a-z]?) (.*)$")
MARKS = ("built", "missing", "broken", "not assessed")


# ---------- PROGRESS.md


def parse_progress(text):
    """Every checklist item: {part, id, text, done, harsh}. Items naming Harsh are his to do."""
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
            "harsh": "Harsh" in body,
        })
    return items


def next_step(items):
    """The first open step that is ours (has an id and is not Harsh's), or None."""
    for item in items:
        if not item["done"] and item["id"] and not item["harsh"]:
            return item
    return None


def waiting_on_harsh(items):
    return [i for i in items if not i["done"] and i["harsh"]]


def branch_name(item):
    words = re.findall(r"[a-z0-9]+", item["text"].lower())[:4]
    return f"claude/part{item['id'].replace('.', '-')}-{'-'.join(words)}"


def dev_url(branch):
    return f"{PAGES}/dev/{re.sub(r'[^A-Za-z0-9._-]', '-', branch)}/"


def is_prod_job(name):
    """The prod job, also inside the game workflow, where GitHub names it 'game / prod'."""
    return name.split(" / ")[-1] == "prod"


def itch_page():
    """The itch.io page ludwright.json names (tools/game.py reads it)."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from game import load
    return load(".")["page"] or "none: ludwright.json names no itch.io page"


def handover(step, pr_url, dev, ci, lines):
    """The message posted with the dev link. `lines` are 'mark: text', mark one of MARKS."""
    out = [f"**Step {step['id']}: {step['text']}**", "", f"- Dev build: {dev}", f"- Pull request: {pr_url}"]
    out.append("- CI: " + (", ".join(f"{name} {result}" for name, result in ci) if ci else "no run yet"))
    out += ["", "| Check | State |", "| --- | --- |"]
    for line in lines:
        mark, _, text = line.partition(":")
        mark = mark.strip().lower()
        if mark not in MARKS:
            raise ValueError(f"mark must be one of {', '.join(MARKS)}: {line!r}")
        out.append(f"| {text.strip()} | {mark} |")
    out += ["", "Not yet played by a person.", "",
            "Play the dev build. Merging the pull request is your approval: it publishes prod to itch.io."]
    return "\n".join(out)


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


def open_pr(branch):
    owner = REPO.split("/")[0]
    prs = gh(f"repos/{REPO}/pulls?state=open&head={owner}:{branch}")
    return prs[0] if prs else None


def latest_run(branch):
    runs = gh(f"repos/{REPO}/actions/runs?branch={branch}&per_page=1")["workflow_runs"]
    return runs[0] if runs else None


def run_jobs(run):
    jobs = gh(f"repos/{REPO}/actions/runs/{run['id']}/jobs")["jobs"]
    return [(j["name"], j["conclusion"] or j["status"]) for j in jobs]


# ---------- commands


def cmd_next(args):
    items = parse_progress(PROGRESS.read_text())
    step = next_step(items)
    print(f"Next step: {step['id']} {step['text']} ({step['part']})" if step else "No open step of ours.")
    for item in waiting_on_harsh(items):
        print(f"Waiting on Harsh: {item['text']} ({item['part']})")


def cmd_start(args):
    step = next_step(parse_progress(PROGRESS.read_text()))
    if not step:
        sys.exit("No open step of ours: see `next`.")
    if sh("git", "status", "--porcelain"):
        sys.exit("The working tree has changes: commit or drop them first.")
    sh("git", "fetch", "-q", "origin", "main")
    branch = branch_name(step)
    sh("git", "checkout", "-q", "-B", branch, "origin/main")
    print(f"Step {step['id']}: {step['text']}\nBranch {branch}, from origin/main {sh('git', 'rev-parse', '--short', 'HEAD')}")


def cmd_pr(args):
    branch = current_branch()
    pr = open_pr(branch)
    if not pr:
        pr = gh(f"repos/{REPO}/pulls", "-X", "POST", "-f", "base=main", "-f", f"head={branch}",
                "-f", f"title={args.title}", "-F", f"body=@{args.body_file}")
    print(pr["html_url"])


def cmd_status(args):
    branch = args.branch or current_branch()
    run = latest_run(branch)
    pr = open_pr(branch)
    print(f"Branch {branch}")
    if run:
        print(f"CI run {run['html_url']} ({run['head_sha'][:7]}): {run['status']} {run['conclusion'] or ''}".rstrip())
        for name, result in run_jobs(run):
            print(f"  {name}: {result}")
    else:
        print("CI: no run yet")
    print(f"Dev build: {dev_url(branch)}")
    print(f"Pull request: {pr['html_url'] if pr else 'none open'}")


def cmd_handover(args):
    step = next_step(parse_progress(PROGRESS.read_text()))
    if args.step:
        step = next(i for i in parse_progress(PROGRESS.read_text()) if i["id"] == args.step)
    branch = current_branch()
    pr = open_pr(branch)
    run = latest_run(branch)
    print(handover(step, pr["html_url"] if pr else "none open", dev_url(branch),
                   run_jobs(run) if run else [], args.line))


def cmd_prod(args):
    """The newest run on main, its jobs, and the itch.io build its prod job reported."""
    run = latest_run("main")
    if not run:
        sys.exit("No run on main yet.")
    print(f"main {run['head_sha'][:7]}: {run['head_commit']['message'].splitlines()[0]}")
    print(f"CI run {run['html_url']}: {run['status']} {run['conclusion'] or ''}".rstrip())
    jobs = gh(f"repos/{REPO}/actions/runs/{run['id']}/jobs")["jobs"]
    for job in jobs:
        print(f"  {job['name']}: {job['conclusion'] or job['status']}")
    prod = next((j for j in jobs if is_prod_job(j["name"])), None)
    if prod and prod["conclusion"] == "success":
        log = sh("gh", "api", f"repos/{REPO}/actions/jobs/{prod['id']}/logs", check=False)
        served = [ln.split("prod: ", 1)[1] for ln in log.splitlines() if "prod: " in ln and "serves" in ln]
        print(f"Prod: {served[-1] if served else 'pushed, but no serves line in the log'}")
        if served and not served[-1].endswith(run["head_sha"][:7]):
            sys.exit("Prod does not serve main's commit.")
    print(f"Dev build of main: {dev_url('main')}\nItch.io: {itch_page()}")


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
    args = p.parse_args(argv)
    {"next": cmd_next, "start": cmd_start, "pr": cmd_pr, "status": cmd_status,
     "handover": cmd_handover, "prod": cmd_prod}[args.cmd](args)


if __name__ == "__main__":
    main()
