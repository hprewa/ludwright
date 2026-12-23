import sys, json, time
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parent.parent))
import numpy as np
from joins import clip_map, decode, grab, mapped_small
t0 = time.time()
jobs = {
    'loop': ('clips/run_loop_v1.mp4', 'keyframes/krish_run.png'),
    '2184': ('clips/batch2/1000042184.mp4', 'keyframes/krish_standing.png'),
    '2185': ('clips/batch2/1000042185.mp4', 'keyframes/krish_run.png'),
    '2188': ('clips/batch2/1000042188.mp4', 'keyframes/krish_run.png'),
    '2189': ('clips/batch2/1000042189.mp4', 'keyframes/krish_run_other_foot.png'),
    '2190': ('clips/batch2/1000042190.mp4', 'keyframes/krish_run.png'),
    '2192': ('clips/batch2/1000042192.mp4', 'keyframes/krish_run_other_foot.png'),
}
maps = {}
for name, (clip, keyp) in jobs.items():
    M, score, sc = clip_map(grab(clip, 1), keyp)
    maps[name] = {'M': M.tolist(), 'score': score, 'zoom': sc * 2, 'key': keyp, 'clip': clip}
    fr = decode(clip)
    np.save(f'joinwork/{name}.npy', mapped_small(fr, M))
    if name == 'loop':
        np.save('joinwork/loop_mirror.npy', mapped_small(fr, M, mirror=True))
    print(name, f'face {score:.3f} zoom {sc*2:.2f}', f'{time.time()-t0:.0f}s', flush=True)
json.dump(maps, open('joinwork/maps.json', 'w'), indent=1)
