"""Collect the refitted ligaments of the joints (fit_<joint>.py, lv.py) into one file per region.
Run: python collect.py <region> <joint> [<joint> ...]
In:  WORK/<joint>_{full,medium,low}.pkl   {"lig.<id>": (points in mm, triangles)}
     WORK/<joint>_{full,medium,low}_top.pkl   {"lig.<id>": which points belong to the outer face}
Out: shapes/<region>.npz   <level>/<part id>__v float32 in metres, <level>/<part id>__f uint16,
     <level>/<part id>__o 1 on the outer face, 0 on the inner one (lines.py: no ink line on the inner face's edge)
A joint given later wins where two joints refit the same part. Parts already in the file and not in the joints
given are kept, as long as fit/tuck_apply.py has not been over the file (MARK): after that give all joints of the region.
apply.py puts the shapes into the model build."""
import os, pickle, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get('REFIT_WORK', '/tmp/eng')
MARK = 'mark/tucked'


def body(n, f):
    """the body each triangle belongs to"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]]])
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1][f[:, 0]]


def flat(n, f):
    """triangles of a leftover of two faces lying on each other (a body of fewer than four triangles encloses nothing)"""
    c = body(n, f)
    return np.bincount(c)[c] < 4


def take(joints):
    """the parts of these joints, all three levels, as they go into the file"""
    out = {}
    for j in joints:
        whole = {}
        for lv in ('full', 'medium', 'low'):
            top = pickle.load(open(os.path.join(WORK, f'{j}_{lv}_top.pkl'), 'rb'))
            for k, (v, f) in sorted(pickle.load(open(os.path.join(WORK, f'{j}_{lv}.pkl'), 'rb')).items()):
                k = k if k.startswith('lig.') else 'lig.' + k
                v = (np.asarray(v, float) / 1000).astype(np.float32); f = np.asarray(f, np.int64); o = np.asarray(top[k], np.uint8)
                v, inv = np.unique(v, axis=0, return_inverse=True); f = inv.ravel()[f]; o = np.bincount(inv.ravel(), o) > 0                # (metres in 32 bit: two points may fall together)
                f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 2] != f[:, 0])]
                z = flat(len(v), f)
                gone = [v[np.unique(f[z][c == i])].mean(0) for c in [body(len(v), f[z])] for i in np.unique(c)] if z.any() else []
                f = f[~z]
                used, g = np.unique(f, return_inverse=True); v, f, o = v[used], g.reshape(f.shape), o[used]
                if lv == 'full':
                    whole[k] = v, f, o
                for p in gone:                                                                # (a small band that a light level made flat, such as the last one of the little toe, comes from the full level)
                    a, b, t = whole[k]; c = body(len(a), b); q = min(np.unique(c), key=lambda i: np.linalg.norm(a[np.unique(b[c == i])].mean(0) - p))
                    used, g = np.unique(b[c == q], return_inverse=True); f = np.vstack([f, g.reshape(-1, 3) + len(v)]); v = np.vstack([v, a[used]]); o = np.r_[o, t[used]]
                assert len(v) < 65536
                out[f'{lv}/{k}__v'] = v; out[f'{lv}/{k}__f'] = f.astype(np.uint16); out[f'{lv}/{k}__o'] = o.astype(np.uint8)
    return out


if __name__ == '__main__':
    region, joints = sys.argv[1], sys.argv[2:]
    path = os.path.join(HERE, 'shapes', region + '.npz')
    old = dict(np.load(path)) if os.path.exists(path) else {}
    out = {} if MARK in old else dict(old)
    out.update(take(joints))
    lost = sorted({k for k in old if k.startswith('full/')} - set(out))
    if lost: sys.exit('the file went through fit/tuck_apply.py: give all joints of the region. Missing: ' + ' '.join(k[5:-3] for k in lost if k.endswith('__v')))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    np.savez_compressed(path, **{k: out[k] for k in sorted(out)})
    ids = sorted({k.split('/')[1][:-3] for k in out})
    print(region, len(ids), 'parts', {lv: sum(len(out[f'{lv}/{k}__f']) for k in ids) for lv in ('full', 'medium', 'low')}, os.path.getsize(path), 'bytes')
