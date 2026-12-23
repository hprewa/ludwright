"""Analyse a run-on-the-spot clip: key out the background and the model's shadow, measure
each frame, and find where the run pose comes back (the cycle).

python3 -I analyse_clip.py FRAMES_DIR OUT.json [SCALE]
"""
import glob, json, sys
import cv2
import numpy as np


def bg_colour(a, w=10):
    b = np.concatenate([a[:w].reshape(-1, 3), a[:, :w].reshape(-1, 3), a[:, -w:].reshape(-1, 3)])
    return np.median(b, 0)


def key(a):
    """alpha (0..1) of the character, with the background and its darker shadow removed."""
    a = a.astype(np.float32)
    bg = bg_colour(a)
    d = np.sqrt(((a - bg) ** 2).sum(-1))
    alpha = np.clip((d - 45) / 55, 0, 1)
    # pixels on the line from the background colour to black: the background seen through
    # the dark outline's soft edge (thin) or the model's shadow (a blob). k = how much
    # background is left in them.
    k = (a @ bg) / float(bg @ bg)
    resid = np.sqrt(((a - k[..., None] * bg) ** 2).sum(-1))
    on_line = (resid < 25) & (k < 1.02)
    alpha = np.where(on_line, np.clip((0.97 - k) / 0.85, 0, 1), alpha)
    sh = (k > 0.40) & (k < 0.985) & (resid < 22)
    sh = cv2.morphologyEx(sh.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)) > 0
    alpha[sh] = 0
    hard = (alpha > 0.5).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(hard, 8)
    if n <= 1:
        return alpha * 0, sh
    big = 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])
    keep = np.zeros_like(hard)
    for i in range(1, n):  # the body plus any part at least 0.5% of it (the feather can detach)
        if stats[i, cv2.CC_STAT_AREA] >= 0.005 * stats[big, cv2.CC_STAT_AREA]:
            keep[lab == i] = 1
    keep = cv2.dilate(keep, np.ones((5, 5), np.uint8))
    return alpha * keep, sh


def measure(a, alpha):
    m = alpha > 0.5
    ys, xs = np.where(m)
    y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    yellow = m & (r > 190) & (g > 140) & (b < 120) & (r - b > 100)
    yellow[: (y0 + y1) // 2] = False
    yy, yx = np.where(yellow)
    skin = m & (b > r + 30) & (b > 150)
    return {"top": int(y0), "low": int(y1), "left": int(x0), "right": int(x1),
            "height": int(y1 - y0), "hip_x": float(yx.mean()) if len(yx) else None,
            "hip_y": float(yy.mean()) if len(yy) else None, "area": int(m.sum()),
            "skin": int(skin.sum())}


def main(frames_dir, out, scale=0.5):
    scale = float(scale)
    files = sorted(glob.glob(f"{frames_dir}/*.png"))
    rows, small = [], []
    for f in files:
        a = cv2.cvtColor(cv2.imread(f), cv2.COLOR_BGR2RGB)
        if scale != 1:
            a = cv2.resize(a, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)
        alpha, sh = key(a)
        row = measure(a, alpha)
        row["shadow_px"] = int(sh.sum())
        rows.append(row)
        # premultiplied grey on black, for pose comparison
        g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32) * alpha
        small.append(np.dstack([g, alpha * 255]))
    s0 = small[0]
    for i, s in enumerate(small):
        u = (s0[..., 1] > 128) | (s[..., 1] > 128)
        rows[i]["diff_to_first"] = float(np.abs(s[..., 0] - s0[..., 0])[u].mean())
        inter = ((s0[..., 1] > 128) & (s[..., 1] > 128)).sum()
        rows[i]["iou_to_first"] = float(inter / max(u.sum(), 1))
        if i:
            p = small[i - 1]
            u2 = (p[..., 1] > 128) | (s[..., 1] > 128)
            rows[i]["step"] = float(np.abs(s[..., 0] - p[..., 0])[u2].mean())
        else:
            rows[i]["step"] = 0.0
    json.dump({"scale": scale, "frames": rows}, open(out, "w"))
    np.save(out.replace(".json", "_small.npy"), np.stack(small).astype(np.float16))


if __name__ == "__main__":
    main(*sys.argv[1:])
