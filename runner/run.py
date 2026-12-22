"""Run one Godot test script headless and record the result as one JSON line.

Usage (from the repo root):
    python3 -m runner.run spikes/probe.gd [--project DIR] [--timeout 60]
                                          [--results results/results.jsonl]

Every run gets one outcome, what Godot did:
    pass     Godot exited 0 before the timeout
    fail     Godot exited with another code (the test's check failed)
    crash    Godot was killed by a signal or its crash handler ran
    timeout  Godot was still running at the timeout and was killed
and one verdict, what to do next:
    PASS     the test passed
    FAIL     the game is wrong: back to development (a failed check, crash or timeout)
    REPLAN   the test is wrong: it did not load, or it says so with a VERDICT REPLAN line
    BLOCKED  the run could not happen: Godot, the test or the project is missing
A BLOCKED run has no outcome, because Godot never ran the test.

Godot's full output is saved as a log file; the results file gets one JSON line
per run, BLOCKED runs included. The runner sets WRIGHT_STATE to a file next to
the log, so the game's last published state (contract/CONTRACT.md) is kept with it.
Exit code: 0 PASS, 1 FAIL, 2 BLOCKED, 3 REPLAN.

boot() measures a clean boot, the same way for the bench's scores and stage 3's check: the
game's first 2 seconds, alone, counted in errors and warnings.
"""

import argparse
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_TIMEOUT = 60.0
DEFAULT_RESULTS = Path("results/results.jsonl")
EXIT_CODES = {"PASS": 0, "FAIL": 1, "BLOCKED": 2, "REPLAN": 3}
BOOT_FRAMES = 120  # a clean boot is the game's first 2 seconds, at 60 frames a second
ERROR_LINE = re.compile(r"^(?:ERROR|SCRIPT ERROR|USER ERROR|Error):")
WARNING_LINE = re.compile(r"^(?:WARNING|USER WARNING):")


class Blocked(Exception):
    """The run could not happen, for a reason outside the game and the test."""


def find_godot(explicit=None):
    """The Godot binary: --godot, then $GODOT, then `godot` on PATH."""
    candidate = explicit or os.environ.get("GODOT") or "godot"
    path = shutil.which(candidate)
    if path is None:
        raise Blocked(
            f"Godot not found ({candidate!r}). Run tools/get_godot.sh, then set GODOT "
            "to the binary it prints, or pass --godot."
        )
    return path


def godot_version(godot):
    try:
        out = subprocess.run([godot, "--version"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise Blocked(f"Godot did not start: {e}")
    if out.returncode != 0:
        raise Blocked(f"Godot --version exited {out.returncode}")
    return out.stdout.strip()


def run_test(test, project=None, timeout=DEFAULT_TIMEOUT, godot=None, logs_dir=Path("results/logs"), fast=False):
    """Run `test` (a GDScript extending SceneTree) and return the result record. With `fast`, the game
    runs at a fixed 60 frames a second, as fast as the machine allows, not in real time: for a test
    where only where it fails matters, such as a pending one (tools/stages.py)."""
    started = datetime.now(timezone.utc)
    test = Path(test).resolve()
    project_dir = Path(project).resolve() if project else None
    record = {
        "test": _display(test),
        "project": _display(project_dir) if project_dir else None,
        "verdict": None,
        "reason": None,
        "passed": False,
        "outcome": None,
        "exit_code": None,
        "timed_out": False,
        "timeout_s": timeout,
        "duration_s": None,
        "result": None,
        "checkpoints": [],
        "failed_checkpoint": None,
        "log": None,
        "state": None,
        "godot": None,
        "started_at": started.isoformat(timespec="seconds"),
    }
    try:
        godot = find_godot(godot)
        record["godot"] = godot_version(godot)
        if not test.is_file():
            raise Blocked(f"test script not found: {record['test']}")
        if project_dir and not (project_dir / "project.godot").is_file():
            raise Blocked(f"no project.godot in {record['project']}")
        record.update(_run_godot(godot, test, project_dir, timeout, Path(logs_dir), started, fast))
    except Blocked as e:
        record.update(verdict="BLOCKED", reason=str(e))
    return record


def _run_godot(godot, test, project_dir, timeout, logs_dir, started, fast):
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / f"{started:%Y%m%dT%H%M%S%f}-{test.stem}.log"
    state_path = log_path.with_suffix(".state.json")
    env = {**os.environ, "WRIGHT_STATE": str(state_path.resolve())}

    # Without a project, Godot would pick up any project.godot in the working
    # directory, so give it an empty one.
    with tempfile.TemporaryDirectory(prefix="ludwright-") as empty:
        cmd = [godot, "--headless", *(["--fixed-fps", "60"] if fast else []), "--path", str(project_dir or empty),
               "-s", str(test)]
        t0 = time.monotonic()
        with open(log_path, "w") as log:
            # Own process group, so a timeout kills Godot and anything it started. Windows has
            # no process groups to kill (WrightBench's runs happen there): Godot alone is killed.
            proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, env=env)
            try:
                exit_code = proc.wait(timeout=timeout)
                timed_out = False
            except subprocess.TimeoutExpired:
                if hasattr(os, "killpg"):
                    os.killpg(proc.pid, signal.SIGKILL)
                else:
                    proc.kill()
                proc.wait()
                exit_code = None
                timed_out = True
        duration = time.monotonic() - t0

    output = log_path.read_text(errors="replace")
    lines = output.splitlines()
    result_lines = [ln for ln in lines if ln.startswith("RESULT ")]
    failed = [ln for ln in lines if ln.startswith("CHECKPOINT_FAILED ")]
    outcome = classify(exit_code, timed_out, output)
    verdict, reason = judge(outcome, lines, test, timeout, exit_code)
    return {
        "verdict": verdict,
        "reason": reason,
        "passed": verdict == "PASS",
        "outcome": outcome,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "duration_s": round(duration, 3),
        "result": result_lines[-1][len("RESULT "):] if result_lines else None,
        "checkpoints": [ln.split()[1] for ln in lines if ln.startswith("CHECKPOINT ")],
        "failed_checkpoint": failed[0].split()[1] if failed else None,
        "log": _display(log_path.resolve()),
        "state": _display(state_path.resolve()) if state_path.exists() else None,
    }


def classify(exit_code, timed_out, output):
    """pass, fail, crash or timeout; see the module docstring."""
    if timed_out:
        return "timeout"
    # A negative code is the signal that killed Godot (SIGABRT is -6). Godot's
    # crash handler prints handle_crash before it re-raises the signal.
    if exit_code < 0 or "handle_crash:" in output:
        return "crash"
    return "pass" if exit_code == 0 else "fail"


def judge(outcome, lines, test, timeout, exit_code):
    """The verdict and a one-line reason; see the module docstring."""
    for ln in lines:
        if ln.startswith("Invalid project path specified"):
            return "BLOCKED", ln.strip()
    for ln in lines:
        if ln.startswith("ERROR: Failed to load script") and str(test) in ln:
            return "REPLAN", f"the test script did not load: {ln[len('ERROR: '):].strip()}"
    for ln in lines:
        if ln.startswith("VERDICT REPLAN "):
            return "REPLAN", ln[len("VERDICT REPLAN "):].strip()
    if outcome == "pass":
        return "PASS", None
    for ln in lines:
        if ln.startswith("CHECKPOINT_FAILED "):
            return "FAIL", ln[len("CHECKPOINT_FAILED "):].split(" state=")[0]
    if outcome == "crash":
        return "FAIL", "the game crashed"
    if outcome == "timeout":
        return "FAIL", f"still running after {timeout:g} s"
    return "FAIL", f"exit code {exit_code}"


def boot(godot, game, log, timeout=DEFAULT_TIMEOUT):
    """The clean boot (SPEC.md, "Scores"): the game in `game` run alone, the way a person starts it,
    for its first BOOT_FRAMES frames, at a fixed 60 a second so they are 2 seconds of the game
    however fast the machine is. Godot's log goes to `log`, and the last state the game published
    (contract/CONTRACT.md) beside it, as <log>.state.json. Returns the errors and warnings in the
    log, and the first of each; Godot exiting with an error, crashing or still running at the
    timeout counts as an error too."""
    log = Path(log)
    log.parent.mkdir(parents=True, exist_ok=True)
    state = log.with_suffix(".state.json")
    state.unlink(missing_ok=True)
    env = {**os.environ, "WRIGHT_STATE": str(state.resolve())}
    cmd = [godot, "--headless", "--fixed-fps", "60", "--path", str(game), "--quit-after", str(BOOT_FRAMES)]
    try:
        out = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=timeout,
                             env=env)
        text = out.stdout
        if out.returncode < 0:
            text += f"\n[boot] Godot crashed (signal {-out.returncode})\n"
        elif out.returncode:
            text += f"\n[boot] Godot exited with code {out.returncode}\n"
    except subprocess.TimeoutExpired as e:
        text = e.stdout.decode(errors="replace") if isinstance(e.stdout, bytes) else e.stdout or ""
        text += f"\n[boot] still running after {timeout:g} s\n"
    log.write_text(text)
    lines = text.splitlines()
    errors = [line for line in lines if ERROR_LINE.match(line) or line.startswith("[boot]")]
    warnings = [line for line in lines if WARNING_LINE.match(line)]
    return {"errors": len(errors), "warnings": len(warnings), "first_error": errors[0] if errors else None,
            "first_warning": warnings[0] if warnings else None}


def append_result(record, results_path=DEFAULT_RESULTS):
    results_path = Path(results_path)
    results_path.parent.mkdir(parents=True, exist_ok=True)
    with open(results_path, "a") as f:
        f.write(json.dumps(record) + "\n")


def _display(path):
    """A path relative to the working directory when it is inside it."""
    try:
        return str(Path(path).relative_to(Path.cwd()))
    except ValueError:
        return str(path)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("test", help="GDScript test file (extends SceneTree)")
    p.add_argument("--project", help="Godot project folder (default: an empty one)")
    p.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT, help="seconds (default 60)")
    p.add_argument("--results", type=Path, default=DEFAULT_RESULTS, help="JSON lines file to append to")
    p.add_argument("--logs", type=Path, default=Path("results/logs"), help="folder for Godot logs")
    p.add_argument("--godot", help="Godot binary (default: $GODOT, then godot on PATH)")
    args = p.parse_args(argv)
    record = run_test(args.test, args.project, args.timeout, args.godot, args.logs)
    append_result(record, args.results)
    if args.project:
        from tools import fingerprints

        fingerprints.place(fingerprints.repo_of(args.project))
        fingerprints.test_run(record)
    print(json.dumps(record))
    if record["verdict"] != "PASS":
        print(f"{record['verdict']}: {record['reason']}", file=sys.stderr)
    return EXIT_CODES[record["verdict"]]


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from tools import fingerprints

    sys.exit(fingerprints.run(main, "runner", "runner"))
