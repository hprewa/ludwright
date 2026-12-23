"""Which way Krish faces in every frame of a clip: match his three-quarter face (from the run
key frame) and its mirror image. Prints a compact timeline: R = facing right, L = left,
. = neither clearly (front, back or mid-turn).

python3 -I facing.py KEYFRAME.png CLIP.mp4 [CLIP.mp4 ...]
"""
import subprocess, sys
import cv2
import numpy as np

HALF = (960, 540)


def frames(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={HALF[0]}:{HALF[1]}",
                          "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, HALF[1], HALF[0])


def face_template(kf_path):
    kf = cv2.imread(kf_path, cv2.IMREAD_GRAYSCALE)
    ox, oy, s = 667, 532, 0.986
    x0, y0, x1, y1 = [int(t) for t in (ox + 1270 * s, oy + 330 * s, ox + 1560 * s, oy + 640 * s)]
    return kf[y0:y1, x0:x1]


def best_scale(g, tpl):
    best = (-1, 1)
    for sc in np.arange(0.15, 0.50, 0.005):
        t = cv2.resize(tpl, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
        for tt in (t, t[:, ::-1]):
            mx = cv2.matchTemplate(g, tt, cv2.TM_CCOEFF_NORMED).max()
            if mx > best[0]:
                best = (mx, sc)
    return best[1]


def main(kf_path, *clips):
    tpl = face_template(kf_path)
    for c in clips:
        fr = frames(c)
        sc = best_scale(fr[0], tpl)
        ts = [cv2.resize(tpl, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) for s in (sc * 0.95, sc, sc * 1.05)]
        line, rows = [], []
        for g in fr:
            r = max(cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED).max() for t in ts)
            l = max(cv2.matchTemplate(g, t[:, ::-1].copy(), cv2.TM_CCOEFF_NORMED).max() for t in ts)
            rows.append((r, l))
            line.append("R" if r > l + 0.08 and r > 0.45 else "L" if l > r + 0.08 and l > 0.45 else ".")
        s = "".join(line)
        print(f"{c.split('/')[-1]} scale {sc:.3f}")
        for i in range(0, len(s), 48):
            print(f"  {i + 1:3d} {s[i:i + 48]}")


if __name__ == "__main__":
    main(*sys.argv[1:])
