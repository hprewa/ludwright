import sys, json
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
import numpy as np, cv2
from joins import clip_map, decode, grab, mapped_small, diff, Q
maps = json.load(open('joinwork/maps.json'))
clip = 'clips/batch5/1000042196.mp4'
M, score, sc = clip_map(grab(clip, 1), 'keyframes/krish_standing.png')
maps['2196'] = {'M': M.tolist(), 'score': score, 'zoom': sc * 2, 'key': 'keyframes/krish_standing.png', 'clip': clip}
json.dump(maps, open('joinwork/maps.json', 'w'), indent=1)
C = mapped_small(decode(clip), M); np.save('joinwork/2196.npy', C)
n = len(C)
stp = [diff(C[i], C[i + 1]) for i in range(n - 1)]
print(f'face {score:.3f} zoom {sc*2:.2f}')
print('motion (x1, capped 9):', ''.join(str(min(9, int(v))) for v in stp))
print('step median %.1f' % np.median(stp))
# pairwise for loop search (every frame, but only pairs 24..120 apart)
P = np.full((n, n), 999.0)
for a in range(n):
    for b in range(a + 24, min(n, a + 121)):
        P[a, b] = diff(C[a], C[b])
np.save('joinwork/P_2196.npy', P)
cands = []
for a in range(n):
    for b in range(a + 24, min(n, a + 121)):
        seg = stp[a:b]
        cands.append((P[a, b] / max(np.median(seg), 1e-3), P[a, b], a + 1, b + 1, np.median(seg)))
cands.sort()
print('best loops (seam/median step, seam, from, to(=first again), median step):')
for c in cands[:15]:
    print('  %.2f  %.1f  %d -> %d  (%d frames)  %.1f' % (c[0], c[1], c[2], c[3], c[3] - c[2], c[4]))
# compare with the start's first frame and the current idle frame
S0 = np.load('joinwork/2184.npy')[10]      # start f11 (still standing)
I0 = np.load('joinwork/2185.npy')[127]     # stop f128 (the current idle)
ds = [diff(c, S0) for c in C]; di = [diff(c, I0) for c in C]
print('to start f11 every 4th:', ' '.join(f'{v:.0f}' for v in ds[::4]))
print('to current idle every 4th:', ' '.join(f'{v:.0f}' for v in di[::4]))
