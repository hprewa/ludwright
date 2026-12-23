"""Put clips on one canvas and find where they join.

Every clip is zoomed differently by the video model, so each is mapped onto the key frames'
canvas from Krish's face in a frame whose key frame we know. Then frames from different
clips can be compared directly: the smallest difference is the best place to hand over.
"""
import os, subprocess, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyse_clip import key

CANVAS = (3840, 2160)
Q = 8  # work on an eighth-size canvas (480 x 270)
RUN_FACE = (1919, 857, 2205, 1163)  # the face box in krish_run.png (from the run pose's source box)


def face_box(key_path):
    """The face box in a key frame: known for the run pose, found by matching for others."""
    if key_path.endswith("krish_run.png"):
        return RUN_FACE
    run = cv2.imread("keyframes/krish_run.png", cv2.IMREAD_GRAYSCALE)
    x0, y0, x1, y1 = RUN_FACE
    tpl = run[y0:y1, x0:x1]
    g = cv2.imread(key_path, cv2.IMREAD_GRAYSCALE)
    r = cv2.matchTemplate(g, tpl, cv2.TM_CCOEFF_NORMED)
    _, mx, _, (lx, ly) = cv2.minMaxLoc(r)
    return (lx, ly, lx + x1 - x0, ly + y1 - y0)


def clip_map(frame_bgr, key_path):
    """Clip pixels -> canvas pixels, from the face of the key frame this clip frame shows."""
    kf = cv2.imread(key_path, cv2.IMREAD_GRAYSCALE)
    x0, y0, x1, y1 = face_box(key_path)
    g = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY)
    return _refine(g, kf[y0:y1, x0:x1], (x0, y0))


def _refine(g, tpl, origin, coarse=None):
    gs = cv2.resize(g, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    c = (-1, 0)
    for sc in np.arange(0.40, 0.85, 0.01):
        t = cv2.resize(tpl, None, fx=sc / 2, fy=sc / 2, interpolation=cv2.INTER_AREA)
        mx = cv2.matchTemplate(gs, t, cv2.TM_CCOEFF_NORMED).max()
        if mx > c[0]:
            c = (mx, sc)
    best = (-1, 0, (0, 0))
    for sc in np.arange(c[1] - 0.012, c[1] + 0.012, 0.002):
        t = cv2.resize(tpl, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
        r = cv2.matchTemplate(g, t, cv2.TM_CCOEFF_NORMED)
        _, mx, _, loc = cv2.minMaxLoc(r)
        if mx > best[0]:
            best = (mx, sc, loc)
    score, sc, (lx, ly) = best
    k = 1 / sc
    x0, y0 = origin
    return np.float32([[k, 0, x0 - lx * k], [0, k, y0 - ly * k]]), float(score), float(sc)


def decode(path, half=True):
    w, h = (960, 540) if half else (1920, 1080)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={w}:{h}", "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)


def grab(path, n):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"select=eq(n\\,{n - 1})", "-frames:v", "1",
                          "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(1080, 1920, 3).copy()


def mapped_small(frames_half, M, mirror=False):
    """Key each half-size frame and put it on the quarter canvas: (grey * alpha, alpha*255)."""
    k = M[0, 0]
    Mq = np.float32([[k * 2 / Q, 0, M[0, 2] / Q], [0, k * 2 / Q, M[1, 2] / Q]])
    size = (CANVAS[0] // Q, CANVAS[1] // Q)
    out = []
    for a in frames_half:
        al, _ = key(a)
        g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)
        two = np.dstack([g * al, al * 255]).astype(np.float32)
        w = cv2.warpAffine(two, Mq, size, flags=cv2.INTER_LINEAR)
        if mirror:
            w = w[:, ::-1]
        out.append(w)
    return np.stack(out).astype(np.float16)


def diff(a, b):
    a, b = a.astype(np.float32), b.astype(np.float32)
    u = (a[..., 1] > 128) | (b[..., 1] > 128)
    return float(np.abs(a[..., 0] - b[..., 0])[u].mean()) if u.any() else 999.0
