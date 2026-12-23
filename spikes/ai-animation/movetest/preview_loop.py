"""Preview a cut run loop: big on the left, game size (140 px tall at 1080p) on the right,
each on a ground strip that moves at the speed his planted foot travels, so a sliding foot
shows. Writes an H.264 MP4 at 24 fps.

python3 -I preview_loop.py CUT_DIR NAME BELT_PX_PER_FRAME OUT.mp4 [SECONDS] [FPS]
"""
import glob, json, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw

W, H = 1920, 1080
BG = (236, 228, 206)
GROUND = (196, 178, 140)
TICK = (150, 128, 92)


def main(cut_dir, name, belt, out, seconds=6, fps=24):
    belt, seconds, fps = float(belt), float(seconds), int(fps)
    info = json.load(open(f"{cut_dir}/{name}.json"))
    frames = [Image.open(f"{cut_dir}/{r['file']}").convert("RGBA") for r in info["frames"]]
    gy = info["ground_y_in_box"]
    bw, bh = frames[0].size
    body_h = gy - min(int(np.where(np.asarray(f)[..., 3] > 128)[0].min()) for f in frames)
    panels = [  # (scale, ground y on screen, centre x)
        (720 / body_h, 900, 560),
        (140 / body_h, 900, 1480),
    ]
    sized = [[f.resize((max(1, round(bw * s)), max(1, round(bh * s))), Image.LANCZOS) for f in frames] for s, _, _ in panels]
    n = int(seconds * fps)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                          "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                          "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    for t in range(n):
        can = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(can)
        d.line([(960, 0), (960, H)], fill=(210, 200, 178), width=2)
        for (s, gys, cx), fs in zip(panels, sized):
            x0, x1 = cx - 440, cx + 440
            d.rectangle([x0, gys - round(20 * s * 2.2), x1, gys + 60], fill=GROUND)
            off = (t * belt * s) % max(8, 120 * s * 2.2)
            step = max(8, 120 * s * 2.2)
            x = x1 + 0.0 - off
            while x > x0:
                d.line([(x, gys - round(20 * s * 2.2)), (x - 30 * s * 2.2, gys + 60)], fill=TICK, width=max(1, round(3 * s * 2.2)))
                x -= step
            f = fs[t % len(fs)]
            can.paste(f, (round(cx - f.size[0] / 2), round(gys - gy * s)), f)
        d.text((40, 40), "big, for detail", fill=(90, 80, 60))
        d.text((1000, 40), "game size: 140 px tall at 1080p", fill=(90, 80, 60))
        p.stdin.write(can.tobytes())
    p.stdin.close()
    p.wait()
    print(out, n, "frames")


if __name__ == "__main__":
    main(*sys.argv[1:])
