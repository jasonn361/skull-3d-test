#!/usr/bin/env python3
"""Single points that stand out of a muscle in the worked-out shapes (content/drape/*.json), and sheets that crumple.

A point that is held on another bone than the points round it, or that was pushed out of a bone on its far side, shows as a little
tent on the sheet (2026-12-23: the pectoralis major under the collarbone, 15 mm). Every point is measured against the mean of its
neighbours, along the surface's own outward direction, less what it stands out at rest; only points that can be seen from some
side count.

A sheet that is pressed together folds up like paper: neighbouring triangles that lay flat at rest stand back to back. The length of
such folds is summed for each muscle (2026-12-23: the trapezius beside the shoulder blade drawn forward, 2.5 m; the platysma's front
edge in the shrug, 3.1 m); the worst muscles are named.

A strap that sinks into what it lies on is not seen on the muscle itself (2026-12-23: the levator scapulae in the shrug, two thirds of
it inside the neck's deep muscles, seen with the trapezius off): what a muscle covers or glides over (COVERS and GLIDE in drape.py) must
not stand out over its outer side; how much of it does is said in square centimetres, more than SUNK fails.

A muscle whose two sides change places shows its inside: a dark patch with torn edges (2026-12-23: the serratus anterior with the arm
overhead, 28 cm2 of it; the dark line beside the pectoralis major's lowest slip, 1.7). Each muscle is looked at alone, from sixteen sides, and
what is seen of its inner side, less what is at rest, is said in square centimetres, more than TURNED fails.

    python3 tools/motions/peaks.py [movement or muscle or path/to/its.json ...]     all files, about 20 seconds each; the last line is PASS or FAIL
"""
import base64, json, os, sys
import numpy as np, scipy.sparse as sp, trimesh
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drape as D

MOST = 9.0     # mm: more than this fails
SAY = 5.0      # mm: from here on a point is named
SUNK = 2.5     # cm2: more of a muscle than this inside what it should lie over fails
TURNED = 5.0   # cm2: more of a muscle's inner side than this in view fails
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


_still = {}


def still(names):
    """the deep muscles of the back, right side, that stay where they are (points spread 2 mm apart)"""
    for L in ('back_muscles', 'thorax_muscles', 'neck_muscles'):
        for q in _manifest(L)['parts']:
            if D.base(q['id']) in names and q['id'].endswith('_r') and q['id'] not in _still:
                t = trimesh.Trimesh(*D.weld(*D.muscle_mesh(L, q['id'])[:2])[:2], process=False); _still[q['id']] = trimesh.sample.sample_surface(t, int(t.area / 4e-6), seed=3)[0]
    return {p: E for p, E in _still.items() if D.base(p) in names}


def sunk(P):
    """[(cm2, muscle, what stands out over it, step, mm)]: what a muscle covers or glides over, seen from outside"""
    ray = trimesh.ray.ray_triangle.RayMeshIntersector; rows = []
    for pid, (V, F, X) in P.items():
        b = D.base(pid); own = [p for p in P if D.base(p) in D.COVERS.get(b, [])]; lie = still(D.GLIDE.get(b, []))
        if not own and not lie: continue
        t = trimesh.Trimesh(V, F, process=False); top = F[np.einsum('ij,ij->i', t.face_normals, D.outdir(t.triangles_center)) > 0.15]
        E = {p: (lambda s, e=e: e) for p, e in lie.items()}
        for p in own:
            v, f, x = P[p]; q = trimesh.Trimesh(v, f, process=False); Q, k = trimesh.sample.sample_surface(q, int(q.area / 4e-6), seed=3); w = trimesh.triangles.points_to_barycentric(q.triangles[k], Q)
            E[p] = lambda s, v=v, f=f, x=x, k=k, w=w: np.einsum('ij,ijk->ik', w, (v if s < 0 else x[s])[f[k]])
        def out(Y, e):   # (how far each of the points e stands out over the outer side of the muscle at Y)
            h = np.zeros(len(e)); q = np.flatnonzero(np.all((e > Y.min(0) - 0.01) & (e < Y.max(0) + 0.01), 1))
            if not len(q): return h
            d = D.outdir(e[q]); at, i, _ = ray(trimesh.Trimesh(Y, top, process=False)).intersects_location(e[q], -d, multiple_hits=False)
            if not len(i): return h
            g = np.linalg.norm(np.reshape(at, (-1, 3)) - e[q[i]], axis=1); k = (g > 3e-4) & (g < 0.015); i, g = i[k], g[k]
            k = ~ray(trimesh.Trimesh(Y, F, process=False)).intersects_any(e[q[i]] + 1e-4 * d[i], d[i]) if len(i) else np.zeros(0, bool); h[q[i[k]]] = g[k]
            return h
        for p, e in E.items():
            rest = (out(V, e(-1)) > 0).sum()
            rows += [((n - rest) * 0.04, b, D.base(p), s, round(1000 * h.max(), 1)) for s in range(len(X)) for h in [out(X[s], e(s))] for n in [(h > 0).sum()] if n > rest]
    best = {}
    for r in sorted(rows, reverse=True): best.setdefault(r[1:3], r)
    return list(best.values())


def turned(P, grid=0.0015):
    """[(cm2, muscle, step, its place at rest in mm)]: how much of a muscle's inner side is seen, from the side where it is most"""
    rows = []; ways = [np.array([np.sin(a) * np.cos(e), np.sin(e), np.cos(a) * np.cos(e)]) for a in np.arange(8) * np.pi / 4 for e in (-0.44, 0.26)]
    def seen(Y, F):
        t = trimesh.Trimesh(Y, F, process=False); fn = t.face_normals; c = Y.mean(0); R = 1.2 * np.linalg.norm(Y - c, axis=1).max(); best = (0, None)
        for d in ways:
            u = np.cross(d, [0, 1, 0]); u /= np.linalg.norm(u); v = np.cross(u, d); x, y = (Y - c) @ u, (Y - c) @ v
            g, h = np.meshgrid(np.arange(x.min(), x.max(), grid), np.arange(y.min(), y.max(), grid)); o = c + g.ravel()[:, None] * u + h.ravel()[:, None] * v + d * R
            k, _ = t.ray.intersects_id(o, np.repeat(-d[None], len(o), 0), multiple_hits=False); back = fn[k] @ d < -0.05
            if back.sum() * grid ** 2 * 1e4 > best[0]: best = (back.sum() * grid ** 2 * 1e4, k[back])
        return best
    for pid, (V, F, X) in P.items():
        rest = seen(V, F)[0]; n, s, k = 0, 0, None
        for i, Y in enumerate(X):
            c, faces = seen(Y, F)
            if c > n: n, s, k = c, i, faces
        if n - rest > 0.3: rows.append((n - rest, D.base(pid), s, np.round(1000 * V[F[k]].mean((0, 1))).astype(int).tolist()))
    return sorted(rows, reverse=True)


def peaks(name):
    d = json.load(open(name if name.endswith('.json') else os.path.join(D.ROOT, 'content/drape', name + '.json'))); P = shapes(d); rows = []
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
    return sorted(rows, reverse=True), sorted(((max(q), D.base(pid), int(np.argmax(q))) for pid, x in P.items() for q in [folds(*x)]), reverse=True), sunk(P), turned(P)


def main():
    names = sys.argv[1:] or sorted(f[:-5] for f in os.listdir(os.path.join(D.ROOT, 'content/drape')) if f.endswith('.json'))
    bad = 0
    for n in names:
        r, f, u, i = peaks(n); bad += sum(x[0] > MOST for x in r) + sum(x[0] > SUNK for x in u) + sum(x[0] > TURNED for x in i)
        print('%-40s %s' % (n, '%d points stand out by more than %.0f mm, at most %.1f' % (len(r), SAY, r[0][0]) if r else 'none by more than %.0f mm' % SAY))
        for x in r[:6]: print('    %.1f mm  %s, step %d, at rest %s, now %s' % x)
        print('    folds: ' + ', '.join('%s %.1f m (step %d)' % (b, l, k) for l, b, k in f[:9]))
        print('    inner side seen: ' + (', '.join('%s %.1f cm2 (step %d, at rest %s)' % (b, a, k, w) for a, b, k, w in i[:6]) or 'none'))
        print('    under what it should lie over: ' + (', '.join('%s %.1f cm2 in %s (step %d, %.0f mm)' % (b, a, c, k, h) for a, b, c, k, h in u[:6]) or 'nothing'))
    print('PEAKS: ' + ('PASS' if not bad else 'FAIL (%d places)' % bad)); sys.exit(1 if bad else 0)


if __name__ == '__main__': main()
