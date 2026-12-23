#!/usr/bin/env python3
"""Single points that stand out of a muscle in the worked-out shapes (content/drape/*.json), and sheets that crumple.

A point that is held on another bone than the points round it, or that was pushed out of a bone on its far side, shows as a little
tent on the sheet (2026-12-23: the pectoralis major under the collarbone, 15 mm). Every point is measured against the mean of its
neighbours, along the surface's own outward direction, less what it stands out at rest; only points that can be seen from some
side count.

A sheet that is pressed together folds up like paper: neighbouring triangles that lay flat at rest stand back to back. The length of
such folds is summed for each muscle (2026-12-23: the trapezius beside the shoulder blade drawn forward, 2.5 m; the platysma's front
edge in the shrug, 3.1 m); the worst muscles are named.

    python3 tools/motions/peaks.py [file ...]        all files, about 3 seconds each; the last line is PASS or FAIL
"""
import base64, json, os, sys
import numpy as np, scipy.sparse as sp, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drape as D

MOST = 9.0     # mm: more than this fails
SAY = 5.0      # mm: from here on a point is named
SIDES = np.array([[a, b, c] for a in (-1, 0, 1) for b in (-0.5, 0, 0.5) for c in (-1, 0, 1) if a or c], float)
SIDES /= np.linalg.norm(SIDES, axis=1, keepdims=True)


def shapes(d):
    """{part: (resting points, triangles, [its shape at each step])} of a file"""
    ints = lambda b: np.frombuffer(base64.b64decode(b), np.int16).astype(float); out = {}
    for pid, p in d['parts'].items():
        layer = next(L for L in D.LAYERS if any(q['id'] == pid for q in _manifest(L)['parts']))
        V, F, _, _ = D.weld(*D.muscle_mesh(layer, pid)[:2]); n = p['n']
        out[pid] = (V, F, D.played(V, ints(p['p']).reshape(n, 3), ints(p['f']).reshape(-1, n, 12)))
    return out


_m = {}


def _manifest(layer):
    if layer not in _m: _m[layer] = json.load(open(os.path.join(D.ROOT, 'models', layer, 'manifest.json')))
    return _m[layer]


def outs(V, F, Y):
    """how far each point stands out of the surface at rest and now (m), and which way is out"""
    E = np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); n = len(V)
    A = sp.coo_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n)).tocsr(); A.data[:] = 1
    k = np.maximum(np.asarray(A.sum(1)).ravel(), 1)[:, None]
    f = lambda X: np.einsum('ij,ij->i', X - (A @ X) / k, D.normals(X, F))
    return f(V), f(Y), D.normals(Y, F)


def folds(V, F, X):
    """the length (m) of the edges whose two triangles stand back to back in each shape of X and did not at rest"""
    m = trimesh.Trimesh(V, F, process=False); j, e = m.face_adjacency, m.face_adjacency_edges
    def lean(Y):
        n = np.cross(Y[F[:, 1]] - Y[F[:, 0]], Y[F[:, 2]] - Y[F[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        return np.einsum('ij,ij->i', n[j[:, 0]], n[j[:, 1]])
    flat = lean(V) > 0.3
    return [np.linalg.norm(Y[e[:, 0]] - Y[e[:, 1]], axis=1)[flat & (lean(Y) < 0)].sum() for Y in X]


def peaks(name):
    d = json.load(open(os.path.join(D.ROOT, 'content/drape', name + '.json'))); P = shapes(d); rows = []
    for s in range(len(next(iter(P.values()))[2])):
        at = np.cumsum([0] + [len(V) for V, _, _ in P.values()])
        ray = trimesh.ray.ray_triangle.RayMeshIntersector(trimesh.Trimesh(np.vstack([X[s] for _, _, X in P.values()]), np.vstack([F + a for (_, F, _), a in zip(P.values(), at)]), process=False))
        for pid, (V, F, X) in P.items():
            rest, now, N = outs(V, F, X[s]); g = (now - np.maximum(rest, 0)) * 1000; q = np.flatnonzero(g > SAY)
            if not len(q): continue
            seen = np.zeros(len(q), bool)
            for w in SIDES:
                o = (N[q] @ w > 0.05) & ~seen
                if o.any(): seen[np.flatnonzero(o)] = ~ray.intersects_any(X[s][q[o]] + 3e-4 * N[q[o]] + 2e-4 * w, np.tile(w, (o.sum(), 1)))
            rows += [(g[i], D.base(pid), s, np.round(1000 * V[i]).astype(int).tolist(), np.round(1000 * X[s][i]).astype(int).tolist()) for i in q[seen]]
    return sorted(rows, reverse=True), sorted(((max(q), D.base(pid), int(np.argmax(q))) for pid, x in P.items() for q in [folds(*x)]), reverse=True)


def main():
    names = [os.path.basename(a).replace('.json', '') for a in sys.argv[1:]] or sorted(f[:-5] for f in os.listdir(os.path.join(D.ROOT, 'content/drape')) if f.endswith('.json'))
    bad = 0
    for n in names:
        r, f = peaks(n); bad += sum(x[0] > MOST for x in r)
        print('%-40s %s' % (n, '%d points stand out by more than %.0f mm, at most %.1f' % (len(r), SAY, r[0][0]) if r else 'none by more than %.0f mm' % SAY))
        for x in r[:6]: print('    %.1f mm  %s, step %d, at rest %s, now %s' % x)
        print('    folds: ' + ', '.join('%s %.1f m (step %d)' % (b, l, k) for l, b, k in f[:4]))
    print('PEAKS: ' + ('PASS' if not bad else 'FAIL (%d points over %.0f mm)' % (bad, MOST))); sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
