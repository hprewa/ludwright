import sys, json, time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
import numpy as np, cv2
from joins import clip_map, decode, grab, mapped_small, diff, Q
from analyse_clip import key
maps = json.load(open('joinwork/maps.json'))
L = np.load('joinwork/loop.npy')[140:161]; LM = np.load('joinwork/loop_mirror.npy')[140:161]
st = cv2.cvtColor(cv2.imread('keyframes/krish_standing.png'), cv2.COLOR_BGR2RGB)
st = cv2.resize(st, (3840 // Q, 2160 // Q), interpolation=cv2.INTER_AREA)
al, _ = key(st); S = np.dstack([cv2.cvtColor(st, cv2.COLOR_RGB2GRAY).astype(np.float32) * al, al * 255])
for name, clip in [('2194', 'clips/batch3/1000042194.mp4'), ('2195', 'clips/batch3/1000042195.mp4')]:
    M, score, sc = clip_map(grab(clip, 1), 'keyframes/krish_run.png')
    maps[name] = {'M': M.tolist(), 'score': score, 'zoom': sc * 2, 'key': 'keyframes/krish_run.png', 'clip': clip}
    C = mapped_small(decode(clip), M); np.save(f'joinwork/{name}.npy', C)
    D = np.array([[diff(c, l) for l in L] for c in C]); DM = np.array([[diff(c, l) for l in LM] for c in C])
    DS = np.array([diff(c, S) for c in C]); stp = [diff(C[i], C[i + 1]) for i in range(len(C) - 1)]
    np.save(f'joinwork/D_{name}.npy', D); np.save(f'joinwork/DM_{name}.npy', DM); np.save(f'joinwork/DS_{name}.npy', DS)
    print(name, f'face {score:.3f} zoom {sc*2:.2f}')
    print('  motion /10:', ''.join(str(min(9, int(v / 10))) for v in stp))
    print('  best loop match every 2nd:', ' '.join(f'{i+1}:{141+D[i].argmin()}/{D[i].min():.0f}' for i in range(0, 192, 2)))
    print('  best mirrored match every 2nd:', ' '.join(f'{i+1}:{141+DM[i].argmin()}/{DM[i].min():.0f}' for i in range(0, 192, 2)))
    print('  to standing every 4th:', ' '.join(f'{v:.0f}' for v in DS[::4]))
json.dump(maps, open('joinwork/maps.json', 'w'), indent=1)
