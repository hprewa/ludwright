"""Recolour the video model's dust puffs (white, tinted pink by the magenta screen) to a warm
dust colour, in the bottom band of every frame of the given moves.

python3 -I dustfix.py HERO_DIR MOVE [MOVE ...]    (HERO_DIR holds hero.json and the sheets)
"""
import json, sys
import cv2
import numpy as np

D = sys.argv[1]
m = json.load(open(f"{D}/hero.json"))
fw, fh, g = m["frame_w"], m["frame_h"], m["ground_y"]
BEIGE = np.array([232, 218, 192], np.float32)
for name in sys.argv[2:]:
    path = f"{D}/{name}.webp"
    sh = cv2.cvtColor(cv2.imread(path, cv2.IMREAD_UNCHANGED), cv2.COLOR_BGRA2RGBA).astype(np.float32)
    band = np.zeros(sh.shape[:2], bool)
    for r in range(sh.shape[0] // fh):
        band[r * fh + max(0, g - 75): (r + 1) * fh] = True
    R, G, B = sh[..., 0], sh[..., 1], sh[..., 2]
    dust = band & (np.minimum(np.minimum(R, G), B) > 110) & (R > G + 15) & (B > G + 5) & (sh[..., 3] > 0)
    lum = (0.299 * R + 0.587 * G + 0.114 * B)
    k = np.clip(lum / 200.0, 0.6, 1.1)[..., None]
    sh[..., :3][dust] = (BEIGE * k)[dust]
    print(name, "dust pixels recoloured:", int(dust.sum()))
    cv2.imwrite(path, cv2.cvtColor(np.clip(sh, 0, 255).astype(np.uint8), cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_WEBP_QUALITY, 92])
