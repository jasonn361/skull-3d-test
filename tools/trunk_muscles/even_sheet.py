"""Evens out a muscle that is a sheet with two faces (the dome of the diaphragm): the small dents of the atlas' close-up model and
the dark triangles its slivers throw.

patches   For each point that has the sheet all round it, a curved patch (a quadric) is laid through its own face within REACH mm; what
          lies far off the patch (the dent itself) loses its say. The point goes to the patch, and the way the patch looks there is the
          way it is shaded. Points by a border of the sheet or of an opening stay where they are.
turned    Slivers go: the edge between two triangles is turned to the other two corners where that makes the triangles rounder
          (Delaunay's rule: the two angles opposite the edge add up to more than 180 degrees).
unfolded  Triangles that lie folded over (they look away from their surroundings) open again: their points go to the middle of their
          neighbours, half the way per round, until none is left.
calm      A value of the points (how deep they lie in the tendon) averaged over the sheet round them, so that its border has no teeth."""
import numpy as np
import trimesh
from scipy.spatial import cKDTree

REACH, NEAR = 16.0, 7.0                     # mm: how far the patch looks, and the distance at which a point's say has faded to 60 %
BORDER = 7.0                                # mm: a point nearer than this to a border stays
LEAST = 0.12                                # mm: unevenness the patch does not count as a dent


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def by_area(v, f):
    """the normals of the points, each triangle weighted by its area: a sliver has no say"""
    g = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n = np.zeros_like(v)
    for k in range(3):
        np.add.at(n, f[:, k], g)
    return unit(n)


def ways(x, m, n, reach=10.0):
    """for every point the direction square to the sheet on its own face, from the triangles within reach"""
    tree = cKDTree(m.triangles_center); near = [np.array(j, int) for j in tree.query_ball_point(x, reach)]
    for _ in range(3):
        n = unit(np.array([(m.face_normals[k] * m.area_faces[k, None]).sum(0) if len(k := j[m.face_normals[j] @ n[i] > 0.2]) else n[i] for i, j in enumerate(near)]))
    return n


def patches(x, F):
    """for every point (mm): how far along which way it goes to its patch, the way the patch looks there, and whether it has one"""
    m = trimesh.Trimesh(x, F, process=False); q, t = trimesh.sample.sample_surface(m, int(m.area), seed=2); look = m.face_normals[t]; own = by_area(x, F); N = ways(x, m, own); go, to, has = np.zeros_like(x), own.copy(), np.zeros(len(x), bool)
    for i, j in enumerate(cKDTree(q).query_ball_point(x, REACH)):
        j = np.array(j, int); n = N[i]; d = q[j[look[j] @ n > 0.35]] - x[i]; d = d[np.abs(d @ n) < 9]; u = unit(np.cross(n, [1, 0, 0] if abs(n[0]) < 0.9 else [0, 1, 0])); v = np.cross(n, u); a, b, h = d @ u, d @ v, d @ n; r = np.hypot(a, b)
        if len(h) < 60 or np.histogram(np.degrees(np.arctan2(b, a))[(r > 0.55 * BORDER) & (r < 1.6 * BORDER)], 8, (-180, 180))[0].min() < 3:
            continue
        g = np.exp(-(r / NEAR) ** 2 / 2); A = np.stack([np.ones(len(a)), a, b, a * a, a * b, b * b], 1); w = g
        for _ in range(6):
            c = np.linalg.lstsq(A * np.sqrt(w)[:, None], h * np.sqrt(w), rcond=None)[0]; off = np.abs(h - A @ c); w = g * np.clip(1 - (off / (4.7 * max(LEAST, 1.48 * np.median(off[g > 0.2])))) ** 2, 0, 1) ** 2
        go[i] = n * c[0]; to[i] = unit(n - u * c[1] - v * c[2]); has[i] = True
    return go, to, has


def turned(x, F, free):
    """the triangles without slivers: no point moves. free: the points among which edges may turn"""
    F = [list(t) for t in np.asarray(F).tolist()]; of = {}
    for t, (a, b, c) in enumerate(F):
        for e in ((a, b), (b, c), (c, a)):
            of[e] = t

    def corner(p, a, b):
        u, v = x[a] - x[p], x[b] - x[p]; return np.arctan2(np.linalg.norm(np.cross(u, v)), u @ v)
    todo = [e for e in of if e[0] < e[1]]; n = 0
    while todo and n < 20 * len(F):
        a, b = todo.pop(); n += 1
        if (a, b) not in of or (b, a) not in of:
            continue
        s, t = of[a, b], of[b, a]; c, d = [k for k in F[s] if k not in (a, b)][0], [k for k in F[t] if k not in (a, b)][0]
        if not (free[a] and free[b] and free[c] and free[d]) or (c, d) in of or (d, c) in of or corner(c, a, b) + corner(d, a, b) < np.pi + 0.02:
            continue
        look = lambda i, j, k: np.cross(x[j] - x[i], x[k] - x[i]); was = look(a, b, c) + look(b, a, d)                # noqa: E731
        if min(look(a, d, c) @ was, look(d, b, c) @ was) <= 0:                                                  # (it would fold over)
            continue
        for e in ((a, b), (b, a)):
            del of[e]
        F[s], F[t] = [a, d, c], [d, b, c]
        for t_ in (s, t):
            i, j, k = F[t_]; of[i, j] = of[j, k] = of[k, i] = t_
        todo += [(min(e), max(e)) for e in ((a, d), (d, b), (b, c), (c, a))]
    return np.array(F)


def unfolded(x, F, where, rounds=40):
    """the points x with the folded triangles opened, among the points that `where` (a test of points, mm) allows"""
    x = x.copy(); e = np.unique(np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1), axis=0); e = np.concatenate([e, e[:, ::-1]])
    for _ in range(rounds):
        n = by_area(x, F); f = unit(np.cross(x[F[:, 1]] - x[F[:, 0]], x[F[:, 2]] - x[F[:, 0]])); k = np.unique(F[(f * unit(n[F].mean(1))).sum(1) < 0.35]); k = k[where(x[k])]
        if not len(k):
            break
        w = 1 / np.maximum(np.linalg.norm(x[e[:, 0]] - x[e[:, 1]], axis=1), 0.5); middle = np.stack([np.bincount(e[:, 0], w * x[e[:, 1], a], len(x)) for a in range(3)], 1) / np.bincount(e[:, 0], w, len(x))[:, None]; x[k] += 0.5 * (middle[k] - x[k])
    return x


def calm(x, F, g, reach=5.0):
    """the value g of the points averaged over their own face of the sheet, less and less with the distance (reach: where it has faded to 60 %)"""
    m = trimesh.Trimesh(x, F, process=False); q, t = trimesh.sample.sample_surface(m, int(m.area), seed=3); v = (g[m.faces[t]] * trimesh.triangles.points_to_barycentric(m.triangles[t], q)).sum(1); look = m.face_normals[t]; n = ways(x, m, by_area(x, F)); out = g.copy()
    for i, j in enumerate(cKDTree(q).query_ball_point(x, 2.5 * reach)):
        j = np.array(j, int); j = j[look[j] @ n[i] > 0.35]
        if len(j) > 30:
            d = q[j] - x[i]; w = np.exp(-(d ** 2).sum(1) / (2 * reach ** 2)); A = np.c_[np.ones(len(j)), d] * np.sqrt(w)[:, None]; out[i] = np.linalg.lstsq(np.vstack([A, np.diag([0, 0.1, 0.1, 0.1])[1:]]), np.r_[v[j] * np.sqrt(w), 0, 0, 0], rcond=None)[0][0]
    return out
