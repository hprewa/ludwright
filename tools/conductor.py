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
    python3 .ludwright/tools/conductor.py update in a game repo, when the person says "update Ludwright":
                                                 both pins, the workflows' and .ludwright/'s, moved to
                                                 Ludwright's newest commit on a branch of their own,
                                                 with the starter's workflows the game lacks

The person is who approves each step by merging it: in a game repo, the handle its ludwright.json
names ("person", which onboarding writes); in Ludwright's own repo, and game repos made before
onboarding, Harsh. PROGRESS.md's items that name the person are theirs to do.

GitHub calls go through `gh api`, the only GitHub client this repo uses.
"""

import argparse
import json
import os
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
UPDATE_BRANCH = re.compile(r"claude/update-ludwright-([0-9a-f]{7,40})")
UPDATING = "LUDWRIGHT_UPDATE_TO"  # set for the newest Ludwright's conductor, which makes the update
TOKEN = re.compile(r"\{\{([A-Z0-9]+)\}\}")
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


def dev_links(repo, branch, game, run_id, private):
    """The card's dev build and this run in the evaluator, as (dev, evaluator, why there's none): GitHub
    Pages, from a public repo; a private repo's restricted itch.io page (ludwright.json's "dev_itch"),
    whose front page links both; or, from a private repo with no such page, neither, since Pages is public
    whatever the repo's visibility (.github/workflows/game.yml)."""
    if game["dev_page"]:
        return (f"{game['dev_page']}, restricted: its front page links the dev build and this run in the evaluator",
                None, None)
    if private:
        return None, None, ("the repo is private, and ludwright.json names no restricted itch.io page for its dev "
                            "builds (dev_itch): the onboarding skill's handoff \"Keep the repo private\"")
    return dev_url(repo, branch), evaluator_url(repo, run_id) if run_id else None, None


def dev_line(repo, branch, game, private):
    """Where the branch's dev build went, for `status`, as the handover card says (dev_links)."""
    dev, _, no_dev = dev_links(repo, branch, game, None, private)
    return f"Dev build: {dev}" if dev else f"Dev build: none, since {no_dev}"


def main_dev_line(repo, game, private):
    """Where main's dev build went, for `prod`: GitHub Pages, from a public repo; a private repo's restricted
    itch.io page, which holds the newest run of any branch; or nowhere."""
    if game["dev_page"]:
        return (f"Dev builds: {game['dev_page']}, restricted; it holds the newest run of any branch, "
                "main's until another branch's run replaces it")
    if private:
        return ("Dev build of main: none, since the repo is private and ludwright.json names no restricted itch.io "
                "page (dev_itch): the onboarding skill's handoff \"Keep the repo private\"")
    return f"Dev build of main: {dev_url(repo, 'main')}"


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


def handover(step, pr_url, dev, ci, lines, itch=None, evaluator=None, milestone=None, no_dev=None):
    """The message posted when a step is ready. `lines` are 'mark: text', mark one of MARKS.
    `dev` is the dev link, None in a repo with no game, or in a game repo whose dev builds aren't
    published, which `no_dev` says why; `itch` the prod page, if any; `evaluator` the run's page in
    the evaluator, in a game repo."""
    out = [f"**Step {step['id']}: {step['text']}**" if step["id"] else f"**{step['text']}**", ""]
    if dev:
        out.append(f"- Dev build: {dev}")
    elif no_dev:
        out.append(f"- Dev build: none: {no_dev}")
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


def update_step(branch):
    """The card's heading for the branch `update` made, which is no PROGRESS.md step; None for any other branch."""
    m = UPDATE_BRANCH.fullmatch(branch)
    return {"id": None, "text": f"Update Ludwright to {m[1]}"} if m else None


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


def is_private(repo):
    """Whether GitHub says the repo is private; not when gh can't say."""
    return sh("gh", "api", f"repos/{repo}", "--jq", ".private", check=False) == "true"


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
    game = game_config()
    if game:
        print(dev_line(repo, branch, game, private=not game["dev_page"] and is_private(repo)))
    print(f"Pull request: {pr['html_url'] if pr else 'none open'}")


def cmd_handover(args):
    repo, branch, game = this_repo(), current_branch(), game_config()
    items = parse_progress(PROGRESS.read_text(), person_of(game))
    step = next((i for i in items if i["id"] == args.step), None) if args.step else (
        update_step(branch) or next_step(items))
    if not step:
        sys.exit(f"No step {args.step} in PROGRESS.md." if args.step else "No open step of ours: see `next`.")
    pr = open_pr(repo, branch)
    run = latest_run(repo, branch)
    log = tests_log(repo, run) if game and run else ""
    lines = brief_lines(log) + args.line
    dev, evaluator, no_dev = dev_links(repo, branch, game, run["id"] if run else None,
                                       private=not game["dev_page"] and is_private(repo)) if game else (None, None, None)
    print(handover(step, pr["html_url"] if pr else "none open", dev, run_jobs(repo, run) if run else [], lines,
                   itch=game["page"] if game else None, evaluator=evaluator, milestone=milestone_line(log), no_dev=no_dev))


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
    print(main_dev_line(repo, game, private=not game["dev_page"] and is_private(repo)))
    print(f"Itch.io: {game['page'] or 'none'}")


def cmd_reject(args):
    """A dev build the person turned down, for one of the evaluator's reasons."""
    code, label = fingerprints.rejections()[args.reason]
    fingerprints.rejected(args.reason)
    print(f"Turned down: {label} ({args.reason}). It is recorded as a failure fingerprint, if this game shares them. "
          "Back to the step, with what the person said.")


def cmd_update(args):
    """Moves a game to Ludwright's newest commit on main: its workflows' pins, on a branch of their own, and
    .ludwright/. Ludwright's newest conductor makes the change, so the game gets what that Ludwright's starter
    has: the pinned one checks .ludwright/ out at the newest commit, then hands over to the conductor there."""
    from tools import upstream

    if not Path("ludwright.json").is_file():
        sys.exit("update runs in a game repo, from its root: one with a ludwright.json.")
    if sh("git", "status", "--porcelain"):
        sys.exit("The working tree has changes: commit or drop them before updating Ludwright.")
    clone = Path(".ludwright")
    if clone.is_symlink():
        sys.exit(f".ludwright/ is a link to {os.readlink(clone)}, not a clone: update moves a clone of Ludwright. "
                 "Clone it instead (the game's README.md, \"Run the tests\").")
    if not (clone / ".git").exists():
        sys.exit("there's no .ludwright/ here, a clone of Ludwright: set it up at the pinned commit (the game's "
                 "README.md, \"Run the tests\"), then run this again.")
    target = os.environ.get(UPDATING)
    if not target:
        try:
            target = upstream.newest_main(clone)
        except upstream.UpstreamError as e:
            sys.exit(f"Couldn't fetch Ludwright's main into .ludwright/: {e}")
        sh("git", "-C", str(clone), "checkout", "-q", "--detach", target)
        os.execve(sys.executable, [sys.executable, str(clone / "tools" / "conductor.py"), "update"],
                  {**os.environ, UPDATING: target})
    sh("git", "fetch", "-q", "origin", "main")
    names = [n for n in sh("git", "ls-tree", "--name-only", "origin/main", f"{upstream.WORKFLOWS.as_posix()}/").split()
             if n.endswith((".yml", ".yaml"))]
    try:
        repo, pin, files = upstream.read_pins({Path(n).name: sh("git", "show", f"origin/main:{n}") for n in names})
    except upstream.UpstreamError as e:
        sys.exit(str(e))
    if all(commit == target for commits in files.values() for commit in commits):
        print(f"Ludwright is up to date: this game pins {target[:7]}, Ludwright's newest commit.")
        return
    branch = f"claude/update-ludwright-{target[:7]}"
    sh("git", "checkout", "-q", "-B", branch, "origin/main")
    workflows, called = Path(upstream.WORKFLOWS), {w for _, w, _ in upstream.PIN.findall(
        "\n".join(p.read_text(encoding="utf-8") for p in Path(upstream.WORKFLOWS).glob("*.y*ml")))}
    moved, added = [], []
    for name in files:
        path = workflows / name
        text = path.read_text(encoding="utf-8")
        new = re.sub(rf"(uses:[ \t]*{re.escape(repo)}/\.github/workflows/[\w.-]+\.ya?ml@)[0-9a-f]{{40}}",
                     lambda m: m[1] + target, text)
        if new != text:
            path.write_text(new, encoding="utf-8")
            moved.append(name)
    starter = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "starter" / ".github" / "workflows"
    for template in sorted(starter.glob("*.yml.in")):
        text = template.read_text(encoding="utf-8")
        calls = {w for _, w, _ in upstream.PIN.findall(
            TOKEN.sub(lambda m: {"LUDWRIGHT": repo, "PIN": "0" * 40}.get(m[1], m[0]), text))}
        if calls <= called:
            continue  # the game already calls what this workflow calls
        unknown = set(TOKEN.findall(text)) - {"LUDWRIGHT", "PIN"}
        if unknown:
            sys.exit(f"Ludwright's starter has {template.name}, with {', '.join(sorted(unknown))}, which update can't fill.")
        (workflows / template.name[:-3]).write_text(TOKEN.sub(lambda m: {"LUDWRIGHT": repo, "PIN": target}[m[1]], text),
                                                    encoding="utf-8")
        added.append(template.name[:-3])
    on_main = subprocess.run(["git", "-C", str(clone), "merge-base", "--is-ancestor", pin, target],
                             capture_output=True).returncode == 0
    changes = upstream.what_changed(clone, pin, target) if on_main else []
    lines = [upstream.change_line(repo, c, markdown=False) for c in changes]
    compare = f"https://github.com/{repo}/compare/{pin}...{target}"
    sh("git", "add", "--", *[str(workflows / n) for n in moved + added])
    sh("git", "commit", "-q", "-m", f"Update Ludwright to {target[:7]}", "-m",
       f"From {pin[:7]}: {len(changes)} change{'s' * (len(changes) != 1)} in Ludwright ({compare})."
       + ("\n\n" + "\n".join(lines) if lines else "")
       + (f"\n\nAdds {', '.join(added)}, from Ludwright's starter." if added else ""))
    where = [f".github/workflows/{n}" for n in moved] + [f".github/workflows/{n}, new" for n in added]
    print(f"Branch {branch}, from origin/main {sh('git', 'rev-parse', '--short', 'origin/main')}, with one commit: "
          f"Ludwright {pin[:7]} to {target[:7]} in {', '.join(where)}. .ludwright/ is at {target[:7]}.")
    if "ludwright-update.yml" in added:
        print("ludwright-update.yml is the weekly check that opens an issue when Ludwright has updates.")
    print(f"What changed in Ludwright ({len(changes)}):" if on_main else
          f"The game pinned {pin[:7]}, which isn't on Ludwright's main, so this moves it to main.")
    for line in lines:
        print(line)
    print(f"Every change: {compare}")
    print("Next, as for any step: run the tests with the newer .ludwright/ (game.py test), push the branch, open its "
          "pull request (conductor.py pr), and once CI passes, hand over the dev build. Merging it approves the "
          "update; reverting that merge rolls it back.")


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
    sub.add_parser("update", help="in a game repo: Ludwright's newest commit, on a branch of its own")
    rj = sub.add_parser("reject", help="the person turned the dev build down")
    rj.add_argument("reason", choices=list(fingerprints.rejections()), help="the evaluator's reason they gave")
    args = p.parse_args(argv)
    {"next": cmd_next, "start": cmd_start, "pr": cmd_pr, "status": cmd_status,
     "handover": cmd_handover, "prod": cmd_prod, "reject": cmd_reject, "update": cmd_update}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(fingerprints.run(main, "conductor", "conductor"))
