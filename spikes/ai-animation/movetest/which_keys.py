"""For each clip: map its framing onto the key frames' canvas (from the face in its first
frame), then say which key frame its first and last frames match best (IoU of silhouettes).

python3 -I which_keys.py CLIP.mp4 [...]
"""
import os, subprocess, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_other_foot import face_map, to_canvas

KEYS = {k: f"keyframes/krish_{k}.png" for k in ["standing", "run", "run_other_foot", "run_left"]}


def grab(path, t):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", path, "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3).copy()


def key_mask(p):
    a = cv2.imread(p)
    b, g, r = [a[..., i].astype(int) for i in range(3)]
    return ~((r > 170) & (b > 170) & (g < 110))


def main(*clips):
    kf = cv2.imread(KEYS["run"])
    H, W = kf.shape[:2]
    masks = {k: key_mask(p) for k, p in KEYS.items()}
    for c in clips:
        first, last = grab(c, 0), grab(c, 7.93)
        M, score, sc = face_map(kf, first)
        out = []
        for name, fr in (("first", first), ("last", last)):
            _, a = to_canvas(fr, M, (W, H))
            m = a > 0.5
            ious = {k: (m & km).sum() / max((m | km).sum(), 1) for k, km in masks.items()}
            best = max(ious, key=ious.get)
            out.append(f"{name}: {best} {ious[best]:.2f} (" + ", ".join(f"{k} {v:.2f}" for k, v in ious.items()) + ")")
        print(f"{os.path.basename(c)}  face {score:.2f}, zoom {sc * 2:.2f}x of the key frame")
        for o in out:
            print("   ", o)


if __name__ == "__main__":
    main(*sys.argv[1:])
