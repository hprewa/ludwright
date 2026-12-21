"""Process gates: what keeps a Ludwright repo's record and its main honest, in any agent.

    python3 tools/gates.py decisions          fail if DECISIONS.md changed anywhere but the bottom
    python3 tools/gates.py ruleset [--apply]  check main's GitHub ruleset; --apply creates or fixes it

`decisions` runs in CI, in Ludwright's repo and in every game repo (from .ludwright/), from the
repo's root. On a branch it compares DECISIONS.md with the commit the branch started from on the
default branch; on the default branch, with the commit before the merge. The old text must still
be all there, unchanged, at the top: a decision changes by a new line at the bottom.

`ruleset` reads the rules GitHub applies to main: no deletion, no force-push, changes only
through a pull request, and only when the checks are green (the game workflow's tests, web and
dev jobs; in Ludwright's repo also its own job). It runs through `gh api`, as the conductor does.
"""

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

DECISIONS = "DECISIONS.md"
RULESET_NAME = "main takes green merges only"
GITHUB_ACTIONS_APP = 15368  # required checks must come from GitHub Actions, not another app
GAME_CHECKS = ["game / tests", "game / web", "game / dev"]


# ---------- DECISIONS.md only grows at the bottom


def git_output(where, *args):
    """git's output in `where`, or None if it failed. CI's containers run git as root on a
    checkout owned by the runner, so the checkout is trusted for these reads. tools/stages.py
    uses it too."""
    out = subprocess.run(["git", "-c", "safe.directory=*", "-C", str(where), *args], capture_output=True, text=True)
    return out.stdout if out.returncode == 0 else None


def branch_base(where, default):
    """The commit to compare with, and how to name it; (None, why) when there is none. On a branch,
    where it started on the default branch; on the default branch, the commit before this one. The
    feature loop check (tools/stages.py) compares the tests with it too."""
    branch = (git_output(where, "rev-parse", "--abbrev-ref", "HEAD") or "").strip()
    if branch == default:
        if git_output(where, "rev-parse", "--verify", "-q", "HEAD^1") is None:
            return None, "this is the first commit"
        return "HEAD^1", f"{default} before this commit"
    for ref in (f"origin/{default}", default):
        if git_output(where, "rev-parse", "--verify", "-q", ref) is not None:
            base = (git_output(where, "merge-base", "HEAD", ref) or "").strip()
            if base:
                return base, f"{default} where this branch started ({base[:7]})"
    return None, f"there is no {default} to compare with"


def decisions_problem(where=".", default="main"):
    """Why DECISIONS.md in `where` breaks the append-only rule, or None when it keeps it."""
    where = Path(where)
    path = where / DECISIONS
    if not path.is_file():
        return f"no {DECISIONS} in {where.resolve()}: every Ludwright repo keeps one, the append-only log of its decisions"
    base, name = branch_base(where, default)
    if base is None:
        return None
    old = git_output(where, "show", f"{base}:./{DECISIONS}")
    if old is None:  # new since the base
        return None
    new = path.read_text()
    if new.startswith(old):
        return None
    o, n = old.splitlines(), new.splitlines()
    i = next((k for k, (a, b) in enumerate(zip(o, n)) if a != b), min(len(o), len(n)))
    was = o[i] if i < len(o) else ""
    return (f"{DECISIONS} may only grow at the bottom, but line {i + 1} differs from {name}; it was: {was!r}. "
            "Put the old text back, and to change a decision add a new line at the bottom saying what it replaces.")


# ---------- main's ruleset


def required_checks(game):
    """The checks main requires: the game workflow's, plus Ludwright's own job in its repo."""
    return GAME_CHECKS if game else ["ludwright", *GAME_CHECKS]


def ruleset(checks):
    """The ruleset Ludwright asks GitHub for on the default branch."""
    return {
        "name": RULESET_NAME,
        "target": "branch",
        "enforcement": "active",
        "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
        "bypass_actors": [],
        "rules": [
            {"type": "deletion"},
            {"type": "non_fast_forward"},
            {"type": "pull_request", "parameters": {
                "required_approving_review_count": 0, "dismiss_stale_reviews_on_push": False,
                "require_code_owner_review": False, "require_last_push_approval": False,
                "required_review_thread_resolution": False}},
            # Not strict: a branch need not be updated with main first (the agent never merges).
            {"type": "required_status_checks", "parameters": {
                "strict_required_status_checks_policy": False,
                "required_status_checks": [{"context": c, "integration_id": GITHUB_ACTIONS_APP} for c in checks]}},
        ],
    }


def ruleset_problems(active, checks):
    """What main still allows, given the rules GitHub reports for it (rules/branches/<main>)."""
    types = {r["type"] for r in active}
    out = []
    for kind, problem in (("deletion", "main can be deleted"), ("non_fast_forward", "main can be force-pushed"),
                          ("pull_request", "main takes pushes without a pull request")):
        if kind not in types:
            out.append(problem)
    required = {c["context"] for r in active if r["type"] == "required_status_checks"
                for c in r.get("parameters", {}).get("required_status_checks", [])}
    missing = [c for c in checks if c not in required]
    if missing:
        out.append(f"main doesn't require these checks to pass: {', '.join(missing)}")
    return out


# ---------- commands


def cmd_decisions(args):
    problem = decisions_problem(".", args.default)
    if problem:
        sys.exit(problem)
    print(f"{DECISIONS} only grew at the bottom.")


def cmd_ruleset(args):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from conductor import gh, this_repo
    repo = this_repo()
    default = gh(f"repos/{repo}")["default_branch"]
    checks = required_checks(game=Path("ludwright.json").is_file())
    problems = ruleset_problems(gh(f"repos/{repo}/rules/branches/{default}"), checks)
    if problems and args.apply:
        existing = [r for r in gh(f"repos/{repo}/rulesets") if r["name"] == RULESET_NAME]
        body = json.dumps(ruleset(checks))
        method, path = ("PUT", f"repos/{repo}/rulesets/{existing[0]['id']}") if existing else ("POST", f"repos/{repo}/rulesets")
        out = subprocess.run(["gh", "api", "-X", method, path, "--input", "-"], input=body, capture_output=True, text=True)
        if out.returncode != 0:
            sys.exit(f"GitHub refused the ruleset: {out.stderr.strip() or out.stdout.strip()}")
        print(f"Ruleset '{RULESET_NAME}' {'updated' if existing else 'created'} on {repo}.")
        problems = ruleset_problems(gh(f"repos/{repo}/rules/branches/{default}"), checks)
    if problems:
        sys.exit(f"{repo}, {default}: " + "; ".join(problems) + ". Run with --apply, or see the conductor skill.")
    print(f"{repo}, {default}: no deletion, no force-push, pull requests only, and green checks required: {', '.join(checks)}.")


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("decisions")
    d.add_argument("--default", default=os.environ.get("DEFAULT_BRANCH") or "main", help="the default branch")
    r = sub.add_parser("ruleset")
    r.add_argument("--apply", action="store_true")
    args = p.parse_args(argv)
    {"decisions": cmd_decisions, "ruleset": cmd_ruleset}[args.cmd](args)


if __name__ == "__main__":
    main()
