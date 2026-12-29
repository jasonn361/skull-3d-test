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
# the source has one piece too many of these, the lowest on each side: Gray (1918) knows no intra-articular ligament at rib 10
# ("in the joints of the first, tenth, eleventh, and twelfth ribs" it does not exist), and rib 11, which has no joint with the
# transverse process, has a rudiment of the costotransverse ligament at most. The cards of both say the same.
TOO_LOW = ('lig.intra_articular_costal_', 'lig.costotransverse_')


def without_lowest(v, f):
    """a part of several closed pieces without the lowest of them"""
    _, q = np.unique(np.round(v, 6), axis=0, return_inverse=True); q = q.ravel(); at = np.arange(q.max() + 1); e = q[f]
    while True:                      # (the smallest number of a piece spreads through it)
        new = at.copy(); low = at[e].min(1); [np.minimum.at(new, e[:, c], low) for c in range(3)]
        if (new == at).all(): break
        at = new
    at = at[q]; k = np.unique(at); gone = k[np.argmin([v[at == i, 1].mean() for i in k])]; keep = at != gone
    return v[keep], (np.cumsum(keep) - 1)[f[keep[f].all(1)]].astype(np.int32)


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
        e = S[f'{lv}/{pid}__e'].astype(np.int32) if f'{lv}/{pid}__e' in S.files else None      # (points put on edges, fit/denser.py: bake.py shades the part without them)
        if e is not None and tuple(e[-1]) == (len(G[k]), len(G[pid + '__f'])): G[pid + '__e'] = e[:-1]
        elif e is not None: print(lv, pid, 'was drawn anew after fit/denser.py: its list of added points is out of date')
        rep['parts'].setdefault(pid, {'source_triangles': 0})[lv] = {'refitted': True, 'triangles': int(len(G[pid + '__f'])), 'vertices': int(len(G[k]))}
    for pid in sorted(k[:-3] for k in G if k.startswith(TOO_LOW) and k.endswith('__v')):
        old = len(G[pid + '__v']); G[pid + '__v'], G[pid + '__f'] = without_lowest(G[pid + '__v'], G[pid + '__f'])
        rep['parts'][pid][lv].update(triangles=int(len(G[pid + '__f'])), vertices=int(len(G[pid + '__v']))); print(lv, pid, 'points', old, '>', len(G[pid + '__v']))
    np.savez_compressed(p, **G)
    rep['levels'][lv]['triangles'] = int(sum(len(G[k]) for k in G if k.endswith('__f')))
    print('refitted', lv, n, 'parts, all parts', rep['levels'][lv]['triangles'], 'triangles')
json.dump(rep, open(rep_path, 'w'), indent=1)
