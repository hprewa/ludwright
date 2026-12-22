"""A 60 fps clip of each of a game's tests, as the test plays it, recorded with no GPU.

    python3 .ludwright/tools/clip.py record [TEST ...] [--out clips]

Run from a game repo's root; it records every test in ludwright.json's "tests" by default. The game
workflow's clip job runs it (.github/workflows/game.yml), and its record job keeps the clips with the
run, so the run's page in the evaluator plays them.

Headless Godot draws nothing: with --headless, Movie Maker stops before it writes a frame. So each
test runs as the runner runs it (runner/run.py), but on a screen: a virtual one (Xvfb, through
xvfb-run) when there is no DISPLAY, with OpenGL drawn in software (Mesa's llvmpipe), so no GPU is
needed. Godot's Movie Maker writes every frame at a fixed 60 fps however long each takes to draw:
the clip is the game at 60 fps on any machine, and says nothing about how fast a device draws it.
ffmpeg makes the frames and their sound an H.264 MP4, which phones and browsers play.

Each clip is checked: Godot wrote frames, the MP4 holds every one at 60 fps, the test passed while
it was recorded, and its frames aren't all the same, as a clip where nothing changes shows nothing
moving, or nothing drawn. It writes <out>/<test>.mp4, <out>/<test>.log (Godot's output) and
<out>/clips.json, and exits 1 when any clip has a problem.
"""

import argparse
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

LUDWRIGHT = Path(__file__).resolve().parent.parent
if str(LUDWRIGHT) not in sys.path:
    sys.path.insert(0, str(LUDWRIGHT))
from runner.run import Blocked, find_godot  # noqa: E402
from tools import game  # noqa: E402

FPS = 60
TIMEOUT = 600  # seconds for one test: in software, Movie Maker can be slower than real time
# Larger than any game's window, so Xvfb never shrinks one to fit.
SCREEN = "-screen 0 4096x4096x24"
SIZE = re.compile(r"recording movie in (\d+)\D(\d+) @")
DEVICE = re.compile(r"Using Device: (.+)")


def screen():
    """What to run Godot in so it has a screen: nothing where there is one, else xvfb-run."""
    if not sys.platform.startswith("linux") or os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"):
        return []
    if not shutil.which("xvfb-run"):
        raise SystemExit("No screen to draw on: set DISPLAY, or install Xvfb (apt-get install xvfb xauth), "
                         "which this runs Godot in.")
    return ["xvfb-run", "-a", "-s", SCREEN]


def play(cmd, log, env):
    """Run Godot with its output in log; its exit code, or None when it was stopped at the timeout."""
    with open(log, "w") as out:
        # Its own process group, so a timeout stops xvfb-run, Xvfb and Godot together.
        proc = subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT, start_new_session=True, env=env)
        try:
            return proc.wait(timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            proc.wait()
            out.write(f"\n[clip] still running after {TIMEOUT} s: stopped\n")
            return None


def encode(frames, mp4):
    """Movie Maker's frames and sound as an H.264 MP4 at 60 fps, which phones and browsers play."""
    sound = frames / "frame.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", str(frames / "frame%08d.png"),
                    *(["-i", str(sound)] if sound.is_file() else []),
                    # H.264 at 4:2:0 needs even sides: a window with an odd one gets a line of padding.
                    "-vf", "pad=ceil(iw/2)*2:ceil(ih/2)*2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", str(mp4)],
                   check=True, capture_output=True, text=True)


def probe(mp4):
    """The MP4's codec, frame rate and number of frames, as ffprobe reads them back."""
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_frames", "-show_entries",
                          "stream=codec_name,r_frame_rate,nb_read_frames", "-of", "json", str(mp4)],
                         check=True, capture_output=True, text=True).stdout
    stream = json.loads(out)["streams"][0]
    return stream["codec_name"], stream["r_frame_rate"], int(stream["nb_read_frames"])


def record_one(godot, repo, config, test, out, display):
    """One test's clip in out/, and its row for clips.json, with its problems."""
    stem = Path(test).stem
    row = {"test": test, "clip": f"{stem}.mp4", "log": f"{stem}.log", "frames": 0, "fps": FPS, "seconds": 0,
           "size": None, "renderer": None, "different_frames": 0, "test_exit": None, "problems": []}
    log, mp4 = out / row["log"], out / row["clip"]
    with tempfile.TemporaryDirectory(prefix="ludwright-clip-") as tmp:
        frames = Path(tmp)
        cmd = [*display, godot, "--rendering-driver", "opengl3", "--disable-vsync", "--fixed-fps", str(FPS),
               "--write-movie", str(frames / "frame.png"), "--path", str(repo / config["game"]), "-s", str(repo / test)]
        row["test_exit"] = play(cmd, log, {**os.environ, "WRIGHT_STATE": str(frames / "state.json")})
        text = log.read_text(errors="replace")
        written = sorted(frames.glob("frame*.png"))
        row.update(frames=len(written), seconds=round(len(written) / FPS, 3))
        if size := SIZE.search(text):
            row["size"] = f"{size[1]}x{size[2]}"
        if device := DEVICE.search(text):
            row["renderer"] = device[1].strip()
        if not written:
            row["problems"].append(f"{test}: Godot wrote no frame: it needs a screen to draw on (Xvfb) and OpenGL "
                                   f"(Mesa), and headless Godot draws nothing. Its output: {log}")
            return row
        row["different_frames"] = len({hashlib.sha256(p.read_bytes()).hexdigest() for p in written})
        try:
            encode(frames, mp4)
        except subprocess.CalledProcessError as e:
            row["problems"].append(f"{test}: ffmpeg couldn't make its MP4: {(e.stderr or '').strip()[-300:]}")
            return row
    codec, rate, count = probe(mp4)
    if (codec, rate, count) != ("h264", f"{FPS}/1", row["frames"]):
        row["problems"].append(f"{test}: its MP4 holds {count} {codec} frames at {rate} fps, not the "
                               f"{row['frames']} Godot wrote at {FPS}")
    if row["different_frames"] < 2:
        row["problems"].append(f"{test}: every frame of its clip is the same, so it shows nothing moving, or "
                               "nothing drawn")
    if row["test_exit"] is None:
        row["problems"].append(f"{test}: still running after {TIMEOUT} s, so it was stopped: see {log}")
    elif row["test_exit"] != 0:
        row["problems"].append(f"{test}: the test failed while it was recorded (exit {row['test_exit']}): see {log}")
    return row


def cmd_record(args):
    repo = Path.cwd()
    try:
        config = game.load(repo)
    except game.ConfigError as e:
        raise SystemExit(str(e))
    tests = args.tests or config["tests"]
    missing = [t for t in tests if not (repo / t).is_file()]
    if missing:
        raise SystemExit(f"No such test: {', '.join(missing)}")
    display = screen()
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise SystemExit(f"{tool} isn't installed: install ffmpeg (apt-get install ffmpeg), which makes the clips.")
    try:
        godot = find_godot()
    except Blocked as e:
        raise SystemExit(str(e))
    # Import the game's assets first, as the web export does (tools/export_web.sh): a fresh checkout has none.
    subprocess.run([godot, "--headless", "--path", str(repo / config["game"]), "--import"],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=TIMEOUT)
    out = Path(args.out)
    if out.exists():
        shutil.rmtree(out)  # a run's clips replace the last run's
    out.mkdir(parents=True)
    rows = []
    for test in tests:
        row = record_one(godot, repo, config, test, out, display)
        rows.append(row)
        if (out / row["clip"]).is_file():
            print(f"{test}: {out / row['clip']}, {row['frames']} frames at {FPS} fps ({row['seconds']:.2f} s), "
                  f"{row['size']}, drawn by {row['renderer']}, {row['different_frames']} different frames")
        for problem in row["problems"]:
            print(problem)
    (out / "clips.json").write_text(json.dumps(rows, indent=1))
    recorded = sum((out / r["clip"]).is_file() for r in rows)
    problems = sum(len(r["problems"]) for r in rows)
    print(f"Clips: {recorded} of {len(rows)} recorded, {problems} problem{'s' * (problems != 1)}.")
    return 1 if problems else 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = p.add_subparsers(dest="cmd", required=True)
    rec = sub.add_parser("record", help="a 60 fps clip of each test, as it plays")
    rec.add_argument("tests", nargs="*", help="tests to record, from the repo's root (default: ludwright.json's)")
    rec.add_argument("--out", default="clips", help="where the clips go (default: clips/)")
    args = p.parse_args(argv)
    return cmd_record(args)


if __name__ == "__main__":
    sys.exit(main())
