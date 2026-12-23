"""Key frames for the Krish run test: standing (sheet's three-quarter view), the run pose,
and the run pose mirrored, on one 16:9 magenta canvas each.

Differs from frames.py keyframes in two ways the run test needs:
  - scale from the head: the run pose's head is matched to the sheet's (template match),
    because a running pose is shorter than a standing one;
  - horizontal anchor on the hips (the dhoti's centre), not the feet, so he runs on the spot
    and the start, stop and turn don't shift his body.
Feet: each pose's lowest point sits on one ground line.
"""
import json, sys
import cv2
import numpy as np
from PIL import Image

W, H = 3840, 2160
GROUND_Y = int(0.86 * H)      # lowest foot pixel
HIP_X = W // 2                # dhoti centre
FILL = 0.6                    # standing height as a share of the canvas height
MAGENTA = np.array([255, 0, 255])


def is_magenta(a):
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    return (r > 170) & (b > 170) & (g < 110) & (np.abs(r - b) < 90)


def head_scale(stand_bgr, run_bgr):
    """Scale of the run pose's head against the sheet's, by template match over sizes."""
    out = []
    for box in [(290, 500, 150, 420), (150, 560, 0, 460)]:  # face; head with hair, no feather
        y0, y1, x0, x1 = box
        tpl = cv2.cvtColor(stand_bgr[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
        g = cv2.cvtColor(run_bgr, cv2.COLOR_BGR2GRAY)
        best = (-1, 1.0)
        for s in np.arange(0.85, 1.20, 0.0025):
            t = cv2.resize(tpl, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
            r = cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED)
            mx = float(r.max())
            if mx > best[0]:
                best = (mx, float(s))
        out.append(best)
    return out


def prep(path):
    im = Image.open(path)
    if im.mode == "RGBA":
        bg = Image.new("RGBA", im.size, (255, 0, 255, 255))
        bg.alpha_composite(im)
        im = bg
    a = np.asarray(im.convert("RGB")).astype(np.uint8).copy()
    a[is_magenta(a.astype(int))] = MAGENTA
    return a


def anchors(a):
    """Lowest foreground row, and the dhoti's centre x (its yellow, in the lower half)."""
    fg = ~is_magenta(a.astype(int))
    ys, xs = np.where(fg)
    y0, y1 = ys.min(), ys.max()
    r, g, b = [a[..., i].astype(int) for i in range(3)]
    yellow = (r > 200) & (g > 150) & (b < 120) & (r - b > 110)
    yellow[: (y0 + y1) // 2] = False
    yy, yx = np.where(yellow)
    return int(y1), float(yx.mean()), int(y1 - y0), int(yellow.sum())


def place(a, s, name, out_dir):
    im = Image.fromarray(a).resize((round(a.shape[1] * s), round(a.shape[0] * s)), Image.LANCZOS)
    b = np.asarray(im).copy()
    b[is_magenta(b.astype(int))] = MAGENTA
    low, hip, h, _ = anchors(b)
    can = Image.new("RGB", (W, H), (255, 0, 255))
    ox, oy = round(HIP_X - hip), GROUND_Y - low
    can.paste(Image.fromarray(b), (ox, oy))
    can.save(f"{out_dir}/{name}.png")
    return {"key": f"{name}.png", "scale": round(s, 4), "height_px": h, "offset": [ox, oy]}


def main(stand_path, run_path, out_dir):
    stand, run = prep(stand_path), prep(run_path)
    m = head_scale(cv2.cvtColor(stand, cv2.COLOR_RGB2BGR), cv2.cvtColor(run, cv2.COLOR_RGB2BGR))
    rel = float(np.mean([s for _, s in m]))  # run head / sheet head
    s_stand = FILL * H / anchors(stand)[2]
    s_run = s_stand / rel
    keys = [place(stand, s_stand, "krish_standing", out_dir),
            place(run, s_run, "krish_run", out_dir),
            place(run[:, ::-1].copy(), s_run, "krish_run_left", out_dir)]
    info = {"canvas": [W, H], "ground_y": GROUND_Y, "hip_x": HIP_X,
            "head_match": [{"score": round(sc, 3), "scale": round(s, 4)} for sc, s in m],
            "run_head_vs_sheet": round(rel, 4), "keys": keys}
    json.dump(info, open(f"{out_dir}/keyframes.json", "w"), indent=1)
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:4])
