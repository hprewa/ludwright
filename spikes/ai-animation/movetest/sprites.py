"""Shared pieces for building a character's moves as game frames: frames read from a clip,
keyed, put on the key frames' canvas (the clip's zoom undone from the face, joinwork/maps.json)
and scaled to sprite size; shifts, mirror images, the change between two frames, and the shift
that best lays one frame on another.
"""
import json, os, subprocess, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cut_clip import rgba

SPRITE_H = 300                 # standing height in sprite pixels
CANVAS_STAND_H = 1296          # standing height on the key frame canvas
S = SPRITE_H / CANVAS_STAND_H
maps = json.load(open("joinwork/maps.json"))
CLIPS = {k: v["clip"] for k, v in maps.items()}

# sprite space: the canvas box (x0, y0, x1, y1) that every frame fits in, before scaling
BOX = (1920 - 1000, 380, 1920 + 1000, 2160)


def read_frames(clip, wanted):
    wanted = sorted(set(wanted))
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", clip, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         stdout=subprocess.PIPE)
    n, out = 0, {}
    while wanted and n < wanted[-1]:
        buf = p.stdout.read(1920 * 1080 * 3)
        if not buf:
            break
        n += 1
        if n in wanted:
            out[n] = np.frombuffer(buf, np.uint8).reshape(1080, 1920, 3).copy()
    p.kill()
    return out


def to_sprite(frame_rgb, M):
    """clip pixels -> sprite pixels: canvas map M, then the box crop and sprite scale."""
    f = rgba(frame_rgb)
    T = np.array(M, np.float64)
    A = np.array([[S, 0, -BOX[0] * S], [0, S, -BOX[1] * S]], np.float64)
    full = A @ np.vstack([T, [0, 0, 1]])
    size = (round((BOX[2] - BOX[0]) * S), round((BOX[3] - BOX[1]) * S))
    # premultiply so edges resample cleanly
    pm = f.astype(np.float32)
    pm[..., :3] *= pm[..., 3:4] / 255
    w = cv2.warpAffine(pm, full.astype(np.float32), size, flags=cv2.INTER_AREA if S < 1 else cv2.INTER_LINEAR,
                       borderValue=(0, 0, 0, 0))
    return w  # premultiplied float RGBA


def shift(w, dx, dy):
    return cv2.warpAffine(w, np.float32([[1, 0, dx], [0, 1, dy]]), (w.shape[1], w.shape[0]),
                          flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0, 0))


def mirror(w):
    """mirror about the anchor (hips) x, which is the box centre"""
    return w[:, ::-1].copy()


def grey(w):
    a = w[..., 3] / 255
    g = (0.299 * w[..., 0] + 0.587 * w[..., 1] + 0.114 * w[..., 2])  # premultiplied grey
    return np.dstack([g, a * 255])


def dif(a, b):
    ga, gb = grey(a), grey(b)
    u = (ga[..., 1] > 128) | (gb[..., 1] > 128)
    return float(np.abs(ga[..., 0] - gb[..., 0])[u].mean()) if u.any() else 999.0


def align(a, b, r=14):
    """shift (dx, dy) that moves a onto b best, and the difference left"""
    best = (dif(a, b), 0, 0)
    small_a = cv2.resize(a, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    small_b = cv2.resize(b, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA)
    coarse = (best[0], 0, 0)
    for dy in range(-r // 2, r // 2 + 1):
        for dx in range(-r // 2, r // 2 + 1):
            d = dif(shift(small_a, dx, dy), small_b)
            if d < coarse[0]:
                coarse = (d, dx, dy)
    cx, cy = coarse[1] * 2, coarse[2] * 2
    for dy in range(cy - 2, cy + 3):
        for dx in range(cx - 2, cx + 3):
            d = dif(shift(a, dx, dy), b)
            if d < best[0]:
                best = (d, dx, dy)
    return best


