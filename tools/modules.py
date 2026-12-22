"""Slots and modules (SPEC.md, "Plug and play: slots and modules").

Ludwright's process is made of slots, each filled by one module. A module is a folder with a manifest,
module.json, beside its instructions:

    {
      "slot": "brief",                  the slot it fills (SLOTS, below)
      "name": "brief",                  its name, which is its folder's
      "version": "1.0.0",
      "kind": "own",                    own, adapted, vendored, dependency or provider (KINDS)
      "instructions": "SKILL.md",       the file an agent follows, in the module's folder
      "sources": [{                     each outside source; none for an own module
        "repo": "https://github.com/...", "commit": "<40 characters>", "licence": "MIT",
        "licence_sha256": "<the licence file's sha256>", "files": ["what it drew on"], "took": "what"}],
      "needs": {"tools": [...], "secrets": [...], "hosts": [...]},
      "cost": "none",                   what it costs per use
      "evals": [{                       the slot's contract, run by `check`
        "check": "brief",               the slot's check (tools/stages.py's, or onboarding's)
        "path": "tests/fixtures/...",   from Ludwright's root: a design.md for the brief, a game repo for
                                        the stages after it; for onboarding, "args" for onboard.py files
        "plant": [["edit", "design.md", "old", "new"]],   optional: a planted bug, on a copy
        "expect": "pass" or "fail",
        "says": "..."}]                 optional: what a failing check must say
    }

A slot's default module is Ludwright's own skill, in .agents/skills/<slot>/; other modules are in
modules/<name>/, with instructions that aren't a SKILL.md, so an agent never sees two skills for one
slot. A game picks another with "modules" in its ludwright.json: {"brief": "brief-standin"}.

    python3 tools/modules.py check [--only NAME ...]     every module's manifest, and its evals against its
                                                         slot's contract; exit 0 when all hold
    python3 .ludwright/tools/modules.py which SLOT       in a game repo: the instructions to follow for the slot
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
SLOTS = ("onboarding", "brief", "style-guide", "tests-first", "walking-skeleton", "feature-loop")
KINDS = ("own", "adapted", "vendored", "dependency", "provider")
# Licences whose work may be adapted or copied in, with credit and notice; anything else is ideas only.
COPYABLE = ("MIT", "Apache-2.0", "BSD-2-Clause", "BSD-3-Clause")
FIELDS = ("slot", "name", "version", "kind", "instructions", "sources", "needs", "cost", "evals")
SOURCE_FIELDS = ("repo", "commit", "licence", "licence_sha256", "files", "took")
VERSION = re.compile(r"^\d+\.\d+\.\d+$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")
REPO = re.compile(r"^https://[^\s/]+/[^\s]+$")


class ModuleError(Exception):
    """A module or a game's choice of modules is wrong; the message says what to fix."""


def names(items):
    items = list(items)
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def read_manifest(folder):
    """The checked manifest of the module in `folder`, with "dir" added, or ModuleError."""
    folder = Path(folder)
    me = folder.name
    try:
        data = json.loads((folder / "module.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ModuleError(f"{me}: no module.json")
    except json.JSONDecodeError as e:
        raise ModuleError(f"{me}: module.json is not valid JSON: {e.msg}, line {e.lineno}")
    if not isinstance(data, dict):
        raise ModuleError(f"{me}: module.json must be a JSON object")
    for key in data:
        if key not in FIELDS:
            raise ModuleError(f"{me}: unknown field '{key}'")
    for key in FIELDS:
        if key not in data:
            raise ModuleError(f"{me}: '{key}' is missing")
    if data["slot"] not in SLOTS:
        raise ModuleError(f"{me}: 'slot' is {data['slot']}, but the slots are {names(SLOTS)}")
    if data["name"] != me:
        raise ModuleError(f"{me}: 'name' is {data['name']}, but its folder is {me}")
    if not isinstance(data["version"], str) or not VERSION.match(data["version"]):
        raise ModuleError(f"{me}: 'version' is {data['version']}: give it as 1.0.0")
    if data["kind"] not in KINDS:
        raise ModuleError(f"{me}: 'kind' is {data['kind']}, but the kinds are {names(KINDS)}")
    if not isinstance(data["instructions"], str) or not (folder / data["instructions"]).is_file():
        raise ModuleError(f"{me}: its instructions, {data['instructions']}, aren't there")
    sources = data["sources"]
    if not isinstance(sources, list):
        raise ModuleError(f"{me}: 'sources' must be a list")
    if data["kind"] == "own" and sources:
        raise ModuleError(f"{me}: an own module has no sources: make it adapted, vendored or a dependency")
    if data["kind"] != "own" and not sources:
        raise ModuleError(f"{me}: a{'n' if data['kind'][0] in 'aeiou' else ''} {data['kind']} module names its "
                          "sources")
    for source in sources:
        check_source(me, data["kind"], source)
    needs = data["needs"]
    if not isinstance(needs, dict) or set(needs) != {"tools", "secrets", "hosts"} \
            or not all(isinstance(v, list) and all(isinstance(i, str) for i in v) for v in needs.values()):
        raise ModuleError(f"{me}: 'needs' must list its tools, secrets and hosts: "
                          '{"tools": [...], "secrets": [...], "hosts": [...]}')
    if not isinstance(data["cost"], str) or not data["cost"].strip():
        raise ModuleError(f"{me}: 'cost' must say what a use costs, or \"none\"")
    if not isinstance(data["evals"], list) or not all(isinstance(e, dict) for e in data["evals"]):
        raise ModuleError(f"{me}: 'evals' must be a list of evals")
    for e in data["evals"]:
        if e.get("check") != data["slot"]:
            raise ModuleError(f"{me}: an eval runs the {e.get('check')} check, but its slot's is the {data['slot']} "
                              "check")
        if e.get("expect") not in ("pass", "fail"):
            raise ModuleError(f"{me}: an eval's 'expect' must be pass or fail")
    return {**data, "dir": folder}


def check_source(me, kind, source):
    if not isinstance(source, dict) or set(source) != set(SOURCE_FIELDS):
        raise ModuleError(f"{me}: each source has exactly {names(SOURCE_FIELDS)}")
    repo = source["repo"]
    if not isinstance(repo, str) or not REPO.match(repo):
        raise ModuleError(f"{me}: a source's 'repo' must be its address, like https://github.com/owner/name")
    if not isinstance(source["commit"], str) or not COMMIT.match(source["commit"]):
        raise ModuleError(f"{me}: {repo}'s 'commit' is {source['commit']}: pin it, as the commit's 40 characters")
    if not isinstance(source["licence_sha256"], str) or not SHA256.match(source["licence_sha256"]):
        raise ModuleError(f"{me}: {repo}'s 'licence_sha256' must be the sha256 of its licence file at that commit")
    if not source["files"] or not isinstance(source["files"], list) or not isinstance(source["took"], str):
        raise ModuleError(f"{me}: {repo} must list the files drawn on, and say what was taken")
    if kind != "provider" and source["licence"] not in COPYABLE:
        raise ModuleError(f"{me}: {repo} is under {source['licence']}, so it may be drawn on for ideas only, never "
                          f"adapted or copied: only {names(COPYABLE)} may be (SPEC.md, \"Plug and play\")")


def folders(root):
    root = Path(root)
    found = [root / ".agents" / "skills" / slot for slot in SLOTS]
    modules = root / "modules"
    if modules.is_dir():
        found += sorted(p for p in modules.iterdir() if (p / "module.json").is_file())
    return found


def index(root=LUDWRIGHT):
    """Every module of the Ludwright at `root`, by name, or ModuleError for the first wrong one."""
    found = {}
    for folder in folders(root):
        module = read_manifest(folder)
        if module["name"] in found:
            raise ModuleError(f"two modules are named {module['name']}")
        found[module["name"]] = module
    for slot in SLOTS:
        if found.get(slot, {}).get("slot") != slot:
            raise ModuleError(f"the {slot} slot has no default module in .agents/skills/{slot}/")
    return found


def resolve(root, chosen):
    """Each slot's module, the defaults but for those a game's ludwright.json `modules` (`chosen`) names."""
    modules = index(root)
    picks = {slot: modules[slot] for slot in SLOTS}
    if chosen is None:
        return picks
    if not isinstance(chosen, dict):
        raise ModuleError("'modules' must map a slot to a module's name, like {\"brief\": \"brief-standin\"}")
    for slot, name in chosen.items():
        if slot not in SLOTS:
            raise ModuleError(f"'modules' names a slot {slot}, but the slots are {names(SLOTS)}")
        if name not in modules:
            raise ModuleError(f"'modules' names {name}, but the Ludwright this game pins has no module of that name "
                              f"(its modules: {', '.join(sorted(modules))})")
        if modules[name]["slot"] != slot:
            raise ModuleError(f"'modules' puts {name} in the {slot} slot, but it fills the {modules[name]['slot']} "
                              "slot")
        picks[slot] = modules[name]
    return picks


# ---------- the evals: a module against its slot's contract


def plant(where, steps):
    for step in steps:
        op, path = step[0], where / step[1]
        if op == "edit":
            text = path.read_text(encoding="utf-8")
            if text.count(step[2]) != 1:
                raise ModuleError(f"a plant's edit doesn't match {step[1]} exactly once")
            path.write_text(text.replace(step[2], step[3]), encoding="utf-8")
        elif op == "write":
            path.write_text(step[2], encoding="utf-8")
        elif op == "remove":
            path.unlink()
        else:
            raise ModuleError(f"a plant's step is {op}: it must be edit, write or remove")


def run_eval(root, e):
    """Run one eval in a temporary game repo with `root` as its .ludwright/: (exit code, output)."""
    work = Path(tempfile.mkdtemp(prefix="ludwright-eval-"))
    try:
        repo = work / "repo"
        if e["check"] == "onboarding":
            repo.mkdir()
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            subprocess.run(["git", "-C", str(repo), "remote", "add", "origin",
                            "https://github.com/pixelfox/moon-garden.git"], check=True)
        elif e["check"] == "brief":
            repo.mkdir()
            shutil.copy(root / e["path"], repo / "design.md")
        else:
            shutil.copytree(root / e["path"], repo, ignore=shutil.ignore_patterns(".godot", ".ludwright"))
        (repo / ".ludwright").symlink_to(Path(root).absolute())
        plant(repo, e.get("plant", []))
        if e["check"] == "onboarding":
            commands = [["onboard.py", "files", *e.get("args", [])], ["game.py", "check"]]
        else:
            commands = [["stages.py", e["check"]]]
        out = ""
        for command in commands:
            done = subprocess.run([sys.executable, f".ludwright/tools/{command[0]}", *command[1:]], cwd=repo,
                                  capture_output=True, text=True, env=os.environ)
            out += done.stdout + done.stderr
            if done.returncode:
                return done.returncode, out
        return 0, out
    finally:
        shutil.rmtree(work)


def check_module(root, module):
    """What's wrong with `module` against its slot's contract: a list of problems, empty when it holds."""
    me = f"{module['name']} ({module['slot']})"
    problems = []
    evals = module["evals"]
    if not any(e["expect"] == "pass" for e in evals):
        problems.append(f"{me}: no eval shows the {module['slot']} check passing on its work")
    if not any(e["expect"] == "fail" for e in evals):
        problems.append(f"{me}: no eval plants a bug that the {module['slot']} check must catch")
    for e in evals:
        what = e.get("path") or " ".join(e.get("args", []))
        try:
            code, out = run_eval(root, e)
        except (ModuleError, OSError, subprocess.CalledProcessError) as error:
            problems.append(f"{me}: its eval on {what} can't run: {error}")
            continue
        last = (out.strip().splitlines() or ["no output"])[-1]
        if e["expect"] == "pass" and code:
            problems.append(f"{me}: the {e['check']} check should pass on {what}, but it fails: {last}")
        elif e["expect"] == "fail" and not code:
            problems.append(f"{me}: the {e['check']} check should fail on {what} with its plant, but it passes")
        elif e["expect"] == "fail" and e.get("says") and e["says"] not in out:
            problems.append(f"{me}: the {e['check']} check fails on {what} with its plant, but doesn't say "
                            f"{e['says']!r}: {last}")
    return problems


def cmd_check(root, only):
    problems = []
    try:
        modules = list(index(root).values())
    except ModuleError as e:
        # One wrong manifest still lets the others be checked, and says what is wrong with it.
        modules, problems = [], [str(e)]
        for folder in folders(root):
            try:
                modules.append(read_manifest(folder))
            except ModuleError as error:
                if str(error) != problems[0]:
                    problems.append(str(error))
    if only:
        modules = [m for m in modules if m["name"] in only]
        problems = [p for p in problems if p.split(":")[0] in only]
    for module in modules:
        found = check_module(root, module)
        if found:
            problems += found
        else:
            print(f"{module['name']} ({module['slot']}): {len(module['evals'])} evals as they should be")
    for problem in problems:
        print(problem)
    print(f"Module check {'failed' if problems else 'passed'}: {len(modules)} module{'s' * (len(modules) != 1)}, "
          f"{len(problems)} problem{'s' * (len(problems) != 1)}.")
    return 1 if problems else 0


def game_root(repo):
    """The Ludwright a game repo pins: its .ludwright/ when there is one, or this one."""
    pinned = Path(repo) / ".ludwright"
    return pinned if pinned.is_dir() else LUDWRIGHT


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    check = sub.add_parser("check", help="every module against its slot's contract")
    check.add_argument("--only", nargs="+", default=[], help="only these modules, by name")
    which = sub.add_parser("which", help="in a game repo: the instructions to follow for a slot")
    which.add_argument("slot", choices=SLOTS)
    args = p.parse_args(argv)
    if args.cmd == "check":
        return cmd_check(game_root("."), args.only)
    root = game_root(".")
    try:
        config = json.loads(Path("ludwright.json").read_text()) if Path("ludwright.json").is_file() else {}
        module = resolve(root, config.get("modules"))[args.slot]
    except (ModuleError, json.JSONDecodeError) as e:
        print(f"ludwright.json: {e}", file=sys.stderr)
        return 1
    where = ".ludwright" if root != LUDWRIGHT else str(LUDWRIGHT)
    print(f"{where}/{module['dir'].relative_to(root).as_posix()}/{module['instructions']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
