import sys, json
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
import numpy as np, cv2
from joins import diff, Q
from analyse_clip import key
L = np.load('joinwork/loop.npy')[140:161]      # loop frames 141..161
LM = np.load('joinwork/loop_mirror.npy')[140:161]
steps = [diff(L[i], L[(i + 1) % 21]) for i in range(21)]
print('loop step median %.1f  max %.1f  (seam %.1f)' % (np.median(steps), max(steps), steps[-1]))
# standing key frame on the small canvas
st = cv2.cvtColor(cv2.imread('keyframes/krish_standing.png'), cv2.COLOR_BGR2RGB)
st = cv2.resize(st, (3840 // Q, 2160 // Q), interpolation=cv2.INTER_AREA)
al, _ = key(st)
S = np.dstack([cv2.cvtColor(st, cv2.COLOR_RGB2GRAY).astype(np.float32) * al, al * 255])
out = {'loop_step_median': float(np.median(steps))}
for name in ['2184', '2185', '2188', '2189', '2190', '2192']:
    C = np.load(f'joinwork/{name}.npy')
    D = np.array([[diff(c, l) for l in L] for c in C])
    DM = np.array([[diff(c, l) for l in LM] for c in C])
    DS = np.array([diff(c, S) for c in C])
    np.save(f'joinwork/D_{name}.npy', D); np.save(f'joinwork/DM_{name}.npy', DM); np.save(f'joinwork/DS_{name}.npy', DS)
    print(name)
    print('  to loop (best loop frame:diff) every 4th frame:')
    print('   ', ' '.join(f'{i+1}:{141+D[i].argmin()}/{D[i].min():.0f}' for i in range(0, 192, 4)))
    print('  to mirrored loop min every 4th:', ' '.join(f'{DM[i].min():.0f}' for i in range(0, 192, 4)))
    print('  to standing every 4th:', ' '.join(f'{v:.0f}' for v in DS[::4]))
