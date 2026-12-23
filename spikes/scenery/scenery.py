#!/usr/bin/env python3
"""Scenery: a side-scrolling 2D scene built from cards and kit pieces placed by depth.

The spike of 2026-12-22 (the Yamuna riverbank and Gokul village for Kris), made reusable. No
network and no model calls: the person or the factory makes the images and clips; this script
does the rest.

The depth model. The camera looks sideways at the scene. A screen row y between the horizon
row H and the ground row G is a distance; its scroll speed is s(y) = (y - H) / (G - H), so the
ground the hero walks on scrolls at 1, the horizon at 0, and foreground nearer than the play plane
faster than 1. The rules the spike found:

  1. A card is at one distance and moves as one piece. Anything standing up (a tree, a hut, a
     cow) belongs to exactly one card. Only a flat card (water, a floor seen at an angle) scrolls
     row by row, and only if nothing upright is painted into it.
  2. A prop takes the speed of what it stands on: its card's speed, or a flat card's speed at
     the prop's base row. Its size scales with that speed.
  3. Whatever a nearer card hides must exist on a farther card, or moving the camera opens a hole.
  4. Outlines and reflections belong to their object's card.
  5. Haze is set by distance, the same for a card and every prop at that distance.
  6. Every piece is cleaned of the key colour at its edges, the outer band despilled too.
  7. Living scenery is a loop of frames: blended at its seam, or played forward and back. The
     clip is stabilised to its first frame before the frames are cut, and only the moving part
     may move.
  8. The play area stays readable: the hero has a light rim, and nothing dark and busy stands
     where he walks.

Cards are placed by the row where a card's fully solid edge meets its neighbour (solid_top_at,
solid_bottom_at), measured here, not guessed.

Commands:

  scenery.py grid IMAGE --out PNG
      Draw a labelled grid over an image, for reading off rows and columns.

  scenery.py pieces SHEET --out DIR [--clip CLIP.mp4 --frames A:B:STEP]
      Cut a kit sheet (on a flat key colour) into pieces in reading order, edges cleaned, with a
      numbered contact sheet and pieces.json. Name them by editing "names" in pieces.json.
      With --clip, also cut each piece's frames from an animated sheet, for living props: the
      clip is stabilised to its first frame first, since the video model's clips drift and zoom.

  scenery.py layer IMAGE --out FILE [--no-tile] [--blend PX]
      Key a layer out of its flat key colour (if it has one), clean its edges, and make it tile
      sideways: measures the seam and blends it if it shows.

  scenery.py loop FRAMES_DIR|CLIP --out DIR [--from A --to B --blend N --every K]
      Make a seamless loop of frames by blending the end into the start.

  scenery.py stitch CLIP --out PNG [--every K]
      A clip that pans across a layer, lined up into one strip wider than a frame. Reports how
      well the frames agree (they don't if the clip has depth inside it or things moving).

  scenery.py sky PAINTING --out PNG [--horizon-row R --width W --height H]
      A sky card from the target painting when no sky layer came: each row's sky colour,
      smoothed, and the sun drawn whole if one shows.

  scenery.py carve SOURCE --out DIR --crop X0:X1 --top Y --far-row R --flat-rows A:B
                   --near-rows A:B --ground-rows A:B [--mirror] [--every K]
      The fallback when only one painting (or one clip of it) exists: split it into a sky card
      (gaps behind the far bank filled), a far card, a flat card (frames if SOURCE is a folder of
      frames), a near card and a ground card, and write a draft scene file. Rows are source rows;
      --top is the screen row of source row 0. Read them off `grid`.

  scenery.py build SCENE.json --out DIR
      Bake the scene and write a playable preview page (DIR/index.html) with the hero, the
      camera, and a tweak panel for haze, fog and the hero's light rim.

  scenery.py check SCENE.json [--shots DIR]
      The checks: holes at six camera positions; the sky showing below where the farthest
      standing card stands (two cards that don't meet); seams on cards that repeat in the level;
      upright things painted into flat cards; props floating off their surface, or at another
      speed than it; living props whose base moves or whose size changes; colours not in the
      target painting (palette_from); sizes against the real world (each prop by what it is, each
      layer by a known object in it, against the hero's real height in "real"); the hero's
      contrast against what's behind him; and key colour left in edges. Exits 1 if anything is
      flagged. --shots saves the scene at the
      camera's two ends, for the agent's review.

Python 3, numpy, scipy, Pillow, OpenCV; ffmpeg for clips.
"""
import argparse, base64, glob, io, json, math, os, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))


# ---------------------------------------------------------------- basics
def load_rgba(path):
    return np.asarray(Image.open(path).convert("RGBA"))


def b64(im, fmt="WEBP", q=82):
    buf = io.BytesIO()
    if fmt == "WEBP":
        im.save(buf, "WEBP", quality=q, method=6)
        mime = "image/webp"
    else:
        im.save(buf, "PNG")
        mime = "image/png"
    return f"data:{mime};base64," + base64.b64encode(buf.getvalue()).decode()


def border_colour(a, w=8):
    return np.median(np.concatenate([a[:w].reshape(-1, a.shape[2])[:, :3], a[:, :w].reshape(-1, a.shape[2])[:, :3],
                                     a[:, -w:].reshape(-1, a.shape[2])[:, :3]]), 0)


def is_key(rgb, bg, tol=60):
    return np.sqrt(((rgb.astype(float) - bg) ** 2).sum(-1)) < tol


def key_out(rgb, keep_ratio=0.0005):
    """RGBA from RGB on a flat key colour (read from the border): soft alpha by distance, specks
    dropped. Returns (rgba, labels of kept blobs)."""
    a = rgb.astype(float)
    bg = border_colour(a)
    d = np.sqrt(((a - bg) ** 2).sum(-1))
    alpha = np.clip((d - 45) / 55, 0, 1)
    hard = ndimage.binary_opening(alpha > 0.5)
    lab, n = ndimage.label(hard)
    if n == 0:
        return np.dstack([a, alpha * 0]).astype(np.uint8), lab
    sizes = ndimage.sum(hard, lab, range(1, n + 1))
    keep = np.isin(lab, 1 + np.where(sizes > keep_ratio * sizes.max())[0])
    alpha *= ndimage.binary_dilation(keep, iterations=2)
    return np.dstack([a, alpha * 255]).astype(np.uint8), lab


def decontaminate(rgba, depth=2):
    """Edge pixels take the colour of the nearest pixel a little inside the piece, so no key
    colour is left in outlines. Blends of a dark outline with the key colour count as solid
    by alpha, so the whole outer ring is replaced, not only the see-through pixels."""
    al = rgba[..., 3]
    core = ndimage.binary_erosion(al >= 128, iterations=depth)
    if not core.any():
        core = al >= 250
    if not core.any() or core.all():
        return rgba
    _, (iy, ix) = ndimage.distance_transform_edt(~core, return_indices=True)
    out = rgba.copy()
    ring = ~core
    out[ring, :3] = rgba[iy[ring], ix[ring], :3]
    # despill the outer band: take away magenta's excess (red and blue above green), the
    # magenta version of what green-screen keyers do to green
    band = (al > 0) & ~ndimage.binary_erosion(al >= 128, iterations=depth + 3)
    c = out[..., :3].astype(int)
    excess = np.clip(np.minimum(c[..., 0], c[..., 2]) - c[..., 1], 0, None)
    excess = np.where(band, excess, 0)
    c[..., 0] -= excess
    c[..., 2] -= excess
    out[..., :3] = np.clip(c, 0, 255).astype(np.uint8)
    return out


def fringe_share(rgba):
    """Share of a piece's outer ring that is still tinted with the key colour (magenta's hue)."""
    import cv2
    al = rgba[..., 3]
    vis = al > 76
    if not vis.any():
        return 0.0
    ring = vis & ~ndimage.binary_erosion(al >= 128, iterations=2)
    if not ring.any():
        return 0.0
    hsv = cv2.cvtColor(np.ascontiguousarray(rgba[..., :3]), cv2.COLOR_RGB2HSV).astype(float)
    h, s, v = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
    pink = (h > 285) & (h < 345) & (s > .3) & (v > .3)
    return float((pink & ring).sum()) / float(ring.sum())


def read_frames(src, every=1, frm=0, to=None):
    """A folder of frames or a clip -> list of RGB arrays."""
    if os.path.isdir(src):
        files = sorted(glob.glob(os.path.join(src, "*.png")) + glob.glob(os.path.join(src, "*.jpg")))
    else:
        tmp = tempfile.mkdtemp(prefix="scenery-")
        subprocess.run(["ffmpeg", "-v", "error", "-i", src, f"{tmp}/%04d.png"], check=True)
        files = sorted(glob.glob(f"{tmp}/*.png"))
    files = files[frm:to][::every]
    return [np.asarray(Image.open(f).convert("RGB")) for f in files]


def seam_score(rgba):
    """How much the tile's right edge differs from its left edge, against an ordinary step
    between neighbouring columns. Around 1 means no visible seam."""
    a = rgba.astype(float)
    op = (a[:, 0, 3] > 128) & (a[:, -1, 3] > 128)
    if op.sum() < 4:
        return 0.0
    edge = np.abs(a[op, 0, :3] - a[op, -1, :3]).mean()
    inner = np.abs(a[op, 1:, :3] - a[op, :-1, :3]).mean() if a.shape[1] > 2 else 1
    return float(edge / max(inner, 2.0))   # a floor, so a smooth sky's tiny steps don't blow it up


def make_tile(rgba, blend=96):
    """Blend the right edge into the left so the strip repeats without a seam; trims the
    blended width off the right."""
    w = rgba.shape[1]
    blend = min(blend, w // 4)
    L = rgba[:, :blend].astype(float)
    R = rgba[:, -blend:].astype(float)
    t = np.linspace(0, 1, blend)[None, :, None]
    out = rgba[:, :-blend].copy()
    out[:, :blend] = (R * (1 - t) + L * t).astype(np.uint8)
    return out


# ---------------------------------------------------------------- grid
def cmd_grid(a):
    im = Image.open(a.image).convert("RGB")
    d = ImageDraw.Draw(im)
    st = a.step
    for x in range(0, im.width, st):
        d.line([(x, 0), (x, im.height)], fill=(255, 0, 0))
        d.text((x + 2, 2), str(x), fill=(255, 0, 0))
    for y in range(0, im.height, st):
        d.line([(0, y), (im.width, y)], fill=(0, 0, 255))
        d.text((2, y + 2), str(y), fill=(0, 0, 255))
    im.save(a.out)
    print(f"grid every {st}px written to {a.out}")


# ---------------------------------------------------------------- pieces
def find_pieces(rgb, gap=None):
    rgba, _ = key_out(rgb)
    al = rgba[..., 3] > 40
    gap = gap or max(5, int(0.006 * rgb.shape[1]))   # joins a piece's own bits (leaves, tufts), not its neighbours
    grp = ndimage.binary_dilation(al, iterations=gap)
    lab, n = ndimage.label(grp)
    boxes = []
    for i, o in enumerate(ndimage.find_objects(lab), 1):
        if o is None:
            continue
        sub = al[o] & (lab[o] == i)
        if sub.sum() < 0.0005 * al.size:
            continue
        ys, xs = np.where(sub)
        boxes.append((o[0].start + ys.min(), o[0].start + ys.max() + 1, o[1].start + xs.min(), o[1].start + xs.max() + 1, i))
    # bits whose boxes overlap are one piece (a reed's seed head, a tree's falling leaves)
    merged = True
    while merged and len(boxes) > 1:
        merged = False
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                a_, b_ = boxes[i], boxes[j]
                if a_[0] < b_[1] and b_[0] < a_[1] and a_[2] < b_[3] and b_[2] < a_[3]:
                    keep = a_[4] if (a_[1] - a_[0]) * (a_[3] - a_[2]) >= (b_[1] - b_[0]) * (b_[3] - b_[2]) else b_[4]
                    other = b_[4] if keep == a_[4] else a_[4]
                    lab[lab == other] = keep
                    boxes[i] = (min(a_[0], b_[0]), max(a_[1], b_[1]), min(a_[2], b_[2]), max(a_[3], b_[3]), keep)
                    boxes.pop(j)
                    merged = True
                    break
            if merged:
                break
    # reading order: rows by centre, a new row when the gap is over half a typical height
    if not boxes:
        return rgba, lab, []
    hs = np.median([b[1] - b[0] for b in boxes])
    boxes.sort(key=lambda b: (b[0] + b[1]) / 2)
    rows, cur, last = [], [], None
    for b in boxes:
        c = (b[0] + b[1]) / 2
        if last is not None and c - last > hs / 2:
            rows.append(cur)
            cur = []
        cur.append(b)
        last = c
    rows.append(cur)
    ordered = [b for r in rows for b in sorted(r, key=lambda b: b[2])]
    return rgba, lab, ordered


def cmd_pieces(a):
    os.makedirs(a.out, exist_ok=True)
    rgb = np.asarray(Image.open(a.sheet).convert("RGB")) if not a.sheet.endswith((".mp4", ".webm", ".mov")) \
        else read_frames(a.sheet, frm=a.frame, to=a.frame + 1)[0]
    rgba, lab, boxes = find_pieces(rgb)
    meta = {"sheet": os.path.basename(a.sheet), "pieces": [], "names": {}}
    tiles = []
    for k, (y0, y1, x0, x1, li) in enumerate(boxes, 1):
        pid = f"{k:02d}"
        sub = rgba[y0:y1, x0:x1].copy()
        sub[..., 3] = np.where(lab[y0:y1, x0:x1] == li, sub[..., 3], 0)
        sub = decontaminate(sub)
        Image.fromarray(sub).save(os.path.join(a.out, f"piece_{pid}.png"))
        meta["pieces"].append({"id": pid, "file": f"piece_{pid}.png", "box": [int(x0), int(y0), int(x1), int(y1)]})
        meta["names"][pid] = None
        tiles.append((pid, Image.fromarray(sub)))
    if a.clip:  # living pieces: each piece's frames from an animated sheet, the camera's drift and zoom undone
        A, B, S = (int(v) for v in a.frames.split(":"))
        frames = stabilise(read_frames(a.clip, every=S, frm=A, to=B))
        for p in meta["pieces"]:
            p["frames"] = []
        pad = 24
        for fi, fr in enumerate(frames):
            rgba_f, lab_f = key_out(fr)
            for p in meta["pieces"]:
                x0, y0, x1, y1 = p["box"]
                X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(fr.shape[1], x1 + pad), min(fr.shape[0], y1 + pad)
                sub = rgba_f[Y0:Y1, X0:X1].copy()
                # keep only what overlaps this piece's own area (not a neighbour reaching into the crop)
                own = np.zeros(sub.shape[:2], bool)
                own[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = True
                own = ndimage.binary_dilation(own, iterations=pad)
                sub[..., 3] = np.where(own, sub[..., 3], 0)
                sub = decontaminate(sub)
                d = os.path.join(a.out, f"piece_{p['id']}_frames")
                os.makedirs(d, exist_ok=True)
                name = f"{fi:03d}.png"
                Image.fromarray(sub).save(os.path.join(d, name))
                p["frames"].append(f"piece_{p['id']}_frames/{name}")
        for p in meta["pieces"]:
            p["frame_anchor"] = "box bottom-centre, padded 24px; clip stabilised to its first frame"
    json.dump(meta, open(os.path.join(a.out, "pieces.json"), "w"), indent=1)
    # numbered contact sheet, for naming
    th = 160
    ims = [(pid, im.resize((max(1, int(im.width * th / im.height)), th))) for pid, im in tiles]
    W = sum(i.width for _, i in ims) + 20 * (len(ims) + 1)
    cs = Image.new("RGBA", (W, th + 40), (40, 55, 80, 255))
    x = 20
    d = ImageDraw.Draw(cs)
    for pid, im in ims:
        cs.alpha_composite(im, (x, 30))
        d.text((x, 8), pid, fill=(255, 255, 255))
        x += im.width + 20
    cs.save(os.path.join(a.out, "pieces_sheet.png"))
    print(f"{len(tiles)} pieces in reading order -> {a.out}; name them in pieces.json, looking at pieces_sheet.png")


def stabilise(frames):
    """Undo the camera's drift and zoom across a clip: features in each frame matched to the
    first frame, a similarity (shift, zoom, slight turn) fitted with RANSAC so moving parts (a
    flame, falling leaves) are ignored, and the frame warped back onto the first."""
    import cv2
    f0 = frames[0]
    sc = 0.5
    def feats(f):
        g = cv2.cvtColor(cv2.resize(f, None, fx=sc, fy=sc), cv2.COLOR_RGB2GRAY)
        bg = border_colour(f)
        m = (~is_key(cv2.resize(f, None, fx=sc, fy=sc), bg, 50)).astype(np.uint8) * 255
        return cv2.ORB_create(4000).detectAndCompute(g, m)
    k0, d0 = feats(f0)
    out = [f0]
    bf = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=True)
    for f in frames[1:]:
        k1, d1 = feats(f)
        M = None
        if d0 is not None and d1 is not None and len(k1) > 20:
            ms = sorted(bf.match(d1, d0), key=lambda m: m.distance)[:800]
            if len(ms) >= 12:
                src = np.float32([k1[m.queryIdx].pt for m in ms]) / sc
                dst = np.float32([k0[m.trainIdx].pt for m in ms]) / sc
                M, inl = cv2.estimateAffinePartial2D(src, dst, method=cv2.RANSAC, ransacReprojThreshold=2.0)
        if M is None:
            out.append(f)
            continue
        bgc = tuple(int(v) for v in border_colour(f))
        out.append(cv2.warpAffine(f, M, (f.shape[1], f.shape[0]), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=bgc))
    return out


def living_spread(frames_rgba):
    """How much a living piece's still part moves between frames. The same strip at the base
    (rows set by the first frame) is taken in every frame, only its largest solid shape is kept
    (the post or trunk, not falling leaves or sparks), and its shift and change of width against
    the first frame are measured. Returns (most up-down, most sideways, most width change)."""
    import cv2
    def biggest(m):
        lab, n = ndimage.label(m)
        if n == 0:
            return m
        return lab == 1 + int(np.argmax(ndimage.sum(m, lab, range(1, n + 1))))
    a0 = frames_rgba[0][..., 3] > 128
    if not a0.any():
        return 0.0, 0.0, 0.0
    ys, _ = np.where(a0)
    yb, h = ys.max(), ys.max() - ys.min()
    r0, r1 = int(yb - 0.2 * h), min(a0.shape[0], yb + 3)
    m0 = biggest(a0[r0:r1]).astype(np.float32)
    w0 = np.ptp(np.where(m0.any(0))[0])
    dys, dxs, dws = [0.0], [0.0], [0.0]
    for f in frames_rgba[1:]:
        if f.shape[:2] != frames_rgba[0].shape[:2]:
            continue
        m = biggest(f[r0:r1, :, 3] > 128).astype(np.float32)
        if not m.any():
            continue
        (dx, dy), _ = cv2.phaseCorrelate(m0, m)
        dxs.append(abs(dx))
        dys.append(abs(dy))
        dws.append(abs(np.ptp(np.where(m.any(0))[0]) - w0) / max(1, w0))
    return float(max(dys)), float(max(dxs)), float(max(dws))


def cv2_gray(rgb):
    import cv2
    return cv2.cvtColor(cv2.resize(rgb, (rgb.shape[1] // 4, rgb.shape[0] // 4)), cv2.COLOR_RGB2GRAY).astype(np.float32)


def drift(g0, g1):
    import cv2
    (dx, dy), _ = cv2.phaseCorrelate(g0, g1)
    return dx * 4, dy * 4


# ---------------------------------------------------------------- layer
def cmd_layer(a):
    rgb = np.asarray(Image.open(a.image).convert("RGB"))
    bg = border_colour(rgb)
    keyed = np.mean(is_key(rgb[:4], bg)) > 0.3 and (bg[0] > 170 and bg[2] > 150 and bg[1] < 120)
    if keyed:
        rgba, _ = key_out(rgb)
        rgba = decontaminate(rgba)
        ys = np.where(rgba[..., 3].max(1) > 8)[0]
        top = int(ys.min()) if len(ys) else 0
        rgba = rgba[top:int(ys.max()) + 1] if len(ys) else rgba
    else:
        rgba = np.dstack([rgb, np.full(rgb.shape[:2], 255, np.uint8)])
        top = 0
    before = seam_score(rgba)
    if not a.no_tile and before > 2.0:
        rgba = make_tile(rgba, a.blend)
    after = seam_score(rgba)
    Image.fromarray(rgba).save(a.out)
    info = {"file": os.path.basename(a.out), "keyed": bool(keyed), "rows_from": top, "size": [rgba.shape[1], rgba.shape[0]],
            "seam_before": round(before, 2), "seam_after": round(after, 2), "fringe": round(fringe_share(rgba), 5)}
    json.dump(info, open(os.path.splitext(a.out)[0] + ".json", "w"), indent=1)
    print(json.dumps(info))


# ---------------------------------------------------------------- loop
def cmd_loop(a):
    fr = read_frames(a.src, frm=a.frm, to=a.to)
    n, X = len(fr), min(a.blend, len(fr) // 3)
    out = []
    for i in range(n - X):
        if i < X:
            t = i / X
            out.append((fr[n - X + i].astype(float) * (1 - t) + fr[i].astype(float) * t).astype(np.uint8))
        else:
            out.append(fr[i])
    out = out[::a.every]
    os.makedirs(a.out, exist_ok=True)
    for i, f in enumerate(out):
        Image.fromarray(f).save(os.path.join(a.out, f"{i:03d}.png"))
    d = lambda p, q: float(np.abs(p.astype(int) - q.astype(int)).mean())
    steps = [d(out[i], out[i + 1]) for i in range(len(out) - 1)]
    print(f"{len(out)} frames; loop seam {d(out[-1], out[0]):.2f} against a typical step {np.median(steps):.2f}")


# ---------------------------------------------------------------- carve (one painting -> cards)
def sky_mask(rgb, far_row):
    """The sky: pixels of the sky's own hue (measured in the top rows) and brightness, plus the
    clouds' near-white, that connect to the top of the image. A flood fill by colour steps
    alone leaks into pale hills, which fade into the sky without an outline. The far mass: the
    rest that touches the far bank; thin bits attached to it (cloud outlines) go back to the sky."""
    import cv2
    hsv = cv2.cvtColor(cv2.GaussianBlur(rgb, (0, 0), .8), cv2.COLOR_RGB2HSV).astype(float)
    H_, S_, V_ = hsv[..., 0] * 2, hsv[..., 1] / 255, hsv[..., 2] / 255
    ref = hsv[:max(4, far_row // 20)].reshape(-1, 3)
    ref = ref[ref[:, 2] >= np.percentile(ref[:, 2], 70)]   # the sky is the brightest thing up there, even under a canopy
    href = float(np.median(ref[:, 0]) * 2)
    vref = float(np.median(ref[:, 2]) / 255)
    sref = float(np.median(ref[:, 1]) / 255)
    dh = np.abs((H_ - href + 180) % 360 - 180)
    # all relative to the sky as measured: a dusk sky is far more saturated than a midday one
    skyc = (((dh < 18) & (np.abs(S_ - sref) < .25) & (V_ > vref - .25))
            | ((V_ > .92) & (dh < 30))            # the sun and its glow
            | ((S_ < .16) & (V_ > .84)))          # white cloud highlights
    lab, _ = ndimage.label(skyc)
    sky = np.isin(lab, list(set(np.unique(lab[:3])) - {0}))
    # sky enclosed by a canopy or between huts: only large patches that match the sky closely
    strict = (dh < 12) & (np.abs(S_ - sref) < .15) & (V_ > vref - .12)
    sl, sn = ndimage.label(strict & ~sky)
    if sn:
        sz = ndimage.sum(strict & ~sky, sl, range(1, sn + 1))
        big = 1 + np.where(sz > .002 * strict.size)[0]
        sky |= np.isin(sl, big)
    sky[far_row:] = False
    nl, _ = ndimage.label(~sky)
    touch = set(np.unique(nl[max(0, far_row - 8):far_row])) - {0}
    far = np.isin(nl, list(touch))
    far = ndimage.binary_opening(far, structure=np.ones((5, 5)))   # drop thin attachments
    far = ndimage.binary_propagation(far, mask=np.isin(nl, list(touch)) & ndimage.binary_dilation(far, iterations=2))
    far[far_row:] = True
    return ~far


def cmd_carve(a):
    frames = read_frames(a.source, every=a.every) if os.path.isdir(a.source) or a.source.endswith((".mp4", ".webm")) \
        else [np.asarray(Image.open(a.source).convert("RGB"))]
    x0, x1 = (int(v) for v in a.crop.split(":"))
    crop = lambda f: (np.concatenate([f[:, x0:x1], f[:, x0:x1][:, ::-1]], 1) if a.mirror else f[:, x0:x1])
    F = [crop(f) for f in frames]
    base = F[0]
    R = a.far_row
    fa, fb = (int(v) for v in a.flat_rows.split(":"))
    na, nb = (int(v) for v in a.near_rows.split(":"))
    ga, gb = (int(v) for v in a.ground_rows.split(":"))
    os.makedirs(os.path.join(a.out, "cards"), exist_ok=True)
    top = base[:R + 6]
    sky = sky_mask(top, R)
    fill = top.astype(float).copy()
    last = np.array([238, 222, 186.])
    for y in range(top.shape[0]):
        row = sky[y]
        if row.sum() > 20:
            last = np.median(top[y][row], 0)
        fill[y][~row] = last
    import cv2
    blur = cv2.GaussianBlur(fill.astype(np.uint8), (0, 0), 1.2)
    skyimg = np.where(sky[..., None], top, blur)
    farm = ~sky
    alpha = cv2.GaussianBlur(ndimage.binary_dilation(farm, iterations=1).astype(float), (0, 0), .7)
    alpha[R + 6:] = 0
    Image.fromarray(np.dstack([skyimg, np.full(skyimg.shape[:2], 255, np.uint8)]).astype(np.uint8)).save(os.path.join(a.out, "cards/sky.png"))
    Image.fromarray(np.dstack([top, alpha * 255]).astype(np.uint8)).save(os.path.join(a.out, "cards/far.png"))
    os.makedirs(os.path.join(a.out, "cards/flat"), exist_ok=True)
    for i, f in enumerate(F):
        Image.fromarray(f[fa:fb]).save(os.path.join(a.out, f"cards/flat/{i:03d}.png"))
    Image.fromarray(base[na:nb]).save(os.path.join(a.out, "cards/near.png"))
    Image.fromarray(base[ga:gb]).save(os.path.join(a.out, "cards/ground.png"))
    T = a.top
    draft = {"cards": [
        {"id": "sky", "image": "cards/sky.png", "top": T, "speed": 0.06},
        {"id": "far", "image": "cards/far.png", "top": T, "stands_at": R + T},
        {"id": "flat", "frames": "cards/flat/*.png", "fps": 8, "top": fa + T, "flat": True},
        {"id": "near", "image": "cards/near.png", "top": na + T, "stands_at": na + T + 6},
        {"id": "ground", "image": "cards/ground.png", "top": ga + T, "stands_at": "ground", "feather": 16}]}
    json.dump(draft, open(os.path.join(a.out, "cards.draft.json"), "w"), indent=1)
    print(f"cards written to {a.out}/cards; sky share of the top part {sky[:R].mean():.2f}; draft in cards.draft.json")



# ---------------------------------------------------------------- stitch (a panning clip -> one wide strip)
def cmd_stitch(a):
    """The video model often pans across a layer. A pan of something at one distance is a pure
    shift, so its frames line up into one strip wider than any frame: offsets by phase
    correlation, each part taken from the first frame that showed it (so moving things don't
    ghost), cropped to the rows every frame covered."""
    import cv2
    fr = read_frames(a.clip, every=a.every)
    sm = [cv2.cvtColor(cv2.resize(f, (f.shape[1] // 2, f.shape[0] // 2)), cv2.COLOR_RGB2GRAY).astype(np.float32) for f in fr]
    win = cv2.createHanningWindow((sm[0].shape[1], sm[0].shape[0]), cv2.CV_32F)
    pos, errs = [(0.0, 0.0)], []
    for i in range(1, len(fr)):
        (dx, dy), _ = cv2.phaseCorrelate(sm[i - 1], sm[i], win)
        pos.append((pos[-1][0] - dx * 2, pos[-1][1] - dy * 2))
    xs, ys = [p[0] for p in pos], [p[1] for p in pos]
    x0, y0 = min(xs), min(ys)
    h, w = fr[0].shape[:2]
    W, H = int(round(max(xs) - x0)) + w, int(round(max(ys) - y0)) + h
    canvas = np.zeros((H, W, 3), np.uint8)
    written = np.zeros((H, W), bool)
    for f, (px, py) in zip(fr, pos):
        X, Y = int(round(px - x0)), int(round(py - y0))
        reg = written[Y:Y + h, X:X + w]
        if reg.any():  # how well this frame agrees with what's already there
            errs.append(float(np.abs(canvas[Y:Y + h, X:X + w][reg].astype(int) - f[reg].astype(int)).mean()))
        new = ~reg
        canvas[Y:Y + h, X:X + w][new] = f[new]
        written[Y:Y + h, X:X + w] = True
    yA, yB = int(round(max(ys) - y0)), int(round(min(ys) - y0)) + h
    canvas = canvas[yA:yB]
    Image.fromarray(canvas).save(a.out)
    info = {"file": os.path.basename(a.out), "frames": len(fr), "width": W, "height": int(yB - yA),
            "pan": [round(max(xs) - min(xs)), round(max(ys) - min(ys))],
            "mismatch": round(float(np.median(errs)) if errs else 0.0, 2)}
    json.dump(info, open(os.path.splitext(a.out)[0] + ".json", "w"), indent=1)
    print(json.dumps(info) + ("  <- frames disagree: depth inside the clip, or things moving" if info["mismatch"] > 12 else ""))


# ---------------------------------------------------------------- sky (from a painting, when no sky layer came)
def cmd_sky(a):
    """A sky card from the target painting: each row's own sky colour (the sky is a vertical
    gradient), smoothed, and the sun if one shows, drawn whole so no card can cut it."""
    rgb = np.asarray(Image.open(a.painting).convert("RGB"))
    far_row = a.horizon_row or int(rgb.shape[0] * .8)
    sky = sky_mask(rgb[:far_row + 6], far_row)
    rows, last = [], None
    for y in range(far_row):
        r = sky[y]
        if r.sum() > 0.2 * r.size:      # only rows that are mostly sky; below them the colour carries on
            last = np.median(rgb[y][r], 0)
        rows.append(last)
    first = next(r for r in rows if r is not None)
    rows = [first if r is None else r for r in rows]
    col = ndimage.uniform_filter1d(np.array(rows, float), 61, axis=0)
    H = a.height or far_row
    col = np.array([col[min(len(col) - 1, int(y * len(col) / H))] for y in range(H)])
    out = np.repeat(col[:, None, :], a.width, 1)
    info = {"rows_sampled": int(sum(1 for r in sky[:far_row] if r.sum() > 0.2 * r.size)), "sun": None}
    import cv2
    hsv = cv2.cvtColor(rgb[:far_row], cv2.COLOR_RGB2HSV).astype(float)
    vs = hsv[..., 2][sky[:far_row]]
    bright = (hsv[..., 2] >= max(242, np.percentile(vs, 99.5) if vs.size else 255)) & (hsv[..., 1] < 160) & sky[:far_row]
    lab, n = ndimage.label(bright)
    if n:
        sizes = ndimage.sum(bright, lab, range(1, n + 1))
        k = int(np.argmax(sizes)) + 1
        if sizes[k - 1] > 200:
            ys, xs = np.where(lab == k)
            r = (xs.max() - xs.min()) / 2
            cx, cy = (xs.max() + xs.min()) / 2, ys.min() + r
            sy, sx = H / far_row, a.width / rgb.shape[1]
            sun = np.asarray(Image.open(a.painting).convert("RGB"))[ys, xs].mean(0)
            yy, xx = np.mgrid[0:H, 0:a.width]
            d = np.sqrt(((xx - cx * sx) / (r * sx)) ** 2 + ((yy - cy * sy) / (r * sy)) ** 2)
            glow = np.clip(1.6 - d, 0, 1)[..., None] * .35 + (d < 1)[..., None] * .65
            out = out * (1 - glow) + sun * glow
            info["sun"] = {"x": round(cx * sx), "y": round(cy * sy), "r": round(r * sx)}
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(a.out)
    print(json.dumps(info))


# ---------------------------------------------------------------- the scene, loaded
class Scene:
    def __init__(self, path):
        self.dir = os.path.dirname(os.path.abspath(path))
        self.s = json.load(open(path))
        S = self.s
        self.W, self.H = S["view"]["width"], S["view"]["height"]
        self.G, self.H0 = S["ground"], S["horizon"]
        self.LW = S["level_width"]
        self.hero_h = S["hero"]["height"]
        self.hero = json.load(open(self.p(S["hero"]["file"])))
        self.body_h = self.hero_h * hero_body_ratio(self.hero)   # his frame has empty space around him; sizes go by his body
        hz = S.get("haze", {})
        self.haze_col = np.array(hz.get("colour", [238, 222, 186]) if hz.get("colour") != "auto" else [238, 222, 186], float)
        self.haze_k, self.haze_max = hz.get("per_depth", .45), hz.get("max", .4)
        P = json.load(open(self.p(S["pieces"])))
        self.pdir = os.path.dirname(self.p(S["pieces"]))
        self.pieces = {}
        for pc in P["pieces"]:
            name = P["names"].get(pc["id"]) or pc["id"]
            self.pieces[name] = pc
        self.cards = []
        for c in S["cards"]:
            c = dict(c)
            if "frames" in c:
                c["imgs"] = [load_rgba(f) for f in sorted(glob.glob(self.p(c["frames"])))]
            else:
                c["imgs"] = [load_rgba(self.p(c["image"]))]
            if "crop_rows" in c:   # take only these rows of the layer (e.g. hills without a meadow)
                r0, r1 = c["crop_rows"]
                c["imgs"] = [im[r0:r1] for im in c["imgs"]]
            if "crop_cols" in c:
                q0, q1 = c["crop_cols"]
                c["imgs"] = [im[:, q0:q1] for im in c["imgs"]]
            if c.get("key"):        # a layer on a flat key colour: key it out and clean it
                c["imgs"] = [decontaminate(key_out(im[..., :3])[0]) for im in c["imgs"]]
            if "tint" in c:        # pull an off-palette layer toward a colour from the painting
                col, amt = np.array(c["tint"]["colour"], float), float(c["tint"]["amount"])
                ims = []
                for im in c["imgs"]:
                    im = im.astype(float)
                    lum = im[..., :3].mean(-1, keepdims=True) / 255
                    target = col * (0.35 + 0.9 * lum)          # keep its light and dark, change its hue
                    im[..., :3] = im[..., :3] * (1 - amt) + np.clip(target, 0, 255) * amt
                    ims.append(im.astype(np.uint8))
                c["imgs"] = ims
            if "scale" in c:       # one number, or [across, down] for a flat card seen at an angle
                sx, sy = (c["scale"], c["scale"]) if not isinstance(c["scale"], list) else c["scale"]
                c["imgs"] = [np.asarray(Image.fromarray(im).resize((max(1, int(im.shape[1] * sx)), max(1, int(im.shape[0] * sy))), Image.LANCZOS)) for im in c["imgs"]]
            if c.get("tile_blend"):  # a strip that wasn't made to repeat: blend its ends
                c["imgs"] = [make_tile(im, c["tile_blend"]) for im in c["imgs"]]
            # place a card by where its solid edge meets its neighbour, measured, not guessed
            # the row where the edge becomes fully solid goes on the line; the wavy part above or
            # below it overlaps the neighbour, so no dip in the edge can open a gap
            solid = (c["imgs"][0][..., 3] > 128).mean(1)
            if "solid_top_at" in c:
                r = int(np.argmax(solid >= .99))
                c["top"] = c["solid_top_at"] - r
            if "solid_bottom_at" in c:
                rows = np.where(solid >= .99)[0]
                c["top"] = c["solid_bottom_at"] - int(rows.max() if len(rows) else c["imgs"][0].shape[0])
            st = c.get("stands_at")
            c["y_stand"] = self.G if st == "ground" else st
            if c.get("flat"):
                c["speed"] = None
            elif "speed" not in c:
                c["speed"] = self.s_of(c["y_stand"])
            self.cards.append(c)
        self.card = {c["id"]: c for c in self.cards}
        if hz.get("colour") == "auto":   # haze is the sky's colour at the horizon
            sky = min(self.cards, key=lambda c: c["speed"] if c["speed"] is not None else 1)["imgs"][0]
            band = sky[int(sky.shape[0] * .85):]
            self.haze_col = np.median(band[band[..., 3] > 200][:, :3], 0).astype(float)

    def p(self, rel):
        return os.path.join(self.dir, rel)

    def s_of(self, y):
        return max(.03, (y - self.H0) / (self.G - self.H0))

    def y_of(self, s):
        return self.H0 + (self.G - self.H0) * s

    def haze(self, s):
        return float(np.clip((1 - s) * self.haze_k, 0, self.haze_max))

    def piece_img(self, name, frame=None):
        pc = self.pieces[name]
        f = pc["frames"][frame] if frame is not None else pc["file"]
        return Image.fromarray(load_rgba(os.path.join(self.pdir, f)))

    def props(self):
        """Each prop with its speed and size, from the surface it stands on."""
        out = []
        for i, pr in enumerate(self.s.get("props", [])):
            c = self.card[pr["on"]]
            speed = self.s_of(pr["base"]) if c.get("flat") else c["speed"]
            h = self.s["scales"][pr["piece"]] * self.body_h * speed
            out.append(dict(pr, idx=i, speed=speed, h=h, front=False))
        for i, pr in enumerate(self.s.get("foreground", [])):
            d = pr["depth"]
            h = self.s["scales"][pr["piece"]] * self.body_h * d
            out.append(dict(pr, idx=i, speed=d, h=h, base=self.y_of(d), front=True))
        return out

    def prop_rgba(self, pr, frame=None, haze=True):
        im = self.piece_img(pr["piece"], frame)
        bh = pr["h"]
        if frame is not None:  # frames are padded: size by the still piece's height
            still = self.piece_img(pr["piece"])
            k = bh / still.height
        else:
            k = bh / im.height
        im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
        if pr.get("flip"):
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
        a = np.asarray(im).astype(float)
        if pr["front"]:
            pad = int(14 * (pr["speed"] - 1) * 4) + 6
            can = np.zeros((a.shape[0] + pad, a.shape[1] + 2 * pad, 4))
            can[pad:, pad:pad + a.shape[1]] = a
            can[..., :3] = can[..., :3] * .28 + np.array([20, 30, 25])
            im2 = Image.fromarray(can.astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2 * (pr["speed"] - 1) * 4))
            return np.asarray(im2), pad
        if self.s.get("light"):
            a = grade(a, self.s["light"]).astype(float)
        if haze:
            k = self.haze(pr["speed"])
            a[..., :3] = a[..., :3] * (1 - k) + self.haze_col * k
        return a.astype(np.uint8), 0

    # ------------------------------------------------------------ a frame of the scene, in numpy
    def render(self, camX, with_props=True):
        W, H = self.W, self.H
        rgb = np.zeros((H, W, 3), float)
        cov = np.zeros((H, W), float)
        self.top_id = np.full((H, W), -1, int)
        cur = [-1]

        def over(img, x, y, extra_haze=0.0):
            img = img.astype(float)
            h, w = img.shape[:2]
            X0, Y0 = int(round(x)), int(round(y))
            xa, ya, xb, yb = max(0, X0), max(0, Y0), min(W, X0 + w), min(H, Y0 + h)
            if xa >= xb or ya >= yb:
                return
            sub = img[ya - Y0:yb - Y0, xa - X0:xb - X0]
            al = sub[..., 3:4] / 255
            col = sub[..., :3]
            if extra_haze:
                col = col * (1 - extra_haze) + self.haze_col * extra_haze
            rgb[ya:yb, xa:xb] = rgb[ya:yb, xa:xb] * (1 - al) + col * al
            cov[ya:yb, xa:xb] = cov[ya:yb, xa:xb] * (1 - al[..., 0]) + al[..., 0]
            tid = self.top_id[ya:yb, xa:xb]
            tid[al[..., 0] > .5] = cur[0]

        def tiled(img, top, speed, haze_k=0.0):
            T = img.shape[1]
            off = int(round(-camX * speed))
            x = (off % T) - T
            while x < W:
                over(img, x, top, haze_k)
                x += T

        props = self.props() if with_props else []
        order = sorted(self.cards, key=lambda c: (c["speed"] if c["speed"] is not None else self.s_of(c["top"])))
        self.order = order
        for ci, c in enumerate(order):
            img = c["imgs"][0]
            cur[0] = ci
            if c.get("flat"):
                for r in range(img.shape[0]):
                    y = c["top"] + r
                    s = self.s_of(y + .5)
                    tiled(img[r:r + 1], y, s, self.haze(s))
            else:
                tiled(img, c["top"], c["speed"], self.haze(c["speed"]) if c["id"] != "sky" else 0)
            cur[0] = 100 + ci   # props on this card
            for pr in props:
                if not pr["front"] and pr["on"] == c["id"]:
                    a, pad = self.prop_rgba(pr)
                    sx = pr["x"] - camX * pr["speed"]
                    over(a, sx - a.shape[1] / 2, pr["base"] - a.shape[0])
        hero_box = None
        for pr in props:
            if pr["front"]:
                a, pad = self.prop_rgba(pr)
                sx = pr["x"] - camX * pr["speed"]
                over(a, sx - a.shape[1] / 2, pr["base"] - a.shape[0])
        return rgb.astype(np.uint8), cov


# ---------------------------------------------------------------- build
def cmd_build(a):
    sc = Scene(a.scene)
    S = sc.s
    os.makedirs(a.out, exist_ok=True)
    cards = []
    for c in sorted(sc.cards, key=lambda c: (c["speed"] if c["speed"] is not None else sc.s_of(c["top"]))):
        e = {"id": c["id"], "top": c["top"], "speed": c["speed"], "flat": bool(c.get("flat")),
             "feather": c.get("feather", 0), "fps": c.get("fps", 8), "w": c["imgs"][0].shape[1], "h": c["imgs"][0].shape[0]}
        e["frames"] = [b64(Image.fromarray(im), q=80) for im in c["imgs"]]
        cards.append(e)
    props = []
    for pr in sc.props():
        piece = sc.pieces[pr["piece"]]
        living = pr.get("living") and "frames" in piece
        if living:
            frames = [sc.prop_rgba(pr, frame=i, haze=False) for i in range(len(piece["frames"]))]
            still = sc.prop_rgba(pr, haze=False)[0]
            # frames are padded around the box: anchor them at the box's bottom centre
            pad = 24 * (pr["h"] / sc.piece_img(pr["piece"]).height)
            ims = [b64(Image.fromarray(f[0])) for f in frames]
            w0, h0 = frames[0][0].shape[1], frames[0][0].shape[0]
            props.append(dict(x=pr["x"], base=pr["base"], speed=pr["speed"], front=pr["front"], on=pr.get("on"),
                              frames=ims, w=w0, h=h0, ay=h0 - pad, walk=pr.get("walk_top")))
        else:
            arr, pad = sc.prop_rgba(pr, haze=False)
            props.append(dict(x=pr["x"], base=pr["base"], speed=pr["speed"], front=pr["front"], on=pr.get("on"),
                              frames=[b64(Image.fromarray(arr))], w=arr.shape[1], h=arr.shape[0], ay=arr.shape[0],
                              walk=pr.get("walk_top")))
    hero = json.load(open(sc.p(S["hero"]["file"])))
    baked = {"name": S.get("name", "scene"), "view": S["view"], "ground": sc.G, "horizon": sc.H0, "level_width": sc.LW,
             "hero": {"height": sc.hero_h, "native": hero["height"], "idle": hero["idle"], "run": hero["run"],
                      "start": S["hero"].get("start", 200)},
             "haze": {"colour": sc.haze_col.tolist(), "per_depth": sc.haze_k, "max": sc.haze_max},
             "cards": cards, "props": props, "atmosphere": S.get("atmosphere", {}), "base_colour": S.get("base_colour", "#eedbb2"),
             "light": S.get("light")}
    html = open(os.path.join(HERE, "preview.html")).read().replace("__SCENE__", json.dumps(baked)).replace("__TITLE__", baked["name"])
    open(os.path.join(a.out, "index.html"), "w").write(html)
    print(f"preview written to {a.out}/index.html ({len(html) // 1024} KB)")


# ---------------------------------------------------------------- check
def cmd_check(a):
    sc = Scene(a.scene)
    S = sc.s
    flags, notes, reviews = [], [], []
    # 1. speeds: a card that names a speed and a row it stands on must agree; props move with their surface
    for c in S["cards"]:
        if "speed" in c and c.get("stands_at") not in (None, "ground") and not c.get("flat"):
            want = sc.s_of(c["stands_at"])
            if abs(want - c["speed"]) > .02:
                flags.append(f"card {c['id']}: speed {c['speed']} but it stands at row {c['stands_at']}, whose speed is {want:.3f}")
    for pr in S.get("props", []):
        if "speed" in pr:
            flags.append(f"prop {pr['piece']} at x={pr['x']}: has its own speed; a prop takes its surface's speed")
    # 2. floating props: the surface under a prop's base must be solid on its card
    for pr in sc.props():
        if pr["front"]:
            continue
        c = sc.card[pr["on"]]
        img = c["imgs"][0]
        r = int(pr["base"] - c["top"]) - 2
        if r < 0 or r >= img.shape[0]:
            flags.append(f"prop {pr['piece']} at x={pr['x']}: its base (row {pr['base']}) isn't on card {c['id']} (rows {c['top']}..{c['top'] + img.shape[0]})")
            continue
        T = img.shape[1]
        cols = [int(pr["x"] + dx) % T for dx in (-6, 0, 6)]
        if max(img[r, x, 3] for x in cols) < 128:
            flags.append(f"prop {pr['piece']} at x={pr['x']}: floats, nothing solid under its base on card {c['id']}")
    # 3. tile seams
    for c in sc.cards:
        sco = seam_score(c["imgs"][0])
        sp = c["speed"] if c["speed"] is not None else 1.0
        span = sc.W + sp * max(0, sc.LW - sc.W)      # how much of the strip the camera ever shows
        if c["imgs"][0].shape[1] >= span:
            notes.append(f"card {c['id']}: never repeats in this level ({c['imgs'][0].shape[1]} px wide, {span:.0f} px shown)")
        else:
            (flags if sco > 3 else notes).append(f"card {c['id']}: repeats; seam {sco:.1f} (about 1 is invisible; over 3 shows)")
    # 4. upright things painted into a flat card shear when it scrolls row by row
    for c in sc.cards:
        if not c.get("flat"):
            continue
        img = c["imgs"][0].astype(float)
        lum = img[..., :3] @ np.array([.3, .59, .11])
        dark = (lum < 70) & (img[..., 3] > 128)
        lab, n = ndimage.label(dark)
        tall = [o for o in ndimage.find_objects(lab) if o is not None and (o[0].stop - o[0].start) > max(18, img.shape[0] * .25)]
        if tall:
            flags.append(f"card {c['id']} is flat but has {len(tall)} tall dark shapes (first at x={tall[0][1].start}): upright things here will shear")
        else:
            notes.append(f"card {c['id']}: flat, nothing tall painted in")
    # 5. holes, and the hero's contrast against what's behind him, across the level
    cams = np.linspace(0, max(0, sc.LW - sc.W), 6)
    hero = json.load(open(sc.p(S["hero"]["file"])))
    hpx = []
    for f in hero["idle"][:2] + hero["run"][:2]:
        im = np.asarray(Image.open(io.BytesIO(base64.b64decode(f["src"].split(",")[1]))).convert("RGBA")).astype(float)
        hpx.append(im[im[..., 3] > 200][:, :3])
    hcol = lab_mean(np.concatenate(hpx))
    worst = (999, None)
    holes = 0
    hh = int(sc.body_h)
    for cx in cams:
        rgb, cov = sc.render(cx)
        holes += int((cov < .98).sum())
        sky_i = 0   # the farthest card
        rigid = [c for c in sc.order[1:] if not c.get("flat") and c.get("y_stand") is not None]
        if rigid:
            line = min(c["y_stand"] for c in rigid)
            gap = (sc.top_id == sky_i)
            gap[:int(line) + 2] = False
            if gap.any() and not any(f.startswith("gap") for f in flags):
                ys, xs = np.where(gap)
                flags.append(f"gap: the sky shows below row {int(line)} (where the farthest standing card stands), first at screen ({xs[0]},{ys[0]}) with the camera at {cx:.0f}; {int(gap.sum())} px - two cards don't meet")
        if holes and not any(f.startswith("holes") for f in flags):
            ys, xs = np.where(cov < .98)
            flags.append(f"holes: nothing drawn at screen ({xs[0]},{ys[0]}) with the camera at {cx:.0f}")
        band = rgb[sc.G - hh:sc.G].astype(float)
        for x in range(0, sc.W - 40, 20):
            de = float(np.linalg.norm(lab_mean(band[:, x:x + 40].reshape(-1, 3)) - hcol))
            if de < worst[0]:
                worst = (de, cx + x)
    msg = f"hero contrast: lowest {worst[0]:.0f} (Lab distance) behind world x={worst[1]:.0f}"
    (flags if worst[0] < a.contrast else notes).append(msg + (f" - under {a.contrast}: move what's there, or rely on the hero's light rim" if worst[0] < a.contrast else ""))
    if not holes:
        notes.append("holes: none at 6 camera positions")
    # 6. key colour left in edges
    for name in sc.pieces:
        fs = fringe_share(np.asarray(sc.piece_img(name)))
        if fs > .03:
            flags.append(f"piece {name}: {100 * fs:.1f}% of its outline is still tinted with the key colour")
    for c in sc.cards:
        fs = fringe_share(c["imgs"][0])
        if fs > .03:
            flags.append(f"card {c['id']}: {100 * fs:.1f}% of its outline still tinted with the key colour")
    # 6b. living props: only the moving part may move; the base and the size stay put
    for pr in S.get("props", []):
        pc = sc.pieces.get(pr["piece"])
        if not (pr.get("living") and pc and pc.get("frames")):
            continue
        fr = [load_rgba(os.path.join(sc.pdir, f)) for f in pc["frames"]]
        db, dx, dh = living_spread(fr)
        k = sc.s["scales"][pr["piece"]] * sc.body_h / max(1, np.asarray(sc.piece_img(pr["piece"])).shape[0])   # source px -> screen px
        msg = f"living {pr['piece']} at x={pr['x']}: its base moves {db * k:.1f} px up-down and {dx * k:.1f} px sideways on screen; its base changes width {100 * dh:.0f}%"
        limit = max(1.5, .006 * pr_h_screen(sc, pr))   # a big tree may sway a little at its roots; a post may not
        bad = max(db * k, dx * k) > limit or dh > .03
        (flags if bad else notes).append(msg + (f" - unstable (limit {limit:.1f} px, 3%): stabilise the clip before cutting" if bad else ""))
    # 7. colours that aren't in the target painting
    if S.get("palette_from"):
        pal = palette_of(sc.p(S["palette_from"]))
        for c in sc.cards:
            off = off_palette(c["imgs"][0], pal)
            (flags if off > .35 else notes).append(f"card {c['id']}: {100 * off:.0f}% of its colours aren't in the target painting" + (" - regenerate it, or tint it toward the painting" if off > .35 else ""))
        lt = S.get("light")
        for name in sc.pieces:
            img = np.asarray(sc.piece_img(name))
            if lt:
                img = grade(img, lt)
            off = off_palette(img, pal)
            if off > .35:
                reviews.append(f"piece {name}: {100 * off:.0f}% of its colours aren't in the target painting - does it belong, and is it lit for this time of day?")
    # 8. sizes against the real world: props by what they are, layers by a known object in them
    R = S.get("real") or {}
    if not R.get("hero_cm"):
        notes.append('sizes: not checked - give the scene "real": {"hero_cm": ...}, the hero\'s real height from the style guide')
    else:
        table = load_sizes(R)
        hcm = float(R["hero_cm"])

        def judge(what, cm, label, fix):
            lo, hi = table["sizes"][what]
            if lo <= cm <= hi:
                notes.append(f"{label}: {cm:.0f} cm, and a {what} is {lo} to {hi} cm")
            elif lo / 1.25 <= cm <= hi * 1.25:       # the table is approximate: just outside is a question, not an error
                reviews.append(f"{label}: {cm:.0f} cm, a little outside a {what}'s {lo} to {hi} cm - is it that kind of {what}?")
            else:
                flags.append(f"{label}: {cm:.0f} cm, but a {what} is {lo} to {hi} cm - {fix(lo, hi)}")
        seen = set()
        for pr in S.get("props", []) + S.get("foreground", []):
            name = pr["piece"]
            if name in seen:
                continue
            seen.add(name)
            what = R.get("as", {}).get(name) or table["aka"].get(name) or name
            if what not in table["sizes"]:
                notes.append(f'size of {name}: no real height for "{what}" - say what it is in "real": {{"as": {{...}}}}, or add it to sizes.json')
                continue
            s_ = S["scales"][name]
            judge(what, s_ * hcm, f"size of {name} (scale {s_})",
                  lambda lo, hi: f"scale it {lo / hcm:.2f} to {hi / hcm:.2f}" + (", or make it a card of its own" if hi / hcm > 4 else ""))
        for c in sc.cards:
            k = c.get("known")
            if not k:
                continue
            what = k["object"]
            if what not in table["sizes"]:
                notes.append(f'card {c["id"]}: no real height for "{what}" in sizes.json')
                continue
            sy = c["scale"][1] if isinstance(c.get("scale"), list) else c.get("scale", 1)
            sp = c["speed"] if c["speed"] is not None else 1.0
            per_cm = sc.body_h * sp / hcm                     # screen px per real cm at this card's distance
            judge(what, k["px"] * sy / per_cm, f"card {c['id']} (its {what}, {k['px']} px in its image, at speed {sp:.2f})",
                  lambda lo, hi: f"scale the card about {(lo + hi) / 2 * per_cm / k['px']:.2f} instead of {sy}, or stand it where its speed fits that size")
    if a.shots:
        os.makedirs(a.shots, exist_ok=True)
        a0, _ = sc.render(cams[0])
        a1, _ = sc.render(cams[-1])
        both = np.concatenate([a0, np.zeros((a0.shape[0], 8, 3), np.uint8), a1], 1)
        Image.fromarray(both).save(os.path.join(a.shots, "two_camera.png"))
        notes.append(f"shots: {a.shots}/two_camera.png (camera at {cams[0]:.0f} and {cams[-1]:.0f})")
    for n in notes:
        print("ok    " + n)
    for r in reviews:
        print("REVIEW " + r)
    for f in flags:
        print("FLAG  " + f)
    print(f"{len(flags)} flag(s)")
    sys.exit(1 if flags else 0)


def grade(rgba, light):
    a = rgba.astype(float)
    col, amt = np.array(light["colour"], float) / 255, float(light["amount"])
    a[..., :3] = a[..., :3] * (1 - amt) + a[..., :3] * col * amt
    return a.astype(np.uint8)


def to_lab(rgb):
    import cv2
    px = np.clip(rgb.reshape(-1, 1, 3), 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(px, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float)
    lab[:, 0] *= 100 / 255
    lab[:, 1:] -= 128
    return lab


def palette_of(path, k=24):
    import cv2
    im = Image.open(path).convert("RGB")
    im = im.resize((240, max(1, int(im.height * 240 / im.width))))
    lab = to_lab(np.asarray(im)).astype(np.float32)
    _, _, centres = cv2.kmeans(lab, k, None, (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, .5), 3, cv2.KMEANS_PP_CENTERS)
    return centres


def off_palette(rgba, pal, de=20):
    a = rgba[rgba[..., 3] > 200] if rgba.shape[-1] == 4 else rgba.reshape(-1, 3)
    if len(a) == 0:
        return 0.0
    a = a[np.random.default_rng(0).choice(len(a), min(len(a), 20000), replace=False)][:, :3]
    lab = to_lab(a)
    d = np.sqrt(((lab[:, None, :] - pal[None, :, :]) ** 2).sum(-1)).min(1)
    return float((d > de).mean())


def hero_body_ratio(hero):
    """The hero's visible body as a share of his frame's height: his frames carry empty space
    above and below him, and every size in a scene is given against the body people see."""
    rs = []
    for f in hero["idle"][:2] + hero["run"][:4]:
        im = np.asarray(Image.open(io.BytesIO(base64.b64decode(f["src"].split(",")[1]))).convert("RGBA"))
        ys = np.where(im[..., 3].max(1) > 128)[0]
        if len(ys):
            rs.append((ys.max() - ys.min() + 1) / im.shape[0])
    return float(np.median(rs)) if rs else 1.0


def load_sizes(real):
    """Real heights in centimetres: sizes.json beside this script, plus any the scene adds."""
    t = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sizes.json")))
    t["sizes"].update(real.get("sizes", {}))
    return t


def pr_h_screen(sc, pr):
    c = sc.card[pr["on"]]
    speed = sc.s_of(pr["base"]) if c.get("flat") else c["speed"]
    return sc.s["scales"][pr["piece"]] * sc.body_h * speed


def lab_mean(rgb):
    import cv2
    px = np.clip(rgb.reshape(-1, 1, 3), 0, 255).astype(np.uint8)
    lab = cv2.cvtColor(px, cv2.COLOR_RGB2LAB).reshape(-1, 3).astype(float)
    lab[:, 0] *= 100 / 255
    lab[:, 1:] -= 128
    return lab.mean(0)


# ---------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("grid"); g.add_argument("image"); g.add_argument("--out", required=True); g.add_argument("--step", type=int, default=72)
    pc = sub.add_parser("pieces"); pc.add_argument("sheet"); pc.add_argument("--out", required=True)
    pc.add_argument("--frame", type=int, default=0, help="the frame of a clip to cut the stills from")
    pc.add_argument("--clip", help="an animated sheet: cut each piece's frames from it too"); pc.add_argument("--frames", default="0:96:6")
    ly = sub.add_parser("layer"); ly.add_argument("image"); ly.add_argument("--out", required=True)
    ly.add_argument("--no-tile", action="store_true"); ly.add_argument("--blend", type=int, default=96)
    lp = sub.add_parser("loop"); lp.add_argument("src"); lp.add_argument("--out", required=True)
    lp.add_argument("--from", dest="frm", type=int, default=0); lp.add_argument("--to", type=int)
    lp.add_argument("--blend", type=int, default=24); lp.add_argument("--every", type=int, default=1)
    cv = sub.add_parser("carve"); cv.add_argument("source"); cv.add_argument("--out", required=True)
    cv.add_argument("--crop", required=True); cv.add_argument("--top", type=int, required=True)
    cv.add_argument("--far-row", type=int, required=True); cv.add_argument("--flat-rows", required=True)
    cv.add_argument("--near-rows", required=True); cv.add_argument("--ground-rows", required=True)
    cv.add_argument("--mirror", action="store_true"); cv.add_argument("--every", type=int, default=1)
    st = sub.add_parser("stitch"); st.add_argument("clip"); st.add_argument("--out", required=True); st.add_argument("--every", type=int, default=4)
    sk = sub.add_parser("sky"); sk.add_argument("painting"); sk.add_argument("--out", required=True)
    sk.add_argument("--horizon-row", type=int, help="the painting's row where the sky ends behind everything")
    sk.add_argument("--width", type=int, default=1600); sk.add_argument("--height", type=int)
    b = sub.add_parser("build"); b.add_argument("scene"); b.add_argument("--out", required=True)
    c = sub.add_parser("check"); c.add_argument("scene"); c.add_argument("--shots"); c.add_argument("--contrast", type=float, default=22)
    a = p.parse_args()
    {"grid": cmd_grid, "pieces": cmd_pieces, "layer": cmd_layer, "loop": cmd_loop, "carve": cmd_carve,
     "stitch": cmd_stitch, "sky": cmd_sky, "build": cmd_build, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    main()
