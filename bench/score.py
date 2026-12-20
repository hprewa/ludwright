"""Score one WrightBench run: play the game it made with the task's hidden tests, and read the
session that made it.

A run is what bench/handback.ps1 packs: <run id>/work/, the folder the system worked in, and
<run id>/transcript/, its Claude Code session. Scoring needs the task's folder from the private
task repo, with its ludwright.json naming the hidden tests:

    python3 bench/score.py <run id>.tar.gz --task <task repo>/t1-pong --out <task repo>/runs

It unpacks the run to <out>/<run id>/ (without the run's .git, which the archive keeps), plays the
game there and writes result.json beside it, and appends the same line to <out>/results.jsonl.
The web build it played is kept in <out>/<run id>/web/build/; it can be made again, so the task
repo doesn't commit it. To score a kept run again, pass its folder:

    python3 bench/score.py <out>/<run id> --task <task repo>/t1-pong --out <task repo>/runs

What it measures (SPEC.md, "Scores"):
  pass rate     hidden checks passed out of all of them: each headless test, and each web test
                played twice, with the keyboard and on a phone (skipped with --no-web)
  clean boot    errors and warnings in Godot's log when the game first runs, for 2 seconds
  code health   the game's scripts: how many, their lines, the longest file and function
  session       the model, tokens, minutes, turns, and the times a person stepped in: every
                message a person typed after the first, which started the run, until the
                system said RUN DONE; other sessions in the handback are left out. With no
                transcript of the run's session, these are unknown (null), never zero
Each hidden test may take 180 s by default: a game that keeps the prompt can play slower than the
reference, and the tests' own frame limits are what decide.
The game is played on a fresh copy, with the task's hidden tests beside it and Ludwright's
standard web export preset, so nothing the system wrote can change how it is scored. Needs
Godot 4.8 (GODOT); the web plays also need its export templates and Playwright.
"""

import argparse
import datetime
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(LUDWRIGHT))
from runner.run import Blocked, find_godot, godot_version, run_test  # noqa: E402

RUN_ID = re.compile(r"^(?P<task>[a-z0-9]+(?:-[a-z0-9]+)*)-(?P<system>[a-z0-9]+)-(?P<n>[0-9]+)$")
PRESET = LUDWRIGHT / "tests" / "fixtures" / "game_repo" / "game" / "export_presets.cfg"
SKIP = {".git", ".godot", ".ludwright", "results", "build"}
BOOT_FRAMES = 120
DONE = "RUN DONE"


class ScoreError(Exception):
    pass


def unpack(source, out):
    """The run's folder under out, unpacked from a handback archive or already there."""
    source = Path(source)
    if source.is_dir():
        run = source.resolve()
    else:
        with tarfile.open(source) as tar:
            names = {Path(m.name).parts[0] for m in tar.getmembers()}
            if len(names) != 1:
                raise ScoreError(f"{source} should hold one run's folder, not {sorted(names)}")
            run = (Path(out) / names.pop()).resolve()
            if run.exists():
                raise ScoreError(f"{run} exists: to score it again, pass that folder")
            tar.extractall(out, filter="data")
    if not RUN_ID.match(run.name):
        raise ScoreError(f"{run.name} is not a run id (like t1-pong-plain-1)")
    if not (run / "work").is_dir():
        raise ScoreError(f"{run} has no work/ folder: is it what handback.ps1 packed?")
    # The run's own git history stays in the archive: a .git folder kept inside the task repo
    # would be taken for a repo of its own.
    shutil.rmtree(run / "work" / ".git", ignore_errors=True)
    return run


def find_game(work):
    """The Godot project the system made: the one its ludwright.json names, or else the first found."""
    config = work / "ludwright.json"
    if config.is_file():
        try:
            game = json.loads(config.read_text()).get("game")
        except json.JSONDecodeError:
            game = None
        if isinstance(game, str) and (work / game / "project.godot").is_file():
            return work / game
    found = sorted(p.parent for p in work.rglob("project.godot") if not SKIP & set(p.relative_to(work).parts))
    return found[0] if found else None


def session(transcript, run):
    """What the session that made the run says about it: model, tokens, minutes, turns, help.

    Only the session the run's one prompt started counts ("WrightBench run <run id>", its first
    message), with its subagents; a handback can also carry other sessions that mention the run.
    The run ends at the system's "RUN DONE <run id>": what is typed or spent after that, such as
    asking it to pack the run, is not part of the run.
    """
    root = Path(transcript)
    files = sorted(root.rglob("*.jsonl")) if root.is_dir() else []
    entries = {f: _entries(f) for f in files}
    started = [f for f in files if f.parent == root and _first_prompt(entries[f]).startswith(f"WrightBench run {run}")]
    kept = [f for f in files if f in started or any(f.is_relative_to(root / s.stem) for s in started)]
    # Claude Code can write one session into more than one file (when it is resumed, for one),
    # repeating its lines: each line counts once, by its uuid.
    unique = {}
    for f in kept:
        for i, d in enumerate(entries[f]):
            unique.setdefault(d.get("uuid") or (str(f), i), d)
    lines = sorted(unique.values(), key=lambda d: d.get("timestamp", ""))
    if not started:
        # No transcript of the run's session: nothing is known about it, which is not zero.
        return {"model": [], "tokens": None, "minutes": None, "turns": None, "human_help": None,
                "said_done": None, "typed_after_done": None, "sessions": 0, "other_sessions": len(files)}
    done_at = next((d["timestamp"] for d in lines if d.get("type") == "assistant"
                    and f"{DONE} {run}" in _text(_msg(d)) and d.get("timestamp")), None)
    run_lines = [d for d in lines if not done_at or d.get("timestamp", "") <= done_at]

    models, seen, prompts = set(), set(), []
    tokens = dict.fromkeys(("input", "output", "cache_read", "cache_write"), 0)
    for d in run_lines:
        msg = _msg(d)
        if d.get("type") == "assistant":
            if msg.get("model") and not msg["model"].startswith("<"):
                models.add(msg["model"])
            if msg.get("id") in seen:
                continue  # one message is written in several lines, each with its usage
            seen.add(msg.get("id"))
            u = msg.get("usage") or {}
            tokens["input"] += u.get("input_tokens", 0)
            tokens["output"] += u.get("output_tokens", 0)
            tokens["cache_read"] += u.get("cache_read_input_tokens", 0)
            tokens["cache_write"] += u.get("cache_creation_input_tokens", 0)
        elif d.get("type") == "user" and _typed(d, msg):
            prompts.append(d)
    times = [d["timestamp"] for d in run_lines if d.get("timestamp")]
    minutes = None
    if times:
        start, end = (datetime.datetime.fromisoformat(t.replace("Z", "+00:00")) for t in (min(times), max(times)))
        minutes = round((end - start).total_seconds() / 60, 1)
    after = [d for d in lines if done_at and d.get("timestamp", "") > done_at and d.get("type") == "user" and _typed(d, _msg(d))]
    return {"model": sorted(models), "tokens": tokens, "minutes": minutes, "turns": len(seen),
            "human_help": max(len(prompts) - 1, 0), "said_done": bool(done_at),
            "typed_after_done": len(after), "sessions": len(started), "other_sessions": len(files) - len(kept)}


def _entries(f):
    out = []
    for line in f.read_text(errors="replace").splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict):
            out.append(d)
    return out


def _msg(d):
    return d.get("message") if isinstance(d.get("message"), dict) else {}


def _first_prompt(entries):
    typed = sorted((d for d in entries if d.get("type") == "user" and _typed(d, _msg(d))), key=lambda d: d.get("timestamp", ""))
    return _text(_msg(typed[0])).strip() if typed else ""


def _text(msg):
    content = msg.get("content")
    if isinstance(content, str):
        return content
    return " ".join(c.get("text", "") for c in content or [] if isinstance(c, dict) and c.get("type") == "text")


def _typed(d, msg):
    """A message a person typed: not a tool's result, a subagent's, a summary or a slash command."""
    if d.get("isMeta") or d.get("isSidechain") or d.get("isCompactSummary"):
        return False
    content = msg.get("content")
    if isinstance(content, list) and any(isinstance(c, dict) and c.get("type") == "tool_result" for c in content):
        return False
    text = _text(msg).strip()
    return bool(text) and not text.startswith(("<command-", "<local-command", "Caveat:"))


def code_health(game):
    scripts = sorted(p for p in game.rglob("*.gd") if not SKIP & set(p.relative_to(game).parts))
    lines, longest_file, longest_func = 0, ["", 0], ["", 0]
    for s in scripts:
        text = s.read_text(errors="replace").splitlines()
        lines += len(text)
        if len(text) > longest_file[1]:
            longest_file = [str(s.relative_to(game)), len(text)]
        starts = [i for i, l in enumerate(text) if re.match(r"\s*(static\s+)?func\s", l)] + [len(text)]
        for a, b in zip(starts, starts[1:]):
            if b - a > longest_func[1]:
                longest_func = [f"{s.relative_to(game)}:{a + 1}", b - a]
    return {"scripts": len(scripts), "lines": lines, "longest_file": longest_file, "longest_func": longest_func}


def boot(godot, game, log):
    """Run the game alone for BOOT_FRAMES frames; its log's errors and warnings."""
    env = {**os.environ, "WRIGHT_STATE": str(log.with_suffix(".state.json"))}
    try:
        out = subprocess.run([godot, "--headless", "--path", str(game), "--quit-after", str(BOOT_FRAMES)],
                             capture_output=True, text=True, timeout=60, env=env)
        text = out.stdout + out.stderr
    except subprocess.TimeoutExpired as e:
        text = (e.stdout or b"").decode(errors="replace") + "\n[bench] still running after 60 s\n"
    log.write_text(text)
    lines = text.splitlines()
    errors = [l for l in lines if re.search(r"\b(ERROR|SCRIPT ERROR|Parse Error)\b", l) or l.startswith("[bench]")]
    return {"errors": len(errors), "warnings": sum("WARNING" in l for l in lines), "first_error": errors[0] if errors else None}


def web(root, game_name, run, web_tests, godot, out_dir, timeout):
    """Export the copy and play each web test on it, with the keyboard and on a phone."""
    plays = [{"test": t, "mode": m, "passed": False, "reason": None} for t in web_tests for m in ("keyboard", "phone")]
    shutil.copy(PRESET, root / game_name / "export_presets.cfg")
    exp = subprocess.run([str(LUDWRIGHT / "tools" / "export_web.sh"), game_name, run, "bench"],
                         cwd=root, capture_output=True, text=True, env={**os.environ, "GODOT": godot})
    (out_dir / "export.log").write_text(exp.stdout + exp.stderr)
    if exp.returncode != 0:
        for p in plays:
            p["reason"] = "the web export failed (web/export.log)"
        return plays
    shutil.copytree(root / "build" / "web", out_dir / "build", dirs_exist_ok=True)
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                              cwd=root / "build" / "web", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        for p in plays:
            name = f"{Path(p['test']).stem}-{p['mode']}"
            cmd = ["node", str(LUDWRIGHT / "tools" / "check_web.js"), f"http://127.0.0.1:{port}/",
                   str(root / p["test"]), str(out_dir / f"{name}.png")] + (["--phone"] if p["mode"] == "phone" else [])
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 120)
                text, code = r.stdout + r.stderr, r.returncode
            except subprocess.TimeoutExpired:
                text, code = "[bench] the browser play was still running, and was stopped\n", 1
            (out_dir / f"{name}.log").write_text(text)
            p["passed"] = code == 0
            if not p["passed"]:
                fails = [l for l in text.splitlines() if l.startswith(("CHECKPOINT_FAILED", "VERDICT", "[bench]"))]
                p["reason"] = (fails or text.strip().splitlines()[-1:] or ["no output"])[0][:300]
    finally:
        server.terminate()
    return plays


def score(source, task, out, timeout=180, godot=None, with_web=True):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    task = Path(task)
    hidden = json.loads((task / "ludwright.json").read_text())
    run = unpack(source, out)
    ids = RUN_ID.match(run.name).groupdict()
    if ids["task"] != task.name:
        raise ScoreError(f"run {run.name} is for task {ids['task']}, not {task.name}")
    godot = find_godot(godot)
    for d in ("logs", "web"):
        shutil.rmtree(run / d, ignore_errors=True)
        (run / d).mkdir()

    record = {"run": run.name, "task": ids["task"], "system": ids["system"], "n": int(ids["n"]),
              "scored_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
              "ludwright": _ludwright_commit(), "godot": godot_version(godot)}
    game = find_game(run / "work")
    record["game"] = str(game.relative_to(run / "work")) if game else None
    tests = [{"test": t, "verdict": "FAIL", "reason": "no Godot project in the run", "checkpoints": []}
             for t in hidden["tests"]]
    plays = [{"test": t, "mode": m, "passed": False, "reason": "no Godot project in the run"}
             for t in (hidden.get("web_tests") or []) if with_web for m in ("keyboard", "phone")]
    record["clean_boot"] = record["code"] = None
    if game:
        root = Path(tempfile.mkdtemp(prefix="bench-"))
        try:
            shutil.copytree(game, root / "game", ignore=shutil.ignore_patterns(*SKIP))
            shutil.copytree(task / "tests", root / "tests")
            (root / ".ludwright").symlink_to(LUDWRIGHT)
            record["clean_boot"] = boot(godot, root / "game", run / "logs" / "boot.log")
            record["code"] = code_health(root / "game")
            tests = []
            for t in hidden["tests"]:
                r = run_test(root / t, root / "game", timeout=timeout, godot=godot, logs_dir=run / "logs")
                tests.append({"test": t, "verdict": r["verdict"], "reason": r["reason"],
                              "checkpoints": r.get("checkpoints") or [], "log": _rel(r.get("log"), run)})
            if with_web and hidden.get("web_tests"):
                plays = web(root, "game", run.name, hidden["web_tests"], godot, run / "web", timeout)
        finally:
            shutil.rmtree(root, ignore_errors=True)
    record["tests"], record["web"] = tests, plays
    record["passed"] = sum(t["verdict"] == "PASS" for t in tests) + sum(p["passed"] for p in plays)
    record["total"] = len(tests) + len(plays)
    record["pass_rate"] = round(record["passed"] / record["total"], 3) if record["total"] else 0.0
    record["session"] = session(run / "transcript", run.name)
    (run / "result.json").write_text(json.dumps(record, indent=2) + "\n")
    with open(out / "results.jsonl", "a") as f:
        f.write(json.dumps(record) + "\n")
    return record


def _rel(path, base):
    if not path:
        return None
    try:
        return str(Path(path).resolve().relative_to(base))
    except ValueError:
        return str(path)


def _ludwright_commit():
    try:
        return subprocess.run(["git", "-C", str(LUDWRIGHT), "rev-parse", "HEAD"],
                              capture_output=True, text=True, timeout=10).stdout.strip() or None
    except OSError:
        return None


def summary(r):
    s = r["session"]
    lines = [f"{r['run']}: {r['passed']}/{r['total']} hidden checks pass ({r['pass_rate']:.0%})"]
    for t in r["tests"]:
        lines.append(f"  {t['verdict']:7} {t['test']}" + (f": {t['reason']}" if t["reason"] else ""))
    for p in r["web"]:
        lines.append(f"  {'PASS' if p['passed'] else 'FAIL':7} {p['test']} ({p['mode']})" + (f": {p['reason']}" if p["reason"] else ""))
    if r["clean_boot"]:
        lines.append(f"  boot: {r['clean_boot']['errors']} errors, {r['clean_boot']['warnings']} warnings")
    if not s["sessions"]:
        lines.append("  session: no transcript of the run's session, so no model, tokens, minutes or help")
    else:
        lines.append(f"  session: {', '.join(s['model']) or 'no model seen'}; {s['minutes']} min, {s['turns']} turns, "
                     f"{s['tokens']['output']} output tokens, human help {s['human_help']}, said done: {s['said_done']}"
                     + (f"; {s['typed_after_done']} typed after RUN DONE, not counted" if s.get("typed_after_done") else "")
                     + (f"; {s['other_sessions']} other session(s) in the handback, left out" if s.get("other_sessions") else ""))
    return "\n".join(lines)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    a.add_argument("run", help="a handback .tar.gz, or a run's folder to score again")
    a.add_argument("--task", required=True, help="the task's folder in the task repo")
    a.add_argument("--out", required=True, help="where runs are kept, such as <task repo>/runs")
    a.add_argument("--timeout", type=float, default=180, help="seconds per hidden test (default 180)")
    a.add_argument("--no-web", action="store_true", help="skip the browser plays")
    args = a.parse_args(argv)
    try:
        r = score(args.run, args.task, args.out, args.timeout, with_web=not args.no_web)
    except (ScoreError, Blocked) as e:
        sys.exit(str(e))
    print(summary(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
