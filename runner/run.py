"""Run one Godot test script headless and record the result as one JSON line.

Usage (from the repo root):
    python3 -m runner.run spikes/probe.gd [--project DIR] [--timeout 60]
                                          [--results results/results.jsonl]

The test passes when Godot exits with code 0 before the timeout. Every run gets
one outcome:
    pass     Godot exited 0
    fail     Godot exited with another code (the test's check failed)
    crash    Godot was killed by a signal or its crash handler ran
    timeout  Godot was still running at the timeout and was killed
Godot's full output is saved as a log file; the results file gets one JSON line
per run. The runner sets WRIGHT_STATE to a file next to the log, so the game's
last published state (contract/CONTRACT.md) is kept with it.
Exit code: 0 passed, 1 failed, 2 the runner could not start Godot.
"""

import argparse
import json
import os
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


def find_godot(explicit=None):
    """The Godot binary: --godot, then $GODOT, then `godot` on PATH."""
    candidate = explicit or os.environ.get("GODOT") or "godot"
    path = shutil.which(candidate)
    if path is None:
        raise FileNotFoundError(
            f"Godot not found ({candidate!r}). Run tools/get_godot.sh, then set GODOT "
            "to the binary it prints, or pass --godot."
        )
    return path


def godot_version(godot):
    out = subprocess.run([godot, "--version"], capture_output=True, text=True, timeout=30)
    return out.stdout.strip()


def run_test(test, project=None, timeout=DEFAULT_TIMEOUT, godot=None, logs_dir=Path("results/logs")):
    """Run `test` (a GDScript extending SceneTree) and return the result record."""
    godot = find_godot(godot)
    test = Path(test).resolve()
    if not test.is_file():
        raise FileNotFoundError(f"test script not found: {test}")

    started = datetime.now(timezone.utc)
    logs_dir = Path(logs_dir)
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_path = logs_dir / f"{started:%Y%m%dT%H%M%S%f}-{test.stem}.log"
    state_path = log_path.with_suffix(".state.json")
    env = {**os.environ, "WRIGHT_STATE": str(state_path.resolve())}

    # Without a project, Godot would pick up any project.godot in the working
    # directory, so give it an empty one.
    with tempfile.TemporaryDirectory(prefix="ludwright-") as empty:
        project_dir = Path(project).resolve() if project else Path(empty)
        cmd = [godot, "--headless", "--path", str(project_dir), "-s", str(test)]
        t0 = time.monotonic()
        with open(log_path, "w") as log:
            # Own process group, so a timeout kills Godot and anything it started.
            proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True, env=env)
            try:
                exit_code = proc.wait(timeout=timeout)
                timed_out = False
            except subprocess.TimeoutExpired:
                os.killpg(proc.pid, signal.SIGKILL)
                proc.wait()
                exit_code = None
                timed_out = True
        duration = time.monotonic() - t0

    output = log_path.read_text(errors="replace")
    lines = output.splitlines()
    result_lines = [ln for ln in lines if ln.startswith("RESULT ")]
    failed = [ln.split()[1] for ln in lines if ln.startswith("CHECKPOINT_FAILED ")]
    outcome = classify(exit_code, timed_out, output)
    return {
        "test": _display(test),
        "project": _display(project_dir) if project else None,
        "passed": outcome == "pass",
        "outcome": outcome,
        "exit_code": exit_code,
        "timed_out": timed_out,
        "timeout_s": timeout,
        "duration_s": round(duration, 3),
        "result": result_lines[-1][len("RESULT "):] if result_lines else None,
        "checkpoints": [ln.split()[1] for ln in lines if ln.startswith("CHECKPOINT ")],
        "failed_checkpoint": failed[0] if failed else None,
        "log": _display(log_path.resolve()),
        "state": _display(state_path.resolve()) if state_path.exists() else None,
        "godot": godot_version(godot),
        "started_at": started.isoformat(timespec="seconds"),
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
    try:
        record = run_test(args.test, args.project, args.timeout, args.godot, args.logs)
    except FileNotFoundError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    append_result(record, args.results)
    print(json.dumps(record))
    return 0 if record["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
