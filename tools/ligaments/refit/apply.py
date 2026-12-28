"""Step 2b of the ligament build: put the refitted shapes over the plainly reduced ones.
Run: python -I tools/ligaments/refit/apply.py WORKDIR REGION      (run_all.sh does it for LAYER=ligament)
In:  WORKDIR/geom_{level}.npz (decimate.py), shapes/<REGION>.npz (collect.py)     Out: the same geom files, parts replaced
Why: the source draws many ligaments through each other, through their capsule or through the bone, and reducing the
triangles of each part on its own makes more of it. See README.md."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'muscles'))
from parts import SHAPED  # (parts that only the refit makes: not in the geom files yet)
work, region = sys.argv[1:3]
path = os.path.join(HERE, 'shapes', region + '.npz')
if not os.path.exists(path): sys.exit(0)
S = np.load(path); rep_path = os.path.join(work, 'decimate_report.json'); rep = json.load(open(rep_path))
for lv in ('full', 'medium', 'low'):
    p = os.path.join(work, f'geom_{lv}.npz'); G = dict(np.load(p)); n = 0
    for key in S.files:
        l, k = key.split('/')
        if l != lv or not k.endswith('__v'): continue
        pid = k[:-3]
        if k not in G and pid not in SHAPED: sys.exit(f'{pid} is not a part of this build')
        G[k] = S[key].astype(np.float32); G[pid + '__f'] = S[f'{lv}/{pid}__f'].astype(np.int32); n += 1
        rep['parts'].setdefault(pid, {'source_triangles': 0})[lv] = {'refitted': True, 'triangles': int(len(G[pid + '__f'])), 'vertices': int(len(G[k]))}
    np.savez_compressed(p, **G)
    rep['levels'][lv]['triangles'] = int(sum(len(G[k]) for k in G if k.endswith('__f')))
    print('refitted', lv, n, 'parts, all parts', rep['levels'][lv]['triangles'], 'triangles')
json.dump(rep, open(rep_path, 'w'), indent=1)
