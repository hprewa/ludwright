"""Cut frames from a clip into transparent game frames: background and the model's shadow
keyed out, magenta pulled out of the edges, every frame kept where the locked camera put it.

python3 -I cut_clip.py FRAMES_DIR FIRST LAST OUT_DIR NAME
"""
import json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse_clip import key, bg_colour


def rgba(a):
    alpha, _ = key(a)
    bg = bg_colour(a.astype(np.float32))
    rgb = a.astype(np.float32)
    edge = (alpha > 0) & (alpha < 1)
    rgb[edge] = np.clip((rgb[edge] - bg * (1 - alpha[edge, None])) / np.maximum(alpha[edge, None], .25), 0, 255)
    # despill a 3-pixel band along the edge: take out the magenta (red and blue above green)
    # that video compression smears into the outline
    band = cv2.dilate((alpha < 0.5).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    # and anywhere the colour is plainly magenta or purple (Krish has none): the video
    # model's half-faded limbs, mixed with the background
    purple = ((rgb[..., 0] - rgb[..., 1]) > 40) & ((rgb[..., 2] - rgb[..., 1]) > 40)
    m = np.clip(np.minimum(rgb[..., 0], rgb[..., 2]) - rgb[..., 1], 0, None) * (band | purple)
    rgb[..., 0] -= m
    rgb[..., 2] -= m
    return np.dstack([rgb, alpha * 255]).astype(np.uint8)


def main(frames_dir, first, last, out_dir, name):
    first, last = int(first), int(last)
    os.makedirs(out_dir, exist_ok=True)
    frames = []
    for i in range(first, last + 1):
        a = cv2.cvtColor(cv2.imread(f"{frames_dir}/{i:04d}.png"), cv2.COLOR_BGR2RGB)
        frames.append((i, rgba(a)))
    al = np.stack([f[..., 3] > 128 for _, f in frames])
    ys, xs = np.where(al.any(0))
    pad = 12
    y0, y1 = max(ys.min() - pad, 0), ys.max() + pad
    x0, x1 = max(xs.min() - pad, 0), xs.max() + pad
    lows = [int(np.where(m.any(1))[0].max()) for m in al]
    ground = max(lows)                      # the planted foot's level, in clip pixels
    rows = []
    for (i, f), low in zip(frames, lows):
        crop = f[y0:y1 + 1, x0:x1 + 1]
        fn = f"{name}_{i:04d}.png"
        cv2.imwrite(os.path.join(out_dir, fn), cv2.cvtColor(crop, cv2.COLOR_RGBA2BGRA))
        rows.append({"file": fn, "clip_frame": i, "lowest_y": low})
    info = {"name": name, "first": first, "last": last, "box": [int(x0), int(y0), int(x1), int(y1)],
            "ground_y_in_box": int(ground - y0), "frames": rows}
    json.dump(info, open(os.path.join(out_dir, f"{name}.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in info.items() if k != "frames"}))


if __name__ == "__main__":
    main(*sys.argv[1:6])
