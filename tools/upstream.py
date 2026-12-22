"""What's new upstream (SPEC.md, "Plug and play: slots and modules", Updates): for Ludwright's modules, the
outside sources they draw on; for a game, Ludwright itself. No agent runs here: weekly workflows run it in
CI, where it opens, updates or closes issues saying what's new, and what to take is decided from chat.

    python3 tools/upstream.py watch [--issues]
        In Ludwright's repo (.github/workflows/upstream.yml, weekly): each module's sources, cloned, for
        commits since its pin in the files it draws on, and for a licence file that isn't the one the
        module came under. With --issues: one issue per module with changes, closed once it has none, and a
        blocking issue per source whose licence changed. Nothing more is taken from that source until Harsh
        settles it there: closed as completed, the new licence is fine; as not planned, it isn't
    python3 tools/upstream.py changes MODULE
        In Ludwright's repo, for the module-update skill (.agents/maintainer/module-update/SKILL.md): the
        changes upstream in the files MODULE draws on, and nothing else, with the commit to pin; refused
        while one of its sources has a licence change Harsh hasn't settled
    python3 .ludwright/tools/upstream.py behind [--issue]
        In a game repo (its .github/workflows/ludwright-update.yml, weekly): how far Ludwright's main is
        ahead of the commit the game pins, and what changed. With --issue: opens or updates the game
        repo's issue saying so, or closes it once the game pins main's newest commit

GitHub calls go through `gh api`; git does the rest. Issues are found by a marker in their body, so
renaming one doesn't lose it.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
if str(LUDWRIGHT) not in sys.path:
    sys.path.insert(0, str(LUDWRIGHT))
from tools.modules import ModuleError, index  # noqa: E402

SHA256 = re.compile(r"[0-9a-f]{64}")
LICENCE_FILE = re.compile(r"^(licen[cs]e|copying)(\.(md|txt|rst))?$", re.I)
PIN = re.compile(r"^[ \t]*uses:[ \t]*([\w.-]+/[\w.-]+)/\.github/workflows/([\w.-]+\.ya?ml)@([0-9a-f]{40})[ \t]*$", re.M)
MERGE = re.compile(r"^Merge pull request #(\d+) from ")
WORKFLOWS = Path(".github") / "workflows"
BEHIND = "<!-- ludwright: behind -->"
BEHIND_TITLE = "Ludwright has updates"
SHOWN = 50  # commits listed in an issue; the compare link has them all


class UpstreamError(Exception):
    """Something here can't be read or done; the message says what."""


def git(*args, where=None, check=True, raw=False):
    out = subprocess.run(["git", "-c", "safe.directory=*", *(["-C", str(where)] if where else []), *args],
                         capture_output=True, text=not raw)
    if check and out.returncode:
        said = out.stderr if not raw else out.stderr.decode(errors="replace")
        raise UpstreamError(f"git {' '.join(args)}: {said.strip() or 'it failed'}")
    return out.stdout if check else out


def short(sha):
    return sha[:7]


def plural(n, word):
    return f"{n} {word}{'' if n == 1 else 's'}"


def github(repo):
    """owner/name for a repo on github.com, or None for one elsewhere, which gets no links."""
    m = re.fullmatch(r"https://github\.com/([\w.-]+/[\w.-]+?)(?:\.git)?/?", repo)
    return m[1] if m else None


def link(repo, kind, ref, text=None):
    """A link to `ref` (a commit, a compare range, a pull request's number, a file) in `repo`, as markdown,
    or the plain text where the repo isn't on GitHub."""
    name = github(repo) if "://" in repo else repo
    text = text or ref
    return f"[{text}](https://github.com/{name}/{kind}/{ref})" if name else text


# ---------- GitHub's issues


def gh(path, method="GET", data=None):
    command = ["gh", "api", path, "-X", method] + (["--input", "-"] if data is not None else [])
    try:
        out = subprocess.run(command, input=json.dumps(data) if data is not None else None, capture_output=True,
                             text=True)
    except FileNotFoundError:
        raise UpstreamError("gh, GitHub's CLI, isn't installed")
    if out.returncode:
        raise UpstreamError(f"gh api {path}: {(out.stderr or out.stdout).strip() or 'it failed'}")
    return json.loads(out.stdout or "null")


def this_repo():
    """The repo whose issues these are: CI's, or origin's."""
    if os.environ.get("GITHUB_REPOSITORY"):
        return os.environ["GITHUB_REPOSITORY"]
    out = git("remote", "get-url", "origin", check=False)
    m = re.search(r"[/:]([\w.-]+)/([\w.-]+?)(?:\.git)?/?$", out.stdout.strip()) if not out.returncode else None
    if not m:
        raise UpstreamError("can't tell which GitHub repo the issues go in: set GITHUB_REPOSITORY to owner/name")
    return f"{m[1]}/{m[2]}"


class Issues:
    """A repo's issues, read once, kept by the marker each body starts with."""

    def __init__(self, repo):
        self.repo, self.all = repo, []
        for page in range(1, 21):
            batch = gh(f"repos/{repo}/issues?state=all&per_page=100&page={page}")
            self.all += [i for i in batch if "pull_request" not in i]
            if len(batch) < 100:
                break

    def marked(self, marker):
        return [i for i in self.all if marker in (i.get("body") or "")]

    def keep(self, marker, title, body):
        """Opens the issue `marker` names, or updates the open one: 'Opened #n: title', or 'Updated', or None."""
        body = f"{marker}\n{body}"
        issue = next((i for i in self.marked(marker) if i["state"] == "open"), None)
        if issue is None:
            issue = gh(f"repos/{self.repo}/issues", "POST", {"title": title, "body": body})
            self.all.insert(0, issue)
            return f"Opened #{issue['number']}: {issue['title']}"
        if issue.get("body") != body:
            issue.update(gh(f"repos/{self.repo}/issues/{issue['number']}", "PATCH", {"body": body}))
            return f"Updated #{issue['number']}: {issue['title']}"
        return None

    def close(self, marker, comment):
        """Closes the open issue `marker` names, with `comment`: 'Closed #n: title', or None."""
        issue = next((i for i in self.marked(marker) if i["state"] == "open"), None)
        if issue is None:
            return None
        gh(f"repos/{self.repo}/issues/{issue['number']}/comments", "POST", {"body": comment})
        issue.update(gh(f"repos/{self.repo}/issues/{issue['number']}", "PATCH",
                        {"state": "closed", "state_reason": "completed"}))
        return f"Closed #{issue['number']}: {issue['title']}"


# ---------- a module's sources


def clone(repo, into):
    """A bare clone of `repo`, without file contents until they're read."""
    where = Path(into) / hashlib.sha256(repo.encode()).hexdigest()[:16]
    if not where.exists():
        git("clone", "-q", "--bare", "--filter=blob:none", repo, str(where))
    return where


def blob_sha256(where, commit, path):
    out = git("cat-file", "blob", f"{commit}:{path}", where=where, check=False, raw=True)
    return hashlib.sha256(out.stdout).hexdigest() if out.returncode == 0 else None


def licence_files(where, commit):
    return [n for n in git("ls-tree", "--name-only", commit, where=where).splitlines() if LICENCE_FILE.match(n)]


def read_source(source, cache):
    """What changed upstream of one source since its pin: a dict with 'problem' set when it can't be read."""
    seen = {"repo": source["repo"], "pin": source["commit"], "files": source["files"], "problem": None}
    try:
        where = clone(source["repo"], cache)
    except UpstreamError as e:
        return {**seen, "problem": f"{source['repo']} couldn't be read: {e}"}
    pin = source["commit"]
    if git("cat-file", "-e", f"{pin}^{{commit}}", where=where, check=False).returncode:
        return {**seen, "problem": f"{source['repo']}'s pinned commit, {pin}, isn't in its history any more: its "
                                   "default branch was rewritten, or it moved"}
    head = git("rev-parse", "HEAD", where=where).strip()
    log = git("log", "--reverse", "--format=%H%x09%cs%x09%s", f"{pin}..{head}", "--", *source["files"], where=where)
    commits = [dict(zip(("sha", "date", "subject"), line.split("\t", 2))) for line in log.splitlines() if line]
    files = []
    for path in source["files"]:
        stat = git("diff", "--numstat", pin, head, "--", path, where=where).split()
        there = blob_sha256(where, head, path) is not None
        files.append({"path": path, "state": "changed" if stat and there else "deleted" if stat else "unchanged",
                      "plus": stat[0] if stat else "0", "minus": stat[1] if stat else "0"})
    tags = git("tag", "--merged", head, "--no-merged", pin, where=where).split()
    return {**seen, "where": where, "head": head, "commits": commits, "changed": files, "tags": tags,
            "licence": read_licence(where, pin, head, source["licence_sha256"])}


def read_licence(where, pin, head, recorded):
    """Whether the source is still under the licence it was taken under: its licence files at the default
    branch hold the texts they held at the pin, one of them the licence its manifest records. A file renamed
    with the same text is no change; a file added beside it is. 'new' is the sha256 to record, or why there's
    none ('gone', 'unconfirmed'); 'key', every licence text at the default branch, names the change."""
    at_pin = {p: blob_sha256(where, pin, p) for p in licence_files(where, pin)}
    at_head = {p: blob_sha256(where, head, p) for p in licence_files(where, head)}
    was = next((p for p, h in at_pin.items() if h == recorded), None)
    kept = was if at_head.get(was) == recorded else next((p for p, h in at_head.items() if h == recorded), None)
    path = kept or (was if was in at_head else next(iter(at_head)) if len(at_head) == 1 else None)
    licence = {"files": sorted(set(at_pin) | set(at_head)), "path": path,
               "key": "+".join(sorted(set(at_head.values()))) or "none",
               "new": recorded if kept else at_head[path] if path else "unconfirmed" if at_head else "gone"}
    if was and sorted(at_head.values()) == sorted(at_pin.values()):
        return {**licence, "same": True}
    if was is None:
        why = (f"the licence hash in its manifest, {recorded[:12]}, matches no licence file at the pinned commit "
               f"({', '.join(at_pin) or 'it has none'})")
    elif kept:
        why = f"its licence files aren't the ones at the pin: {' and '.join(at_pin)} then, {' and '.join(at_head)} now"
    elif was in at_head:
        why = f"its licence file, {was}, changed"
    else:
        why = f"its licence file, {was}, is gone" + (f"; it has {' and '.join(at_head)} now" if at_head else "")
    return {**licence, "same": False, "why": why}


def licence_marker(repo, licence):
    return f"<!-- ludwright: licence {repo} {licence['key']} -->"


def module_marker(name):
    return f"<!-- ludwright: module {name} -->"


def read_modules(cache):
    """Each module with outside sources, with what changed upstream of each: [(module, [seen, ...])]."""
    try:
        modules = index(LUDWRIGHT)
    except ModuleError as e:
        raise UpstreamError(f"Ludwright's modules can't be read: {e}")
    return [(m, [read_source(s, cache) for s in m["sources"]]) for m in modules.values() if m["sources"]]


def source_lines(seen, blocking=None):
    """One source's part of its module's issue, as markdown."""
    repo = seen["repo"]
    if seen["problem"]:
        return [f"### {repo}", "", f"{seen['problem']}.", ""]
    pin, head, commits = seen["pin"], seen["head"], seen["commits"]
    lines = [f"### {repo}", "",
             f"Pinned at {link(repo, 'commit', pin, short(pin))}; its default branch is at "
             f"{link(repo, 'commit', head, short(head))}, with {plural(len(commits), 'commit')} in the files drawn on "
             "since the pin:", ""]
    lines += [f"- {c['date']} {link(repo, 'commit', c['sha'], short(c['sha']))} {c['subject']}" for c in commits[-SHOWN:]]
    if len(commits) > SHOWN:
        lines.append(f"- and {len(commits) - SHOWN} earlier")
    lines += ["", "The files drawn on:", ""]
    lines += [f"- `{f['path']}`: {f['state']}" + (f", +{f['plus']} -{f['minus']}" if f["state"] == "changed" else "")
              for f in seen["changed"]]
    if seen["tags"]:
        lines += ["", f"Tags since the pin: {', '.join(seen['tags'][-10:])}"]
    lines += ["", f"Every change since the pin: {link(repo, 'compare', f'{pin}...{head}')}"]
    if blocking:
        number, state = blocking
        lines += ["", f"**Blocked:** its licence changed upstream, and Harsh closed {number} as not planned: nothing "
                      "more is taken from it." if state == "refused" else
                      f"**Blocked:** its licence changed upstream ({number}): nothing more is taken from it until Harsh "
                      "settles that issue."]
    return lines + [""]


def module_body(module, seens, blocking):
    where = module["dir"].relative_to(LUDWRIGHT).as_posix()
    lines = [f"The {module['name']} module (`{where}/`, {module['kind']}, the {module['slot']} slot) draws on files "
             "that changed upstream since its pin, or a source that can't be read.", ""]
    for seen in seens:
        lines += source_lines(seen, blocking.get(seen["repo"]))
    lines += [f'To take them, say "update the {module["name"]} module" in chat: the module-update skill '
              "(`.agents/maintainer/module-update/SKILL.md`) reads only these changes, then says that nothing "
              "relevant changed or proposes edits on a branch, with the module's evals before and after.", "",
              "The weekly watch (`.github/workflows/upstream.yml`) keeps this issue up to date, and closes it once "
              "the module's pins have nothing new upstream. Closing this issue by hand doesn't stop the watch: it "
              "opens another while there are changes past the pins. To take none of them, say so in chat: the skill "
              "proposes moving the pins alone."]
    return "\n".join(lines)


def licence_body(seen, modules):
    repo, licence = seen["repo"], seen["licence"]
    head = seen["head"]
    diff = git("diff", seen["pin"], head, "--", *licence["files"], where=seen["where"]) if licence["files"] else ""
    diff = "\n".join(diff.splitlines()[:80])
    now = (f"`{licence['path']}`, sha256 {licence['new']}" if licence["new"] not in ("gone", "unconfirmed")
           else licence["why"])
    lines = [f"**Blocking.** The licence of {repo} isn't the one Ludwright's modules came under: {licence['why']}. "
             "Nothing more is taken from it until Harsh settles this issue; what Ludwright already took keeps the "
             "licence it came under.", "",
             f"- Modules that draw on it: {', '.join(m['name'] for m in modules)}",
             f"- At the pin, {link(repo, 'commit', seen['pin'], short(seen['pin']))}: the licence each manifest "
             "records, sha256 " + seen["recorded"],
             f"- At its default branch, {link(repo, 'commit', head, short(head))}: {now}"]
    if licence["path"] and licence["new"] != "gone":
        lines += [f"- The licence now: {link(repo, 'blob', f'{head}/' + licence['path'])}"]
    if diff:
        lines += ["", "The change:", "", "```diff", diff, "```"]
    lines += ["", "To settle it, read the new licence in full. If it still lets Ludwright adapt or copy the work "
                  "with credit (MIT, Apache-2.0 or BSD), close this issue as completed: module updates may then take "
                  "newer commits, recording the new licence's hash. If it doesn't, close it as not planned: the "
                  "modules stay at their pins, and nothing more is taken from this source."]
    return "\n".join(lines)


def licence_state(issues, repo, licence):
    """Whether Harsh settled a licence change: ('settled', issue), ('refused', issue), ('open', issue) or
    ('none', None)."""
    found = issues.marked(licence_marker(repo, licence))
    if not found:
        return "none", None
    issue = found[0]
    if issue["state"] == "open":
        return "open", issue
    return ("settled" if issue.get("state_reason") == "completed" else "refused"), issue


def cmd_watch(args):
    with tempfile.TemporaryDirectory(prefix="ludwright-upstream-") as cache:
        found = read_modules(cache)
        issues = Issues(this_repo()) if args.issues else None
        done, blocking, by_repo = [], {}, {}
        for module, seens in found:
            for seen in seens:
                if not seen["problem"] and not seen["licence"]["same"]:
                    seen["recorded"] = next(s["licence_sha256"] for s in module["sources"] if s["repo"] == seen["repo"])
                    by_repo.setdefault(seen["repo"], (seen, []))[1].append(module)
        for repo, (seen, modules) in by_repo.items():
            state, issue = licence_state(issues, repo, seen["licence"]) if issues else ("none", None)
            if state == "refused":
                print(f"Licence of {repo}: changed since the pin, and Harsh closed #{issue['number']} as not planned, "
                      f"so nothing more is taken from it ({seen['licence']['why']})")
            elif state != "settled":
                print(f"Licence of {repo}: changed since the pin, so nothing more is taken from it until Harsh settles "
                      f"it ({seen['licence']['why']})")
            if issues and state in ("none", "open"):
                done.append(issues.keep(licence_marker(repo, seen["licence"]),
                                        f"Licence changed upstream: {github(repo) or repo}", licence_body(seen, modules)))
                issue = next(i for i in issues.marked(licence_marker(repo, seen["licence"])) if i["state"] == "open")
            if issues and state != "settled":
                blocking[repo] = (f"#{issue['number']}", state)
        for module, seens in found:
            news = [s for s in seens if s["problem"] or s["commits"]]
            for seen in seens:
                print(f"{module['name']}: {seen['problem']}" if seen["problem"] else
                      f"{module['name']}: {plural(len(seen['commits']), 'commit')} upstream in the files it draws on, "
                      f"in {seen['repo']}" if seen["commits"] else
                      f"{module['name']}: nothing new upstream in the files it draws on, in {seen['repo']}")
            if not issues:
                continue
            marker = module_marker(module["name"])
            if news:
                done.append(issues.keep(marker, f"Upstream changes for the {module['name']} module",
                                        module_body(module, seens, blocking)))
            else:
                done.append(issues.close(marker, "The weekly watch finds nothing new upstream in the files this module "
                                                 "draws on since its pins, so this is done."))
        for did in filter(None, done):
            print(did)
    return 0


def cmd_changes(args):
    try:
        modules = index(LUDWRIGHT)
    except ModuleError as e:
        raise UpstreamError(f"Ludwright's modules can't be read: {e}")
    if args.module not in modules:
        print(f"There's no module {args.module}: the modules are {', '.join(sorted(modules))}.", file=sys.stderr)
        return 2
    module = modules[args.module]
    if not module["sources"]:
        print(f"{module['name']} is Ludwright's own: it draws on no outside source, so there is nothing upstream to read.")
        return 0
    manifest = (module["dir"] / "module.json").relative_to(LUDWRIGHT).as_posix()
    with tempfile.TemporaryDirectory(prefix="ludwright-upstream-") as cache:
        seens = [read_source(s, cache) for s in module["sources"]]
        refused = []
        for source, seen in zip(module["sources"], seens):
            if seen["problem"]:
                refused.append(f"{seen['problem']}: nothing can be taken from it until it can be read.")
            elif not seen["licence"]["same"]:
                refused += licence_refusal(source, seen)
        if refused:
            for line in refused:
                print(line)
            return 1
        news = [s for s in seens if s["commits"]]
        if not news:
            pins = ", ".join(short(s["pin"]) for s in seens)
            print(f"Nothing new upstream in the files {module['name']} draws on since {pins}: there is nothing to take.")
            return 0
        for source, seen in zip(module["sources"], seens):
            if not seen["commits"]:
                print(f"{seen['repo']}: nothing new in the files drawn on since {short(seen['pin'])}.\n")
                continue
            print(f"{seen['repo']}, pinned at {short(seen['pin'])}; its default branch is at {short(seen['head'])}, "
                  f"with {plural(len(seen['commits']), 'commit')} in the files {module['name']} draws on:")
            for c in seen["commits"]:
                print(f"- {c['date']} {short(c['sha'])} {c['subject']}")
            print("\nThe changes in those files, and nothing else:\n")
            print(git("diff", seen["pin"], seen["head"], "--", *seen["files"], where=seen["where"]))
            new = seen["licence"]["new"]
            print(f"To take them, record commit {seen['head']} and licence_sha256 {new} for {seen['repo']} in "
                  f"{manifest}, with the module's version raised.\n" if SHA256.fullmatch(new) else
                  f"To take them, record commit {seen['head']} for {seen['repo']} in {manifest}, with the module's "
                  f"version raised, and as licence_sha256 the sha256 of the licence it's under now, which can't be "
                  f"told from its files ({seen['licence']['why']}).\n")
    return 0


def licence_refusal(source, seen):
    """Why nothing is taken from a source whose licence changed, or [] once Harsh has settled it."""
    repo, licence = seen["repo"], seen["licence"]
    said = f"the licence file of {repo} changed upstream ({licence['why']})"
    try:
        state, issue = licence_state(Issues(this_repo()), repo, licence)
    except UpstreamError as e:
        return [f"Refused: {said}, and whether Harsh settled it can't be read ({e}): nothing more is taken from it."]
    if state == "settled":
        return []
    if state == "none":
        return [f"Refused: {said}, and no issue says so yet: nothing more is taken from it until Harsh settles it. "
                "Run `python3 tools/upstream.py watch --issues`, which opens the issue, and give Harsh its link."]
    if state == "open":
        return [f"Refused: {said}, and #{issue['number']} waits on Harsh: nothing more is taken from it until he "
                f"settles it there ({issue.get('html_url', '')})."]
    return [f"Refused: {said}, and Harsh closed it as not planned (#{issue['number']}): nothing more is taken from "
            "it, and the modules stay at their pins."]


# ---------- a game's Ludwright


def read_pins(texts):
    """Ludwright's repo and the commit a game pins, from its workflow files' texts ({name: text}):
    (owner/name, the commit its game workflow is called at, {name: [each Ludwright commit it calls]})."""
    pins, game = {}, None
    for name, text in sorted(texts.items()):
        for repo, workflow, commit in PIN.findall(text):
            pins.setdefault(name, []).append((repo, commit))
            if workflow == "game.yml":
                game = (repo, commit)
    if game is None:
        raise UpstreamError(f"no workflow in {WORKFLOWS.as_posix()}/ calls Ludwright's game workflow at a commit: "
                            "uses: <Ludwright's repo>/.github/workflows/game.yml@<the commit, all 40 characters>")
    return game[0], game[1], {name: [c for r, c in found if r == game[0]] for name, found in pins.items()
                              if any(r == game[0] for r, _ in found)}


def game_pins(root=Path(".")):
    """read_pins() of the game repo at `root`, as its workflow files are on disk."""
    return read_pins({p.name: p.read_text(encoding="utf-8") for p in (root / WORKFLOWS).glob("*.y*ml")})


def what_changed(where, old, new):
    """Ludwright's changes from `old` to `new`, as main took them: each merged pull request's title, and each
    commit pushed to main on its own, oldest first."""
    out = git("log", "--first-parent", "--reverse", "--format=%H%x1f%s%x1f%b%x1e", f"{old}..{new}", where=where)
    changes = []
    for record in out.split("\x1e"):
        record = record.strip("\n")
        if not record:
            continue
        sha, subject, body = record.split("\x1f")
        merged = MERGE.match(subject)
        title = next((line.strip() for line in body.splitlines() if line.strip()), subject) if merged else subject
        changes.append({"sha": sha, "title": title, "pr": int(merged[1]) if merged else None})
    return changes


def change_line(repo, change, markdown=True):
    if not markdown:
        return f"- {change['title']} ({'#' + str(change['pr']) if change['pr'] else short(change['sha'])})"
    ref = (link(repo, "pull", str(change["pr"]), f"#{change['pr']}") if change["pr"]
           else link(repo, "commit", change["sha"], short(change["sha"])))
    return f"- {change['title']} ({ref})"


def newest_main(where):
    """Ludwright's main, fetched: its newest commit."""
    git("fetch", "-q", "origin", "main", where=where)
    return git("rev-parse", "FETCH_HEAD", where=where).strip()


def behind_body(repo, pin, main, changes, files):
    lines = [f"This game pins Ludwright at {link(repo, 'commit', pin, short(pin))}, in "
             f"{', '.join(f'`.github/workflows/{name}`' for name in files)}. Ludwright's main is at "
             f"{link(repo, 'commit', main, short(main))}, {plural(len(changes), 'change')} ahead:", ""]
    lines += [change_line(repo, c) for c in changes[-SHOWN:]]
    if len(changes) > SHOWN:
        lines.append(f"- and {len(changes) - SHOWN} earlier")
    lines += ["", f"Every change: https://github.com/{repo}/compare/{pin}...{main}", "",
              'To take them, say "update Ludwright" in chat. The agent runs '
              "`python3 .ludwright/tools/conductor.py update`, which moves both pins, the workflows' and "
              "`.ludwright/`'s, on a branch of their own. CI and the dev build run as for any step; merging it "
              "approves the update, and reverting that merge rolls it back.", "",
              "`.github/workflows/ludwright-update.yml` checks each week, keeps this issue up to date, and closes it "
              "once the game pins Ludwright's newest commit. Closed by hand, it comes back the next week while "
              "Ludwright's main is ahead."]
    return "\n".join(lines)


def cmd_behind(args):
    repo, pin, files = game_pins()
    where = Path(".ludwright")
    if not (where / ".git").exists():
        raise UpstreamError("there's no .ludwright/ here, a clone of Ludwright: set it up at the pinned commit "
                            "(the game's README.md, \"Run the tests\"), then run this again")
    main = newest_main(where)
    if git("cat-file", "-e", f"{pin}^{{commit}}", where=where, check=False).returncode:
        git("fetch", "-q", "origin", pin, where=where, check=False)
    others = sorted({c for commits in files.values() for c in commits} - {pin})
    if others:
        print(f"The workflows pin more than one Ludwright commit ({', '.join(short(c) for c in [pin, *others])}): "
              "`conductor.py update` puts them all at one.")
    issues = Issues(this_repo()) if args.issue else None
    if pin == main:
        print(f"Up to date: this game pins Ludwright's newest commit, {short(main)}.")
        if issues:
            print(issues.close(BEHIND, f"Up to date: this game pins Ludwright's newest commit, {short(main)}.") or
                  "No issue open about it.")
        return 0
    on_main = git("merge-base", "--is-ancestor", pin, main, where=where, check=False).returncode == 0
    changes = what_changed(where, pin, main) if on_main else []
    if on_main:
        print(f"Ludwright's main is {plural(len(changes), 'change')} ahead of the commit this game pins, {short(pin)}:")
        for change in changes:
            print(change_line(repo, change, markdown=False))
    else:
        print(f"this game pins {short(pin)}, which isn't on Ludwright's main; main is at {short(main)}. "
              "`conductor.py update` moves the pins to main.")
        changes = [{"sha": main, "title": f"main is at {short(main)}; the pinned commit isn't on it", "pr": None}]
    if issues:
        print(issues.keep(BEHIND, BEHIND_TITLE, behind_body(repo, pin, main, changes, files)) or
              f"#{next(i for i in issues.marked(BEHIND) if i['state'] == 'open')['number']} already says so.")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    watch = sub.add_parser("watch", help="Ludwright's repo: what's new upstream of each module")
    watch.add_argument("--issues", action="store_true", help="open, update and close the issues that say so")
    changes = sub.add_parser("changes", help="Ludwright's repo: the upstream changes in the files a module draws on")
    changes.add_argument("module")
    behind = sub.add_parser("behind", help="a game repo: how far Ludwright's main is ahead of the pin")
    behind.add_argument("--issue", action="store_true", help="open, update or close the game repo's issue")
    args = p.parse_args(argv)
    try:
        return {"watch": cmd_watch, "changes": cmd_changes, "behind": cmd_behind}[args.cmd](args)
    except UpstreamError as e:
        print(e, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
