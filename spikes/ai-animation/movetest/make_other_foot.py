"""The other-foot key frame: a frame from the run loop clip, keyed and put on the key frames'
16:9 magenta canvas exactly where the clip had it relative to the run pose. The clip's
framing is found by matching the run pose's face between the key frame and the clip's
first frame (video models zoom), so frame N lands at the key frames' scale and spot.

python3 -I make_other_foot.py KEYFRAME.png CLIP_FIRST.png CLIP_FRAME.png OUT.png CHECK.png
"""
import os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cut_clip import rgba


def face_map(kf, v, src_offset=(667, 532), src_scale=0.986):
    ox, oy = src_offset
    s = src_scale
    x0, y0, x1, y1 = [int(t) for t in (ox + 1270 * s, oy + 330 * s, ox + 1560 * s, oy + 640 * s)]
    tpl = cv2.cvtColor(kf[y0:y1, x0:x1], cv2.COLOR_BGR2GRAY)
    g = cv2.cvtColor(v, cv2.COLOR_BGR2GRAY)
    best = (-1, 0, None)
    for sc in np.arange(0.40, 1.20, 0.0025):
        t = cv2.resize(tpl, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
        if t.shape[0] >= g.shape[0] or t.shape[1] >= g.shape[1]:
            continue
        r = cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(r)
        if mx > best[0]:
            best = (mx, sc, loc)
    score, sc, (lx, ly) = best
    k = 1 / sc  # clip pixels -> canvas pixels
    M = np.float32([[k, 0, x0 - lx * k], [0, k, y0 - ly * k]])
    return M, score, sc


def to_canvas(frame_bgr, M, size):
    f = rgba(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)).astype(np.float32)
    w = cv2.warpAffine(f, M, size, flags=cv2.INTER_LANCZOS4, borderValue=(0, 0, 0, 0))
    a = np.clip(w[..., 3:4] / 255, 0, 1)
    can = w[..., :3] * a + np.array([255, 0, 255], np.float32) * (1 - a)
    return np.clip(can, 0, 255).astype(np.uint8), a[..., 0]


def main(kf_path, first_path, frame_path, out, check):
    kf, first, frame = cv2.imread(kf_path), cv2.imread(first_path), cv2.imread(frame_path)
    H, W = kf.shape[:2]
    M, score, sc = face_map(kf, first)
    print(f"face match {score:.3f}, clip is {1 / sc:.4f} times smaller than the key frame canvas")
    b, ab = to_canvas(frame, M, (W, H))
    cv2.imwrite(out, cv2.cvtColor(b, cv2.COLOR_RGB2BGR))
    # check: the clip's first frame mapped the same way should sit on the key frame
    f1, a1 = to_canvas(first, M, (W, H))
    kf_rgb = cv2.cvtColor(kf, cv2.COLOR_BGR2RGB).astype(int)
    r, g, bl = kf_rgb[..., 0], kf_rgb[..., 1], kf_rgb[..., 2]
    ak = ~((r > 170) & (bl > 170) & (g < 110))
    m1 = a1 > 0.5
    print(f"first frame on key frame: IoU {(ak & m1).sum() / (ak | m1).sum():.3f}")
    vis = np.full((H, W, 3), 255, np.uint8)
    vis[ak] = (120, 200, 255)
    vis[m1] = (255, 140, 140)
    vis[ak & m1] = (150, 110, 200)
    cv2.imwrite(check, cv2.resize(vis, (W // 4, H // 4), interpolation=cv2.INTER_AREA))


if __name__ == "__main__":
    main(*sys.argv[1:6])
