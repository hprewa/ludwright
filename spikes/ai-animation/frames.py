#!/usr/bin/env python3
"""AI animation frames: key frames for a video model, and game frames cut from its clips.

The spike of 2026-12-22 (Kris and Bakasura), made reusable. No network, no model calls:
the person or the factory makes the images and clips; this script does everything after.

  frames.py keyframes --out DIR --ruler PX IMG [IMG ...]
      Put each key pose (a still on magenta) on a 16:9 magenta canvas at ONE shared scale,
      feet on one spot, with room around it, so a video model's clips line up.
      --ruler: a feature's width in source pixels that is the same in every pose (an anklet,
      a belt), measured per image by --ruler-colour; or give --scale to use one scale for all.

  frames.py cut --out DIR --world-height H [--from F --to T] [--every N] CLIP.mp4
      Split a clip into frames, key out its own background colour frame by frame (video
      models drift the shade), take the magenta out of edges and glows, crop, scale so the
      first frame's character is H world pixels tall (or --match FRAME.json from another clip,
      to match at a shared pose), anchor every frame at the clip's fixed foot spot (the camera
      is locked), and write WebP frames plus frames.json and a contact sheet.

  frames.py report CLIP.mp4
      Motion per frame, frames where the character touches the edge, and white bursts near
      the ground (impacts): what to pick --from, --to and the impact frame from.

  frames.py check DIR [NAME ...]
      The checks a set of frames must pass: height spread, feet on one line, no two frames
      the same, nothing cut off at the clip's edge, no jump in size where clips join.

Python 3, numpy, scipy, Pillow, ffmpeg on PATH.
"""
import argparse, json, os, subprocess, sys, tempfile, glob
import numpy as np
from PIL import Image
from scipy import ndimage

MAGENTA = (255, 0, 255)


def is_magenta(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (r > 170) & (b > 170) & (g < 110) & (np.abs(r - b) < 90)


def border_colour(a, w=10):
    """The background's own colour: the median of the frame's border."""
    return np.median(np.concatenate([a[:w].reshape(-1, 3), a[:, :w].reshape(-1, 3),
                                     a[:, -w:].reshape(-1, 3)]), 0)


def key_out(a, keep_ratio=0.0015):
    """RGBA from RGB on a flat key colour: soft alpha by distance from the border colour,
    small specks dropped, magenta pulled out of semi-transparent edges and glows."""
    a = a.astype(float)
    bg = border_colour(a)
    d = np.sqrt(((a - bg) ** 2).sum(-1))
    alpha = np.clip((d - 45) / 55, 0, 1)
    hard = ndimage.binary_opening(alpha > 0.5)
    lab, n = ndimage.label(hard)
    if n == 0:
        return None, None
    sizes = ndimage.sum(hard, lab, range(1, n + 1))
    keep = np.isin(lab, 1 + np.where(sizes > keep_ratio * sizes.max())[0])
    alpha *= ndimage.binary_dilation(keep, iterations=2)
    edge = (alpha > 0) & (alpha < 1)
    rgb = a.copy()
    rgb[edge] = np.clip((rgb[edge] - bg * (1 - alpha[edge, None])) / np.maximum(alpha[edge, None], .25), 0, 255)
    body = lab == 1 + np.argmax(sizes)  # the character, without loose feathers or sparks
    return np.dstack([rgb, alpha * 255]).astype(np.uint8), body


def bbox(mask):
    ys, xs = np.where(mask)
    return ys.min(), ys.max() + 1, xs.min(), xs.max() + 1


def touches_edge(body):
    return {"left": bool(body[:, :3].any()), "right": bool(body[:, -3:].any()), "top": bool(body[:3].any())}


def read_clip(path, every=1):
    tmp = tempfile.mkdtemp(prefix="frames-")
    subprocess.run(["ffmpeg", "-v", "error", "-i", path, f"{tmp}/%04d.png"], check=True)
    files = sorted(glob.glob(f"{tmp}/*.png"))
    return files[::every] if every > 1 else files


# ---------- keyframes ----------
def cmd_keyframes(args):
    W, H = args.width, args.height
    os.makedirs(args.out, exist_ok=True)
    poses = []
    for p in args.images:
        a = np.asarray(Image.open(p).convert("RGB")).astype(int)
        fg = ~is_magenta(a)
        fg = ndimage.binary_opening(fg, iterations=2)
        y0, y1, x0, x1 = bbox(fg)
        feet = y1 - 1
        low = fg[int(feet - 0.06 * (y1 - y0)):feet + 1]
        fx = np.where(low.any(0))[0].mean()
        poses.append((p, a, feet, fx, y1 - y0, x1 - x0))
    if args.scale:
        scales = [args.scale] * len(poses)
    else:  # one scale for all: the tallest and widest pose fits in the safe area
        s = min(min(H * args.fill / h, W * args.fill / w) for *_, h, w in poses)
        scales = [s] * len(poses)
    report = []
    for (p, a, feet, fx, h, w), s in zip(poses, scales):
        a = a.copy(); a[is_magenta(a)] = MAGENTA
        im = Image.fromarray(a.astype(np.uint8)).resize((int(a.shape[1] * s), int(a.shape[0] * s)), Image.LANCZOS)
        can = Image.new("RGB", (W, H), MAGENTA)
        can.paste(im, (int(W * args.foot_x - fx * s), int(H * args.foot_y - feet * s)))
        out = os.path.join(args.out, os.path.splitext(os.path.basename(p))[0] + ".png")
        can.save(out)
        report.append({"key": out, "scale": round(s, 4), "height_px": int(h * s)})
    json.dump({"canvas": [W, H], "foot": [args.foot_x, args.foot_y], "keys": report},
              open(os.path.join(args.out, "keyframes.json"), "w"), indent=1)
    print(json.dumps(report, indent=1))


# ---------- report ----------
def cmd_report(args):
    files = read_clip(args.clip)
    prev = None
    rows = []
    for i, f in enumerate(files):
        a = np.asarray(Image.open(f).convert("RGB"))
        small = np.asarray(Image.fromarray(a).resize((480, 270))).astype(int)
        motion = 0.0 if prev is None else float(np.abs(small - prev).mean())
        prev = small
        if i % args.every == 0:
            _, body = key_out(a)
            white = int((a[int(a.shape[0] * .6):] > 235).all(-1).sum())
            e = touches_edge(body) if body is not None else {}
            rows.append({"frame": i, "motion": round(motion, 1), "edge": [k for k, v in e.items() if v], "white_low": white})
    for r in rows:
        print(f"{r['frame']:4d}  motion {r['motion']:5.1f}  {'EDGE ' + ','.join(r['edge']) if r['edge'] else '':12s} {'white near the ground (impact, or a trail)' if r['white_low'] > 2000 else ''}")


# ---------- cut ----------
def cmd_cut(args):
    files = read_clip(args.clip)
    to = args.to if args.to is not None else len(files) - 1
    picks = list(range(args.frm, to + 1, args.every)) if not args.frames else [int(x) for x in args.frames.split(",")]
    os.makedirs(args.out, exist_ok=True)
    first = np.asarray(Image.open(files[0]).convert("RGB"))
    _, body0 = key_out(first)
    y0, y1, x0, x1 = bbox(body0)
    foot_y = y1 - 1
    low = body0[int(foot_y - 0.06 * (y1 - y0)):foot_y + 1]
    foot_x = float(np.where(low.any(0))[0].mean())
    if args.match:  # scale this clip so a shared pose matches its size in another clip
        m = json.load(open(args.match))
        ref_h = m["end_height_world"]
        mf = np.asarray(Image.open(files[args.match_frame]).convert("RGB"))
        _, mb = key_out(mf); a0, a1, *_ = bbox(mb)
        scale = ref_h / (a1 - a0)
    else:
        scale = args.world_height / (y1 - y0)
    pre = args.detail
    meta = {"clip": os.path.basename(args.clip), "scale": float(scale), "foot": [float(foot_x), int(foot_y)], "frames": []}
    sheet = []
    for n in picks:
        a = np.asarray(Image.open(files[n]).convert("RGB"))
        rgba, body = key_out(a)
        if rgba is None:
            continue
        ys, xs = np.where(rgba[..., 3] > 8)
        c0, c1, d0, d1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        k = scale * pre
        im = Image.fromarray(rgba[c0:c1, d0:d1]).resize((max(1, int((d1 - d0) * k)), max(1, int((c1 - c0) * k))), Image.LANCZOS)
        name = f"{args.name}_{n:04d}.webp"
        im.save(os.path.join(args.out, name), "WEBP", quality=85, method=6)
        b0, b1, e0, e1 = bbox(body)
        meta["frames"].append({"file": name, "source_frame": n, "detail": pre,
                               "ax": round((foot_x - d0) * k), "ay": round((foot_y - c0) * k),
                               "height_world": round((b1 - b0) * scale, 1),
                               "feet_world": round((b1 - 1 - foot_y) * scale, 1),
                               "edge": [s for s, v in touches_edge(body).items() if v]})
        sheet.append(im)
    # the clip's first and last frames are the key poses it shares with its neighbours
    for key, f in (("start_height_world", files[0]), ("end_height_world", files[-1])):
        _, b = key_out(np.asarray(Image.open(f).convert("RGB"))); q0, q1, *_ = bbox(b)
        meta[key] = round((q1 - q0) * scale, 1)
    json.dump(meta, open(os.path.join(args.out, f"{args.name}.json"), "w"), indent=1)
    if sheet:
        h = max(i.height for i in sheet); w = sum(i.width for i in sheet) + 10 * len(sheet)
        cs = Image.new("RGBA", (w, h), (40, 55, 80, 255)); x = 0
        for i in sheet:
            cs.alpha_composite(i, (x, h - i.height)); x += i.width + 10
        cs.save(os.path.join(args.out, f"{args.name}_sheet.png"))
    print(f"{len(meta['frames'])} frames, scale {scale:.4f}, written to {args.out}")


# ---------- check ----------
def cmd_check(args):
    problems = []
    paths = [os.path.join(args.dir, n + ".json") for n in args.order] if args.order else sorted(glob.glob(os.path.join(args.dir, "*.json")))
    metas = [m for m in (json.load(open(p)) for p in paths) if "frames" in m]
    for m in metas:
        fr = m["frames"]
        hs = [f["height_world"] for f in fr]
        if hs and (max(hs) - min(hs)) / max(hs) > args.height_spread:
            problems.append(f"{m['clip']}: height spread {100 * (max(hs) - min(hs)) / max(hs):.0f}% (limit {100 * args.height_spread:.0f}%) - fine for a crouch or a lunge, check it")
        for f in fr:
            if abs(f["feet_world"]) > args.feet * f["height_world"]:
                problems.append(f"{m['clip']} {f['file']}: feet {f['feet_world']} px off the ground line (limit {100 * args.feet:.1f}% of height)")
            if f["edge"]:
                problems.append(f"{m['clip']} {f['file']}: cut off at the clip's {','.join(f['edge'])} edge - regenerate with more room")
        prev = None
        for f in fr:
            a = np.asarray(Image.open(os.path.join(args.dir, f["file"])).convert("RGBA").resize((64, 64))).astype(int)
            if prev is not None and np.abs(a - prev).mean() < args.duplicate:
                problems.append(f"{m['clip']} {f['file']}: same as the frame before")
            prev = a
    for a, b in zip(metas, metas[1:]):  # where clips join, the shared pose should be the same size
        ha, hb = a["end_height_world"], b["start_height_world"]
        if abs(ha - hb) / max(ha, hb) > args.join:
            problems.append(f"{a['clip']} -> {b['clip']}: size jumps {100 * abs(ha - hb) / max(ha, hb):.0f}% where they join - cut the second with --match")
    print("\n".join(problems) if problems else "All checks pass.")
    sys.exit(1 if problems else 0)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("keyframes"); k.add_argument("images", nargs="+"); k.add_argument("--out", required=True)
    k.add_argument("--width", type=int, default=3840); k.add_argument("--height", type=int, default=2160)
    k.add_argument("--fill", type=float, default=0.6, help="largest pose's share of the canvas")
    k.add_argument("--foot-x", type=float, default=0.5); k.add_argument("--foot-y", type=float, default=0.86)
    k.add_argument("--scale", type=float, help="one scale for every image, when their sources share a ruler")
    r = sub.add_parser("report"); r.add_argument("clip"); r.add_argument("--every", type=int, default=4)
    c = sub.add_parser("cut"); c.add_argument("clip"); c.add_argument("--out", required=True); c.add_argument("--name", required=True)
    c.add_argument("--world-height", type=float, default=170, help="the first frame's character height in game pixels")
    c.add_argument("--from", dest="frm", type=int, default=0); c.add_argument("--to", type=int)
    c.add_argument("--every", type=int, default=4); c.add_argument("--frames", help="exact frame numbers, comma-separated")
    c.add_argument("--match", help="the previous clip's json: this clip's --match-frame (default its first) gets that clip's last-frame size")
    c.add_argument("--match-frame", type=int, default=0)
    c.add_argument("--detail", type=float, default=1.5, help="stored detail over game size, for sharp screens")
    ch = sub.add_parser("check"); ch.add_argument("dir"); ch.add_argument("order", nargs="*", help="cut names in play order, for the join check")
    ch.add_argument("--height-spread", type=float, default=0.25); ch.add_argument("--feet", type=float, default=0.025, help="share of height")
    ch.add_argument("--duplicate", type=float, default=1.5); ch.add_argument("--join", type=float, default=0.06)
    a = p.parse_args()
    {"keyframes": cmd_keyframes, "report": cmd_report, "cut": cmd_cut, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    main()
