"""Build a character's moves for the move lab: sprite sheets and hero.json, with where each
move joins the loop and how fast he travels on each of its frames.

MOVES holds the run test's numbers (Kris's clips, 23 December): each move's clip, its frames
and its speed profile, given per clip frame as a share of the run speed (1 running, 0 standing,
-1 running the other way) and written per kept frame. main() says where each move enters and
leaves the loop, aligns it there, and spreads the nudge over the move so both ends meet.
"""
import json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sprites import read_frames, to_sprite, shift, mirror, dif, align, maps, CLIPS

OUT = "hero"
HOLD_MIN = 14


def lerp_speed(points):
    """points: [(clip_frame, speed)...] -> function of clip frame (linear between points)"""
    xs, ys = zip(*points)
    return lambda f: float(np.interp(f, xs, ys))


MOVES = {
    # name: clip, frames, speed profile
    "start": ("2184", range(11, 33), [(11, 0), (16, 0.05), (32, 1)]),
    "stop": ("2185", range(30, 129), [(30, 1), (45, 1), (60, 0), (128, 0)]),
    "turn": ("2189", range(39, 109), [(39, 1), (54, 1), (72, 0), (97, 0), (108, -1)]),
    "qstop": ("2194", range(83, 123), [(83, 1), (100, 1), (116, 0), (122, 0)]),
    "qturn": ("2195", range(47, 76), [(47, 1), (55, 1), (60, 0), (62, 0), (70, -1), (75, -1)]),
}


def compress(fs, idx):
    keep = [0]
    for i in range(1, len(fs) - 1):
        if dif(fs[i], fs[keep[-1]]) >= HOLD_MIN:
            keep.append(i)
    keep.append(len(fs) - 1)
    return [fs[i] for i in keep], [idx[i] for i in keep]


def drift(fs, o_in, o_out):
    n = len(fs) - 1
    out = []
    for i, f in enumerate(fs):
        p = i / n if n else 0
        p = p * p * (3 - 2 * p)
        out.append(shift(f, o_in[0] + (o_out[0] - o_in[0]) * p, o_in[1] + (o_out[1] - o_in[1]) * p))
    return out


def best_entry(L, C, kmax):
    """the smoothest hand-over from loop frame p to move frame k, for k up to kmax"""
    best = []
    for k in range(max(0, kmax - 6), kmax + 1):
        for p in range(21):
            best.append((dif(L[p], C[k]), p, k))
    best.sort()
    return best[:6]


def main():
    os.makedirs(OUT, exist_ok=True)
    loop_raw = read_frames(CLIPS["loop"], list(range(141, 162)))
    L = [to_sprite(loop_raw[i], maps["loop"]["M"]) for i in range(141, 162)]
    LM = [mirror(f) for f in L]
    moves, report = {}, {}
    for name, (clip, rng, prof) in MOVES.items():
        idx = list(rng)
        raw = read_frames(CLIPS[clip], idx)
        fs = [to_sprite(raw[i], maps[clip]["M"]) for i in idx]
        fs, kept = compress(fs, idx)
        moves[name] = {"frames": fs, "kept": kept, "speed": [lerp_speed(prof)(f) for f in kept]}
        report[f"{name} keeps"] = f"{len(kept)} of {len(idx)}"
        print(name, report[f"{name} keeps"], flush=True)
    # entries and exits (loop indices 0..20 = clip frames 141..161)
    J = {}
    J["stop"] = dict(enter=align(moves["stop"]["frames"][0], L[0]))           # f30 on loop 141
    J["turn"] = dict(enter=align(moves["turn"]["frames"][0], L[10]))          # f39 on loop 151
    J["qstop"] = dict(enter=align(moves["qstop"]["frames"][0], L[20]))        # f83 on loop 161
    J["qturn"] = dict(enter=align(moves["qturn"]["frames"][0], L[19]))        # f47 on loop 160
    J["start"] = dict(leave=align(moves["start"]["frames"][-1], L[19]))       # f32 on loop 160
    J["turn"]["leave"] = align(moves["turn"]["frames"][-1], LM[2])            # f108 on mirrored 143
    J["qturn"]["leave"] = align(moves["qturn"]["frames"][-1], LM[1])          # f75 on mirrored 142
    for n, j in J.items():
        for k, v in j.items():
            report[f"{n} {k}"] = [round(v[0], 1), v[1], v[2]]
    stop = drift(moves["stop"]["frames"], J["stop"]["enter"][1:], J["stop"]["enter"][1:])
    idle = stop[-1]
    J["start"]["enter"] = align(moves["start"]["frames"][0], idle)
    J["qstop"]["leave"] = align(moves["qstop"]["frames"][-1], idle)
    # the breathing idle: frames 67-122 of the standing clip loop back to 67; it sits where the
    # old still idle stood, and every stop melts into it
    il_idx = list(range(67, 123))
    raw = read_frames(CLIPS["2196"], il_idx)
    il = [to_sprite(raw[i], maps["2196"]["M"]) for i in il_idx]
    d_idle = align(il[0], idle)
    il = [shift(f, d_idle[1], d_idle[2]) for f in il]
    report["idle loop placed on the old still idle"] = [round(d_idle[0], 1), d_idle[1], d_idle[2]]
    ist = [dif(il[i], il[(i + 1) % len(il)]) for i in range(len(il))]
    report["idle loop step median / seam"] = f"{np.median(ist[:-1]):.1f} / {ist[-1]:.1f}"
    out = {
        "loop": L, "idle": il, "stop": stop,
        "start": drift(moves["start"]["frames"], J["start"]["enter"][1:], J["start"]["leave"][1:]),
        "turn": drift(moves["turn"]["frames"], J["turn"]["enter"][1:], J["turn"]["leave"][1:]),
        "qstop": drift(moves["qstop"]["frames"], J["qstop"]["enter"][1:], J["qstop"]["leave"][1:]),
        "qturn": drift(moves["qturn"]["frames"], J["qturn"]["enter"][1:], J["qturn"]["leave"][1:]),
    }
    # late entries: hand over from the loop as near as possible to where each move leaves the run
    starts_at = {}  # the first frame where each move slows down: where it leaves the run
    for name in ("stop", "turn", "qstop", "qturn"):
        sp = moves[name]["speed"]
        starts_at[name] = next(i for i, v in enumerate(sp) if v < 0.98)
    entries = {}
    for name in ("stop", "turn", "qstop", "qturn"):
        b = best_entry(L, out[name], max(1, starts_at[name] - 1))
        entries[name] = {"after_loop": b[0][1], "move_frame": b[0][2], "step": round(b[0][0], 1)}
        report[f"{name} hand-over candidates (step, loop, frame)"] = [(round(d, 1), p, k) for d, p, k in b]
    steps = [dif(L[i], L[(i + 1) % 21]) for i in range(21)]
    report["loop step median / max"] = f"{np.median(steps):.1f} / {max(steps):.1f}"
    report["start -> loop 20"] = round(dif(out["start"][-1], L[20]), 1)
    report["turn -> mirrored loop 3"] = round(dif(out["turn"][-1], LM[3]), 1)
    report["qturn -> mirrored loop 2"] = round(dif(out["qturn"][-1], LM[2]), 1)
    report["qstop end vs idle loop (cross-faded)"] = round(dif(out["qstop"][-1], out["idle"][0]), 1)
    report["stop end vs idle loop (cross-faded)"] = round(dif(out["stop"][-1], out["idle"][0]), 1)
    report["idle loop vs start's first frame (cross-faded)"] = round(min(dif(f, out["start"][0]) for f in out["idle"]), 1)
    for name in ("start", "stop", "turn", "qstop", "qturn"):
        st = [dif(out[name][i], out[name][i + 1]) for i in range(len(out[name]) - 1)]
        report[f"{name} step median / max"] = f"{np.median(st):.1f} / {max(st):.1f}"
    for k, v in report.items():
        print(f"  {k}: {v}")
    # sheets
    union = np.zeros(L[0].shape[:2], bool)
    for fs in out.values():
        for f in fs:
            union |= f[..., 3] > 4
    ys, xs = np.where(union)
    cx0, cy0, cx1, cy1 = xs.min() - 2, ys.min() - 2, xs.max() + 3, ys.max() + 3
    meta = {"frame_w": int(cx1 - cx0), "frame_h": int(cy1 - cy0), "anchor_x": float(L[0].shape[1] / 2 - cx0),
            "moves": {}, "entries": entries, "starts_at": starts_at}
    for name, fs in out.items():
        cols = min(len(fs), 10)
        rows_ = -(-len(fs) // cols)
        tiles = [f[cy0:cy1, cx0:cx1] for f in fs] + [np.zeros_like(fs[0][cy0:cy1, cx0:cx1])] * (rows_ * cols - len(fs))
        sheet = np.concatenate([np.concatenate(tiles[r * cols:(r + 1) * cols], axis=1) for r in range(rows_)], axis=0)
        a = sheet[..., 3:4] / 255
        rgb = np.where(a > 0, sheet[..., :3] / np.maximum(a, 1e-3), 0)
        img = np.dstack([np.clip(rgb, 0, 255), sheet[..., 3]]).astype(np.uint8)
        assert cv2.imwrite(f"{OUT}/{name}.webp", cv2.cvtColor(img, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_WEBP_QUALITY, 92])
        m = {"sheet": f"{name}.webp", "frames": len(fs), "cols": cols}
        if name in moves:
            m["clip_frames"] = moves[name]["kept"]
            m["speed"] = [round(v, 3) for v in moves[name]["speed"]]
        meta["moves"][name] = m
    lows = [int(np.where((f[cy0:cy1, cx0:cx1, 3] > 128).any(1))[0].max()) for f in L]
    meta["ground_y"] = max(lows)
    meta["report"] = report
    json.dump(meta, open(f"{OUT}/hero.json", "w"), indent=1)
    print("frame", meta["frame_w"], meta["frame_h"], "anchor", meta["anchor_x"], "ground", meta["ground_y"])
    print("entries", entries, "starts_at", starts_at)


if __name__ == "__main__":
    main()
