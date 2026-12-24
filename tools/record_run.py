"""Record one CI run for the evaluator: what ran, its verdict and why, with its evidence.

The game workflow's record job runs this after every run of a game repo, passed or not, from
the game repo's root, into a copy of its gh-pages branch:

    python3 .ludwright/tools/record_run.py <site> --run-id 123 --attempt 1 --repo you/game \
        --branch main --commit <sha> --ludwright hprewa/ludwright@<sha> \
        --jobs tests=success,web=success,dev=failure --dev-url https://...

It reads results/results.jsonl (the runner's records, with their logs and states), web/
(each web play's output, <test>-<local|live>[-phone].log, and its screenshot .png) and clips/
(tools/clip.py's 60 fps clip of each test, with clips.json), copies them into
<site>/runs/<run id>/ with run.json, puts the run at the top of <site>/runs/index.json,
and copies the evaluator page into <site>/evaluator/. A re-run of the same run replaces it.
It also keeps the game's style guide, style-guide.md, for the run's mood board, and copies each
reference picture whose licence lets the site publish it into <site>/references/, named by its
contents, so a picture is stored once however many runs show it.
With --dev-build, the site is a new one, for a private repo's dev page on itch.io: it holds this
run only, the web build from that folder, if there is one, in <site>/dev/<branch>/, which the
run links to, and a front page, <site>/index.html, linking both (tools/record_pages.sh).
The evaluator (tools/evaluator/index.html) reads those files; nothing else does.
"""

import argparse
import hashlib
import html
import json
import re
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
EVALUATOR = LUDWRIGHT / "tools" / "evaluator" / "index.html"
CHECKPOINT = re.compile(r"^CHECKPOINT (\w+) frame=(\d+)")
FAILED = re.compile(r"^CHECKPOINT_FAILED (\w+) (.*?)(?: state=.*)?$")
WEB_LOG = re.compile(r"^(.+)-(local|live)(-phone)?$")
# Jobs that make evidence, not a verdict: a clip shows how the game moves, and judges nothing.
EVIDENCE_JOBS = ("clip",)


def timeline(log_text, failed=None):
    """The checkpoints in a log, in order: name, frame, and whether it was reached."""
    out = []
    for line in log_text.splitlines():
        m = CHECKPOINT.match(line.strip())
        if m:
            out.append({"name": m[1], "frame": int(m[2]), "reached": True})
        f = FAILED.match(line.strip())
        if f:
            out.append({"name": f[1], "frame": None, "reached": False, "reason": f[2]})
    if failed and not any(not c["reached"] for c in out):
        out.append({"name": failed, "frame": None, "reached": False})
    return out


def _copy(src, dest_dir, name):
    """Copy src (a path from the repo's root) into dest_dir as name; the name, or None."""
    if not src:
        return None
    src = Path(src)
    if not src.is_file():
        return None
    shutil.copyfile(src, dest_dir / name)
    return name


def tests_of(results, dest):
    """The runner's records, with their logs and states copied next to run.json."""
    path = Path(results) / "results.jsonl"
    if not path.is_file():
        return []
    out = []
    for i, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip():
            continue
        r = json.loads(line)
        stem = f"test{i}-{Path(r['test']).stem}"
        log = _copy(r.get("log"), dest, f"{stem}.log")
        state = _copy(r.get("state"), dest, f"{stem}.state.json")
        out.append({
            "test": r["test"], "project": r.get("project"), "verdict": r["verdict"], "reason": r.get("reason"),
            "outcome": r.get("outcome"), "duration_s": r.get("duration_s"), "godot": r.get("godot"),
            "timeline": timeline((dest / log).read_text(errors="replace") if log else "", r.get("failed_checkpoint")),
            "log": log, "state": state,
        })
    return out


def web_of(web, dest):
    """Each web play: the test, where it played, on what, its outcome, log and screenshot."""
    out = []
    web = Path(web)
    for log in sorted(web.glob("*.log")) if web.is_dir() else []:
        m = WEB_LOG.match(log.stem)
        if not m:
            continue
        text = log.read_text(errors="replace")
        shutil.copyfile(log, dest / f"web-{log.name}")
        shot = _copy(log.with_suffix(".png"), dest, f"web-{log.stem}.png")
        failed = next((ln.strip() for ln in text.splitlines() if ln.startswith("CHECKPOINT_FAILED")), None)
        if "VERDICT REPLAN" in text:
            verdict, reason = "REPLAN", next(ln.split("VERDICT REPLAN ", 1)[1] for ln in text.splitlines() if "VERDICT REPLAN" in ln)
        elif "RESULT checkpoints=" in text:
            verdict, reason = "PASS", None
        else:
            verdict, reason = "FAIL", (FAILED.match(failed)[1] + " " + FAILED.match(failed)[2]) if failed else "the play stopped before its result"
        out.append({"test": m[1], "where": m[2], "device": "phone" if m[3] else "keyboard", "verdict": verdict,
                    "reason": reason, "timeline": timeline(text), "log": f"web-{log.name}", "screenshot": shot})
    return out


def clips_of(clips, dest):
    """Each test's clip (tools/clip.py), copied next to run.json, with what clips.json says of it."""
    path = Path(clips) / "clips.json"
    if not path.is_file():
        return []
    out = []
    for row in json.loads(path.read_text()):
        stem = Path(row["test"]).stem
        out.append({**row, "clip": _copy(Path(clips) / row["clip"], dest, f"clip-{stem}.mp4"),
                    "log": _copy(Path(clips) / row["log"], dest, f"clip-{stem}.log")})
    return out


def fingerprints_of(results):
    """The failure fingerprints this run's scripts recorded (tools/fingerprints.py keeps them beside
    the results in CI, only when the game shares them): the rows exactly as they were sent."""
    path = Path(results) / "fingerprints.jsonl"
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def rejections():
    """The reasons a person can turn a dev build down for, with what to say: from Ludwright's codes."""
    codes = json.loads((Path(__file__).resolve().parent.parent / "fingerprints" / "codes.json").read_text())["codes"]
    return [{"say": c["key"], "label": c["label"]} for c in codes if c["check"] == "gate.review"]


def style_of(game, site):
    """The game's style guide for the mood board, as the style guide check reads it, with the problems that
    check finds; None when the game has no style guide yet."""
    game = Path(game)
    if not (game / "style-guide.md").is_file():
        return None
    if str(LUDWRIGHT) not in sys.path:
        sys.path.insert(0, str(LUDWRIGHT))
    from tools.stages import PUBLISHABLE, REFERENCES, is_image, read_style

    try:
        problems, style = read_style(game)
    except (OSError, ValueError) as e:  # the tests job's style guide check says what's wrong
        return {"sections": {}, "palette": [], "height": None, "references": [],
                "problems": [f"style-guide.md couldn't be read: {e}"]}
    folder = (game / REFERENCES).resolve()
    for reference in style["references"]:
        source = (game / reference.get("file", "")).resolve()
        if ("file" in reference and source.parent == folder and source.is_file() and is_image(source)
                and PUBLISHABLE.match(reference["licence"])):
            data = source.read_bytes()
            name = hashlib.sha256(data).hexdigest()[:16] + source.suffix.lower()
            (site / "references").mkdir(parents=True, exist_ok=True)
            (site / "references" / name).write_bytes(data)
            reference["image"] = f"references/{name}"
    return {**style, "problems": problems}


def run_verdict(tests, web, jobs, pending=0):
    """One verdict for the run, and why: the first test or web play that didn't pass, else a job. With
    no test run, the run passes only when every test is pending (stage 2) and the tests job, whose
    stage check runs each pending test, passed."""
    for t in tests:
        if t["verdict"] != "PASS":
            return t["verdict"], f"{t['test']}: {t['reason']}"
    for w in web:
        if w["verdict"] != "PASS":
            return ("REPLAN" if w["verdict"] == "REPLAN" else "FAIL"), f"web, {w['where']}, {w['device']}: {w['reason']}"
    for job, result in jobs.items():
        if job not in EVIDENCE_JOBS and result not in ("success", "skipped"):
            ran = " before any test ran" if job == "tests" and not tests else ""
            return "FAIL", f"the {job} job {result}{ran}: see the CI log"
    if not tests and pending and jobs.get("tests") == "success":
        return "PASS", (f"every test is pending ({pending}): the stage check ran each one, and each failed "
                        "as it should on the game as it is")
    if not tests:
        return "BLOCKED", "no test ran"
    return "PASS", None


def pending_tests(config):
    """How many tests the game's ludwright.json lists as pending; 0 without one."""
    try:
        return len(json.loads(Path(config).read_text()).get("pending") or [])
    except (OSError, ValueError, AttributeError):
        return 0


def slug(branch):
    """The branch's folder name under dev/, as tools/deploy_pages.sh makes it."""
    return re.sub(r"[^A-Za-z0-9._-]", "-", branch)


def place_build(site, branch, build):
    """Copy the web build in `build`, if there is one, into <site>/dev/<branch>/; the run's link to it,
    from the evaluator's folder, or "" when there's none."""
    if not (Path(build) / "index.html").is_file():
        return ""
    shutil.copytree(build, Path(site) / "dev" / slug(branch))
    return f"../dev/{slug(branch)}/"


def front_page(site, run):
    """The front page of a private repo's dev page, which itch.io shows in a frame: this run, its dev
    build and its page in the evaluator. The links open in the frame; GitHub won't be framed, so its opens
    a tab. They name index.html: itch.io's file server answers a folder with "Object not found"."""
    e = html.escape
    folder = f"dev/{slug(run['branch'])}/"
    build = (f'<li><a href="{e(folder)}index.html">Play the dev build</a></li>' if (Path(site) / folder / "index.html").is_file()
             else f"<li>No dev build: the run's dev job didn't pass ({e(run['jobs'].get('dev', 'not run'))})</li>")
    (Path(site) / "index.html").write_text(f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>{e(run['repo'].split('/')[1])}: dev page</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;max-width:40rem;margin:3rem auto;padding:0 1rem}}</style>
</head><body><h1>{e(run['repo'].split('/')[1])}: the newest run</h1>
<p>{e(run['branch'])}, commit {e(run['commit'][:7])}: <strong>{e(run['verdict'])}</strong>{': ' + e(run['reason']) if run['reason'] else ''}</p>
<ul>{build}<li><a href="evaluator/index.html#run={e(str(run['run_id']))}">This run in the evaluator</a></li></ul>
<p>Only the newest run is here. <a href="{e(run['url'])}" target="_blank" rel="noopener">This run in GitHub Actions</a>
keeps its logs, and every earlier run is there too.</p></body></html>
""")


def record(site, meta, results="results", web="web", config="ludwright.json", clips="clips", game=".", build=None):
    """Add one run to the site, from the game repo at `game`; returns its run.json contents. With `build`,
    the folder of the run's web build, the site is a private repo's dev page (front_page)."""
    site = Path(site)
    if build is not None:
        meta = {**meta, "dev_url": place_build(site, meta["branch"], build)}
    dest = site / "runs" / str(meta["run_id"])
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    tests, plays = tests_of(results, dest), web_of(web, dest)
    verdict, reason = run_verdict(tests, plays, meta["jobs"], pending_tests(config))
    run = {**meta, "verdict": verdict, "reason": reason, "tests": tests, "web": plays,
           "clips": clips_of(clips, dest), "style": style_of(game, site), "fingerprints": fingerprints_of(results)}
    (dest / "run.json").write_text(json.dumps(run, indent=1))

    index_path = site / "runs" / "index.json"
    index = json.loads(index_path.read_text()) if index_path.is_file() else []
    index = [r for r in index if str(r["run_id"]) != str(meta["run_id"])]
    index.append({k: run[k] for k in ("run_id", "attempt", "recorded", "branch", "commit", "verdict", "reason", "url")}
                 | {"tests": f"{sum(t['verdict'] == 'PASS' for t in tests)}/{len(tests)}",
                    "web": f"{sum(w['verdict'] == 'PASS' for w in plays)}/{len(plays)}"})
    index.sort(key=lambda r: (r["recorded"], int(r["run_id"])), reverse=True)
    index_path.write_text(json.dumps(index, indent=1))

    (site / "evaluator").mkdir(exist_ok=True)
    shutil.copyfile(EVALUATOR, site / "evaluator" / "index.html")
    (site / "evaluator" / "rejections.json").write_text(json.dumps(rejections(), indent=1))
    if build is not None:
        front_page(site, run)
    return run


def parse_jobs(text):
    jobs = {}
    for part in filter(None, (p.strip() for p in text.split(","))):
        name, _, result = part.partition("=")
        jobs[name] = result or "unknown"
    return jobs


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("site")
    p.add_argument("--run-id", required=True)
    p.add_argument("--attempt", type=int, default=1)
    p.add_argument("--repo", required=True)
    p.add_argument("--branch", required=True)
    p.add_argument("--commit", required=True)
    p.add_argument("--ludwright", default="")
    p.add_argument("--jobs", default="")
    p.add_argument("--dev-url", default="")
    p.add_argument("--dev-build", help="a private repo's dev page: the web build's folder (see above)")
    p.add_argument("--results", default="results")
    p.add_argument("--web", default="web")
    p.add_argument("--clips", default="clips")
    a = p.parse_args(argv)
    meta = {"run_id": a.run_id, "attempt": a.attempt, "repo": a.repo, "branch": a.branch, "commit": a.commit,
            "ludwright": a.ludwright, "jobs": parse_jobs(a.jobs), "dev_url": a.dev_url,
            "url": f"https://github.com/{a.repo}/actions/runs/{a.run_id}",
            "recorded": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")}
    run = record(a.site, meta, a.results, a.web, clips=a.clips, build=a.dev_build)
    print(f"run {a.run_id}: {run['verdict']}" + (f", {run['reason']}" if run["reason"] else "")
          + f"; {len(run['tests'])} tests, {len(run['web'])} web plays, {len(run['clips'])} clips")


if __name__ == "__main__":
    sys.exit(main())
