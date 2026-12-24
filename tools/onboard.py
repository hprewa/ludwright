"""Onboarding (stage 0): the person's choices and GitHub account, the game's repo, its first files,
the branch its dev builds go to, and the check that says what is set up and what is still missing.

The first three run before the game's repo exists, from Ludwright's own clone in
~/.ludwright-local/ludwright; the rest from the root of a clone of the game's repo, with Ludwright
cloned into .ludwright/ inside it. The onboarding skill (.agents/skills/onboarding/SKILL.md) says
when to run which, and hands off to the person what only they can do. A failure each finds is a
failure fingerprint (tools/fingerprints.py), shared only once the choices are on disk and say so.

    python3 ~/.ludwright-local/ludwright/tools/onboard.py choices [--choice NAME=OPTION ...]
        the developer choices from onboarding's card, each at its default unless --choice says
        otherwise, written to ~/.ludwright-local/choices.json, where `files` reads them
    python3 ~/.ludwright-local/ludwright/tools/onboard.py github
        gh, GitHub's CLI, installed and signed in: the account the agent works as
    python3 ~/.ludwright-local/ludwright/tools/onboard.py repo NAME
        the game's repo on GitHub, made public with a README if it isn't there yet
    python3 .ludwright/tools/onboard.py files --name "Moon Garden" --person pixelfox [--choice NAME=OPTION ...]
                                       [--licence MIT|none]
        the repo's first files, from Ludwright's starter (tests/fixtures/starter/): the project files,
        ludwright.json with the person and their developer choices (those `choices` wrote, or each at
        its default, unless --choice says otherwise), CI calling Ludwright's game workflow at this
        Ludwright's commit, and a
        hello world with its test. Writes over nothing but the README.md GitHub made.
    python3 .ludwright/tools/onboard.py pages
        the gh-pages branch, where CI publishes the dev builds, and GitHub Pages on from it; when
        GitHub won't let this agent turn Pages on, it says where the person does
    python3 .ludwright/tools/onboard.py check [ITEM ...]
        the nine things onboarding sets up, each done, missing or not checked; exit 0 when all
        are done, with itch.io serving main's newest commit. With ITEMs (config, files, ci, public,
        pages, ruleset, itch, secret, prod), only those: a check of what a handoff just did

GitHub calls go through `gh api`, as the conductor's do.
"""

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
if str(LUDWRIGHT) not in sys.path:
    sys.path.insert(0, str(LUDWRIGHT))

from tools import fingerprints  # noqa: E402
from tools.conductor import repo_from_url  # noqa: E402
from tools.game import CHOICES, CONFIG, SHARE, ConfigError, _choices, _person, chosen, load  # noqa: E402
from tools.gates import required_checks, ruleset_problems  # noqa: E402

STARTER = LUDWRIGHT / "tests" / "fixtures" / "starter"
TOKEN = re.compile(r"\{\{([A-Z0-9]+)\}\}")
NAME = re.compile(r'^[^"\\\x00-\x1f\x7f]{1,60}$')
LICENCES = {"MIT": "MIT: see LICENSE.",
            "none": "All rights reserved: {person} hasn't chosen a licence for {name}, so its code and art are "
                    "theirs alone: reading them here gives no right to use them."}
PROJECT_FILES = ("README.md", "AGENTS.md", "CLAUDE.md", "PLAN.md", "PROGRESS.md", "DECISIONS.md", ".gitignore")
CI_FILE = ".github/workflows/ludwright.yml"
USES = re.compile(r"^[ \t]*uses:[ \t]*([\w.-]+/[\w.-]+)/\.github/workflows/game\.yml@([0-9a-f]{40})[ \t]*$", re.M)
SECRET = "BUTLER_API_KEY: ${{ secrets.BUTLER_API_KEY }}"
GH_STATUS = re.compile(r"\(HTTP (\d{3})\)")
REPO_NAME = re.compile(r"^(?:[A-Za-z0-9][A-Za-z0-9-]{0,38}/)?[A-Za-z0-9._-]{1,100}$")
ITEMS = ("config", "files", "ci", "public", "pages", "ruleset", "itch", "secret", "prod")
SHARING = ("Ludwright shares anonymous failure fingerprints, which hold no personal data, to improve itself; "
           'say "turn off sharing" to stop it.')


def fail(message):
    sys.exit(message)


def git(*args, stdin=None, where="."):
    """git's output, stripped; CalledProcessError when it fails."""
    return subprocess.run(["git", *args], cwd=where, input=stdin, capture_output=True, text=True,
                          check=True).stdout.strip()


def gh(path, *args, raw=False):
    """GitHub's answer to `gh api PATH ARGS`: (status, body). The status is 200 when GitHub said yes,
    its HTTP code when it said no, or None when gh didn't ask it (not installed, or not signed in),
    with what gh said as the body. The body is parsed from JSON, unless raw."""
    try:
        out = subprocess.run(["gh", "api", path, *args], capture_output=True, text=True)
    except FileNotFoundError:
        return None, "gh, GitHub's CLI, isn't installed"
    if out.returncode == 0:
        return 200, out.stdout if raw else json.loads(out.stdout or "null")
    said = out.stderr.strip() or out.stdout.strip() or "gh failed"
    m = GH_STATUS.search(said)
    return (int(m[1]), said) if m else (None, said.splitlines()[0])


def handoff(title):
    """Where the person's steps for what the agent can't do are: the onboarding skill's handoff `title`."""
    return f'hand it off, as the onboarding skill\'s handoffs.md says ("{title}")'


def why(status, body):
    """Why GitHub didn't answer, in a few words."""
    return f"HTTP {status}" if status else body


def game_repo():
    """The game's repo on GitHub, owner/name, from the origin of the clone this runs in."""
    try:
        top = git("rev-parse", "--show-toplevel")
        url = git("remote", "get-url", "origin")
    except subprocess.CalledProcessError:
        fail("This repo has no origin: clone the game's repo from GitHub, and run this in the clone's root.")
    if Path(top).resolve() != Path.cwd().resolve():
        fail(f"Run this from the root of the game's repo, {top}.")
    try:
        return repo_from_url(url)
    except ValueError as e:
        fail(str(e))


def this_ludwright():
    """This Ludwright's repo on GitHub and its commit: (owner/name, the commit's 40 characters). Its clone
    is trusted for these reads whoever owns it, as gates.py's are, since CI's containers run git as root
    on a checkout another user owns."""
    try:
        url = git("-c", "safe.directory=*", "remote", "get-url", "origin", where=LUDWRIGHT)
        return repo_from_url(url), git("-c", "safe.directory=*", "rev-parse", "HEAD", where=LUDWRIGHT)
    except subprocess.CalledProcessError as e:
        why = f"git says: {e.stderr.strip() or 'it failed'}"
    except ValueError as e:
        why = f"its origin is {e}"
    fail(f"Ludwright in {LUDWRIGHT} must be a clone of its GitHub repo, and {why}. Clone it into "
         ".ludwright/: git clone https://github.com/hprewa/ludwright .ludwright")


def pages_url(repo):
    owner, name = repo.split("/")
    return f"https://{owner.lower()}.github.io/{name}/"


# ---------- before the repo: the card's choices, GitHub, and the repo


def parse_choices(pairs, start):
    """`start`, with each NAME=OPTION in `pairs`: all ten checked, or the run stops saying what's wrong."""
    choices = dict(start)
    for pair in pairs:
        name, equals, option = pair.partition("=")
        if not equals:
            fail(f"--choice takes NAME=OPTION, like guidance=brief, not {pair!r}")
        choices[name.strip()] = option.strip()
    try:
        return _choices(choices)
    except ConfigError as e:
        fail(str(e))


def defaults():
    return {name: options[0] for name, (options, _) in CHOICES.items()}


def card_file():
    return fingerprints.local() / "choices.json"


def card():
    """The choices onboarding's card wrote on this machine, each one it didn't name at its default."""
    try:
        saved = json.loads(card_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defaults()
    return {**defaults(), **{k: v for k, v in saved.items() if k in CHOICES}} if isinstance(saved, dict) else defaults()


def cmd_choices(args):
    choices = parse_choices(args.choice, defaults())
    card_file().parent.mkdir(parents=True, exist_ok=True)
    card_file().write_text(json.dumps(choices, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote the developer choices to ~/.ludwright-local/choices.json: {chosen(choices)}. `onboard.py files` "
          "writes them into the game's ludwright.json.")
    print("Sharing fingerprints is on: " + SHARING if choices[SHARE] == "on" else
          "Sharing fingerprints is off: nothing is recorded or sent.")
    return 0


def cmd_github(args):
    if shutil.which("gh") is None:
        fail("gh, GitHub's CLI, isn't installed: install it (Windows: winget install --id GitHub.cli; macOS: brew "
             "install gh; Linux: https://github.com/cli/cli#installation), then run this again")
    status, body = gh("user")
    if status is None or status == 401:
        fail(f"gh isn't signed in to GitHub: {handoff('Sign the agent in to GitHub')}")
    if status != 200 or not isinstance(body, dict) or not body.get("login"):
        fail(f"gh is signed in, but GitHub didn't say which account ({why(status, body)}): an agent in the cloud "
             f"works through its own GitHub app instead: {handoff('Sign the agent in to GitHub')}")
    login, number = body["login"], body.get("id")
    print(f"gh is signed in to GitHub as {login}." + (
        f" In the game's repo, commits go as the person's handle, with GitHub's private address for this account: "
        f"git config user.email {number}+{login}@users.noreply.github.com" if number else ""))
    return 0


def cmd_repo(args):
    if not REPO_NAME.match(args.name):
        fail(f"The repo's name is {args.name!r}, but GitHub takes letters, digits, ., - and _, like moon-garden")
    owner, _, name = args.name.rpartition("/")
    status, body = gh("user")
    login = body.get("login") if status == 200 and isinstance(body, dict) else None
    if not owner and not login:
        fail(f"GitHub didn't show the repo {name}: gh can't say which account it is "
             "(python3 ~/.ludwright-local/ludwright/tools/onboard.py github says why)")
    repo = f"{owner or login}/{name}"
    status, body = gh(f"repos/{repo}")
    made = False
    if status == 404:
        # In the person's own account, or in an organization they named.
        where = "user/repos" if (owner or login) == login else f"orgs/{owner}/repos"
        status, body = gh(where, "-X", "POST", "-f", f"name={name}", "-F", "private=false", "-F", "auto_init=true")
        if status not in (200, 201):
            hand = handoff("Make the game's repo")
            fail(f"GitHub didn't make the repo {repo} ({why(status, body)}): {hand}")
        made = True
    elif status != 200:
        fail(f"GitHub didn't show the repo {repo} ({why(status, body)})")
    private = body.get("private")
    print(f"{'Made' if made else 'Found'} the repo {repo}, {'private' if private else 'public'}: "
          f"https://github.com/{repo}." + (
              " Kept private, it takes GitHub Pro, and its dev builds go to a restricted itch.io page, since GitHub "
              f"Pages is public whatever the repo's visibility: {handoff('Keep the repo private')}. Or, to make it "
              f"public: {handoff('Make the repo public')}." if private else "")
          + f" Next: gh repo clone {repo}, and work in the clone from here on.")
    return 0


# ---------- files: the repo's first files, from the starter


def starter(licence):
    """The starter's files: (its path in the starter, its path in the game repo)."""
    files = []
    for path in sorted(STARTER.rglob("*")):
        rel = path.relative_to(STARTER)
        if not path.is_file() or ".godot" in rel.parts:
            continue
        target = rel.as_posix()
        if target.endswith(".in"):
            target = target[:-3]
            target = ".gitignore" if target == "gitignore" else target
        if target == "LICENSE" and licence == "none":
            continue
        files.append((path, target))
    return files


def githubs_readme(path):
    """Whether README.md is the one GitHub makes with a new repo: the repo's name as a heading, and
    maybe its description."""
    lines = [line for line in path.read_text(encoding="utf-8", errors="replace").splitlines() if line.strip()]
    return 1 <= len(lines) <= 2 and lines[0].startswith("# ")


def render(source, target, values, name, person, choices):
    """The text of one of the game repo's first files."""
    text = source.read_text(encoding="utf-8")
    if source.suffix == ".in":
        unknown = sorted(set(TOKEN.findall(text)) - set(values))
        if unknown:
            fail(f"Ludwright's starter has {source.name}, with tokens onboard.py doesn't fill: {', '.join(unknown)}")
        text = TOKEN.sub(lambda m: values[m[1]], text)
    if target == "game/project.godot":
        text = re.sub(r'^config/name=".*"$', lambda _: f'config/name="{name}"', text, flags=re.M)
    if target == CONFIG:
        text = json.dumps({**json.loads(text), "person": person, "choices": choices}, indent=2) + "\n"
    return text


def cmd_files(args):
    repo = game_repo()
    if not NAME.match(args.name) or args.name != args.name.strip():
        fail(f'--name is the game\'s name, on one line, as players will see it, without " or \\: like "Moon Garden", '
             f"not {args.name!r}")
    choices = parse_choices(args.choice, card())
    try:
        person = _person(args.person)
    except ConfigError as e:
        fail(str(e))
    files = starter(args.licence)
    there = [target for _, target in files if Path(target).exists()
             and not (target == "README.md" and githubs_readme(Path(target)))]
    if there:
        fail(f"This repo already has {', '.join(there)}: onboard.py files starts a new game repo, and writes over "
             "nothing but GitHub's README.md.")
    ludwright, pin = this_ludwright()
    now = datetime.now(timezone.utc)
    values = {"GAME": args.name, "PERSON": person, "REPO": repo, "PAGES": pages_url(repo), "LUDWRIGHT": ludwright,
              "PIN": pin, "PIN7": pin[:7], "DATE": now.strftime("%Y-%m-%d"), "YEAR": str(now.year),
              "CHOICES": "; ".join(f"{name}: {option}" for name, option in choices.items()),
              "LICENCE": LICENCES[args.licence].format(person=person, name=args.name)}
    for source, target in files:
        path = Path(target)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(render(source, target, values, args.name, person, choices).encode("utf-8"))
    print(f"Wrote {args.name}'s first {len(files)} files, for {person} ({repo}), from Ludwright's starter at "
          f"{pin[:7]}.\nNext: python3 .ludwright/tools/game.py check, then game.py test.")
    return 0


# ---------- pages: the dev builds' branch, and GitHub Pages on from it

PLACEHOLDER = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Dev builds</title></head>
<body><h1>Dev builds</h1><p>Dev builds appear here after the first CI run.</p></body></html>
"""


def cmd_pages(args):
    repo = game_repo()
    status, body = gh(f"repos/{repo}")
    if status == 200 and body.get("private"):
        fail(f"{repo} is private, and GitHub Pages would publish its dev builds to everyone, whatever the repo's "
             f"visibility: {handoff('Keep the repo private')}, which sends them to a restricted itch.io page instead.")
    if git("ls-remote", "--heads", "origin", "gh-pages"):
        print("The gh-pages branch is there already.")
    else:
        try:
            index = git("hash-object", "-w", "--stdin", stdin=PLACEHOLDER)
            empty = git("hash-object", "-w", "--stdin", stdin="")
            tree = git("mktree", stdin=f"100644 blob {empty}\t.nojekyll\n100644 blob {index}\tindex.html\n")
            commit = git("commit-tree", tree, "-m", "Start gh-pages, where CI publishes the dev builds")
            git("push", "-q", "origin", f"{commit}:refs/heads/gh-pages")
        except subprocess.CalledProcessError as e:
            fail(f"Couldn't start the gh-pages branch: {e.stderr.strip()}")
        print("Pushed the gh-pages branch, where CI publishes the dev builds.")
    status, body = gh(f"repos/{repo}/pages")
    if status == 200:
        source = body.get("source") or {}
        if (source.get("branch"), source.get("path")) == ("gh-pages", "/"):
            print(f"GitHub Pages is on, from gh-pages: {body.get('html_url') or pages_url(repo)}")
            return 0
        problem = f"GitHub Pages is on, but from {source.get('branch')} {source.get('path')}, not gh-pages /"
    else:
        if status == 404:
            status, body = gh(f"repos/{repo}/pages", "-X", "POST", "-f", "source[branch]=gh-pages",
                              "-f", "source[path]=/")
            if status == 200:
                print(f"GitHub Pages is on, from gh-pages: {(body or {}).get('html_url') or pages_url(repo)}")
                return 0
        problem = f"GitHub didn't let this agent turn Pages on ({why(status, body)})"
    print(f"{problem}: {handoff('Turn on GitHub Pages')}: https://github.com/{repo}/settings/pages")
    fingerprints.found([problem])
    return 1


# ---------- check: what onboarding set up, and what is missing


def config_item():
    try:
        config = load(".")
    except ConfigError as e:
        return None, ("missing", str(e))
    if config["person"] is None:
        return config, ("missing", f"{CONFIG} names nobody: onboard.py files writes the person and their choices")
    if config["choices"] is None:
        return config, ("missing", f"{CONFIG} has no developer choices: onboard.py files writes them, all ten")
    return config, ("done", f"{CONFIG} names {config['person']}, and their choices: {chosen(config['choices'])}")


def files_item():
    missing = [name for name in PROJECT_FILES if not Path(name).is_file()]
    if missing:
        return "missing", f"the project files: no {', '.join(missing)}"
    return "done", f"the project files: {', '.join(PROJECT_FILES)}"


def ci_item():
    path = Path(CI_FILE)
    if not path.is_file():
        return "missing", f"CI: no {CI_FILE}: onboard.py files writes it"
    text = path.read_text(encoding="utf-8")
    uses = USES.search(text)
    if not uses:
        return "missing", (f"CI: {CI_FILE} doesn't call Ludwright's game workflow at a commit: its job says "
                           "uses: <Ludwright's repo>/.github/workflows/game.yml@<the commit, all 40 characters>")
    if SECRET not in text:
        return "missing", (f"CI: {CI_FILE} doesn't pass the BUTLER_API_KEY secret to Ludwright's game workflow, "
                           f"so prod can't push to itch.io: under secrets, {SECRET}")
    return "done", f"CI calls Ludwright's game workflow ({uses[1]}) at {uses[2][:7]}, with the BUTLER_API_KEY secret"


def public_item(repo, status, body, config):
    if status != 200:
        return "not checked", f"the repo, {repo}: GitHub didn't answer ({why(status, body)})"
    if body.get("private") and config and config["dev_page"]:
        return "done", (f"the repo, {repo}, is private: its dev builds and runs go to the restricted itch.io page "
                        f"{config['dev_page']}")
    if body.get("private"):
        return "missing", (f"the repo, {repo}, is private, and {CONFIG} names no restricted itch.io page for its dev "
                           "builds (dev_itch), since GitHub Pages is public whatever the repo's visibility: "
                           f"{handoff('Keep the repo private')}, or {handoff('Make the repo public')}")
    return "done", f"the repo, {repo}, is public"


def main_run(repo, main):
    """main's newest CI run and its jobs: (run, jobs, None), or (run or None, [], (state, why not))."""
    status, body = gh(f"repos/{repo}/actions/runs?branch={main}&per_page=1")
    if status != 200:
        return None, [], ("not checked", f"GitHub didn't answer ({why(status, body)})")
    runs = body.get("workflow_runs") or []
    if not runs:
        return None, [], ("missing", f"{main} has no CI run yet")
    status, body = gh(f"repos/{repo}/actions/runs/{runs[0]['id']}/jobs")
    if status != 200:
        return runs[0], [], ("not checked", f"GitHub didn't list the jobs of {main}'s newest run "
                                            f"({why(status, body)})")
    return runs[0], body.get("jobs") or [], None


def job(jobs, name):
    """The run's job of the game workflow called `name`, which GitHub calls 'game / <name>'."""
    return next((j for j in jobs if j["name"].split(" / ")[-1] == name), None)


def pages_item(repo, main, run, jobs, private):
    status, body = gh(f"repos/{repo}/pages")
    if private:
        # Pages is public whatever the repo's visibility: a private repo's must stay off.
        if status == 404:
            return "done", "GitHub Pages is off, as a private repo's must be: it is public whatever the repo's visibility"
        if status == 200:
            return "missing", ("GitHub Pages is on, and it is public whatever the repo's visibility: turn it off, as "
                               + handoff("Keep the repo private").removeprefix("hand it off, as "))
        return "not checked", (f"GitHub Pages: GitHub didn't let this agent read the setting ({why(status, body)}); "
                               "a private repo's must be off")
    if status == 404:
        return "missing", "GitHub Pages is off: python3 .ludwright/tools/onboard.py pages turns it on"
    if status != 200:
        dev = job(jobs, "dev")
        if dev and dev["conclusion"] == "success":
            return "done", (f"GitHub Pages: {main}'s dev job ({run['head_sha'][:7]}) played its build there, "
                            f"{pages_url(repo)}")
        return "not checked", (f"GitHub Pages: GitHub didn't let this agent read the setting ({why(status, body)}); "
                               f"{main}'s dev job shows whether it works")
    source = body.get("source") or {}
    if (source.get("branch"), source.get("path")) != ("gh-pages", "/"):
        return "missing", (f"GitHub Pages serves {source.get('branch')} {source.get('path')}, not gh-pages /: "
                           "python3 .ludwright/tools/onboard.py pages says where to change it")
    return "done", f"GitHub Pages serves gh-pages: {body.get('html_url') or pages_url(repo)}"


def ruleset_item(repo, main):
    status, body = gh(f"repos/{repo}/rules/branches/{main}")
    if status == 403 and "Upgrade to GitHub Pro" in str(body):
        return "missing", (f"{main}'s ruleset: GitHub protects a private repo's branches only on a paid plan, such as "
                           f"GitHub Pro: {handoff('Keep the repo private')}")
    if status != 200:
        return "not checked", f"{main}'s ruleset: GitHub didn't answer ({why(status, body)})"
    checks = required_checks(game=True)
    problems = ruleset_problems(body, checks)
    if problems:
        return "missing", (f"{main}'s ruleset: {'; '.join(problems)}. Run python3 .ludwright/tools/gates.py ruleset "
                           f"--apply, or {handoff('Protect main')}")
    return "done", (f"{main}'s ruleset: pull requests only, no force-push or deletion, and green checks required: "
                    f"{', '.join(checks)}")


def itch_item(config):
    if config is None:
        return "not checked", f"itch.io: {CONFIG} didn't load"
    if not config["page"]:
        return "missing", (f"itch.io: {CONFIG} names no page yet: step 1.2 adds it, once the person has made it: "
                           + handoff("Make the game's itch.io page"))
    return "done", f"itch.io: {CONFIG} names {config['page']}"


def prod_item(repo, main, config, run, jobs, problem):
    """Whether itch.io serves main's newest commit: (state, text, the URL and commit it serves or None)."""
    if problem:
        return problem[0], f"prod: {problem[1]}", None
    sha = run["head_sha"][:7]
    if run["status"] != "completed":
        return "missing", f"prod: {main}'s newest run ({sha}) is still going: check again when it ends", None
    prod = job(jobs, "prod")
    if not prod:
        return "missing", (f"prod: {main}'s newest run ({sha}) has no prod job: it runs on {main} once {CONFIG} "
                           "names the itch.io page"), None
    if prod["conclusion"] != "success":
        return "missing", (f"prod: {main}'s newest run ({sha}) has a prod job that ended {prod['conclusion']}: "
                           "python3 .ludwright/tools/conductor.py prod shows it"), None
    status, log = gh(f"repos/{repo}/actions/jobs/{prod['id']}/logs", raw=True)
    served = [line.split("prod: ", 1)[1].strip() for line in (log if status == 200 else "").splitlines()
              if "prod: " in line and " serves " in line]
    if not served:
        return "not checked", f"prod: the log of {main}'s prod job ({sha}) has no line saying what itch.io serves", None
    url, _, commit = served[-1].partition(" serves ")
    if commit != sha:
        return "missing", f"prod: itch.io serves {commit}, not {main}'s newest commit, {sha}", None
    if config and config["page"] and url.rstrip("/") != config["page"]:
        return "missing", f"prod: {main}'s prod job pushed to {url}, but {CONFIG} names {config['page']}", None
    return "done", f"prod: itch.io serves {main}'s commit {sha}: {url}", (url, sha)


def secret_item(repo, prod_done):
    status, body = gh(f"repos/{repo}/actions/secrets")
    if status == 200:
        if any(secret["name"] == "BUTLER_API_KEY" for secret in body.get("secrets") or []):
            return "done", "the BUTLER_API_KEY secret is stored"
        return "missing", f"the BUTLER_API_KEY secret isn't stored: {handoff('Store the itch.io key as a secret')}"
    if prod_done:
        return "done", "the BUTLER_API_KEY secret: main's prod job pushed to itch.io with it"
    return "not checked", (f"the BUTLER_API_KEY secret: GitHub didn't let this agent list the repo's secrets "
                           f"({why(status, body)}); main's prod job shows whether it works")


def game_name(config):
    if config:
        project = Path(config["game"]) / "project.godot"
        m = re.search(r'^config/name="(.*)"$', project.read_text(encoding="utf-8"), re.M) if project.is_file() else None
        if m:
            return m[1]
    return None


def cmd_check(args):
    repo = game_repo()
    config, first = config_item()
    status, body = gh(f"repos/{repo}")
    main = (body.get("default_branch") if status == 200 else None) or "main"
    run, jobs, problem = main_run(repo, main)
    prod_state, prod_text, served = prod_item(repo, main, config, run, jobs, problem)
    private = status == 200 and bool(body.get("private"))
    every = dict(zip(ITEMS, [first, files_item(), ci_item(), public_item(repo, status, body, config),
                             pages_item(repo, main, run, jobs, private), ruleset_item(repo, main), itch_item(config),
                             secret_item(repo, prod_state == "done"), (prod_state, prod_text)]))
    named = [item for item in ITEMS if item in args.items] if args.items else ITEMS
    items = [every[item] for item in named]
    fingerprints.found([f"missing: {item}: {every[item][1]}" for item in named if every[item][0] == "missing"])
    done = sum(state == "done" for state, _ in items)
    if done == len(items) and not args.items:
        print(f"Onboarding check passed: {game_name(config) or repo}, by {config['person']}, is set up, and itch.io "
              f"serves {main}'s commit {served[1]}.")
    else:
        print(f"Onboarding check: {done} of {len(items)} done, for {repo}:" if done < len(items) else
              f"Onboarding check of {', '.join(named)}: done, for {repo}:")
    for state, text in items:
        print(f"- {state}: {text}")
    return 0 if done == len(items) else 1


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    card = sub.add_parser("choices", help="the developer choices from onboarding's card, on this machine")
    card.add_argument("--choice", action="append", default=[], metavar="NAME=OPTION",
                      help='a developer choice that isn\'t its default, like guidance=brief or "share fingerprints=off"')
    sub.add_parser("github", help="gh, installed and signed in: the account the agent works as")
    repo = sub.add_parser("repo", help="the game's repo on GitHub, made public with a README if it isn't there")
    repo.add_argument("name", help="the repo's name, like moon-garden, or owner/name")
    files = sub.add_parser("files", help="the repo's first files, from Ludwright's starter")
    files.add_argument("--name", required=True, help='the game\'s working name, as players will see it: "Moon Garden"')
    files.add_argument("--person", required=True, help="the handle of the person who makes the game: not a real name")
    files.add_argument("--choice", action="append", default=[], metavar="NAME=OPTION",
                       help="a developer choice that isn't as the card wrote it, like guidance=brief")
    files.add_argument("--licence", choices=sorted(LICENCES), default="MIT")
    sub.add_parser("pages", help="the gh-pages branch, and GitHub Pages on from it")
    check = sub.add_parser("check", help="what onboarding set up, and what is missing")
    check.add_argument("items", nargs="*", metavar="ITEM", help=f"only these: {', '.join(ITEMS)}")
    args = p.parse_args(argv)
    if args.cmd == "check" and set(args.items) - set(ITEMS):
        p.error(f"the items are {', '.join(ITEMS)}, not {', '.join(sorted(set(args.items) - set(ITEMS)))}")
    return {"choices": cmd_choices, "github": cmd_github, "repo": cmd_repo, "files": cmd_files, "pages": cmd_pages,
            "check": cmd_check}[args.cmd](args)


if __name__ == "__main__":
    sys.exit(fingerprints.run(main, "onboard", "onboarding", onboarding=True))
