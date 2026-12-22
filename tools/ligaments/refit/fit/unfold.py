"""Small folded or needle-thin triangles of a light mesh: they turn away from the face around them and show as dark specks. Their shortest edge is drawn together; the outline of the mesh stays."""

import numpy as np, scipy.sparse as sp


def _n(v, f):
    n = np.cross(v[f[..., 1]] - v[f[..., 0]], v[f[..., 2]] - v[f[..., 0]])
    a = np.linalg.norm(n, axis=-1)
    return n / np.maximum(a, 1e-12)[..., None], a / 2


def around(v, f, rounds=2):
    """for each triangle the direction of the face around it (area weighted, a few rings)"""
    n, a = _n(v, f)
    K = len(v)
    M = sp.coo_matrix((np.ones(3 * len(f)), (f.T.ravel(), np.tile(np.arange(len(f)), 3))), (K, len(f))).tocsr()
    x = M @ (n * a[:, None])
    for _ in range(rounds):
        x = M @ ((M.T @ x) * a[:, None]) / 1.0
        l = np.linalg.norm(x, axis=1)
        x /= np.maximum(l, 1e-12)[:, None]
    y = M.T @ x
    return n, a, y / np.maximum(np.linalg.norm(y, axis=1), 1e-12)[:, None]


def unfold(v, f, hold=None, cos=0.35, rounds=40, thin=0.06):
    """hold: points that must not move (rims in the bone). Returns v, f, index of the old point each new point stands for, number of collapses"""
    v = np.asarray(v, float).copy()
    f = np.asarray(f, np.int64).copy()
    K = len(v)
    hold = np.zeros(K, bool) if hold is None else hold.copy()
    alive = np.arange(K)
    done = 0
    tabu = set()
    for _ in range(rounds):
        n, a, R = around(v, f)
        c = (n * R).sum(1)
        L = np.stack([np.linalg.norm(v[f[:, i]] - v[f[:, (i + 1) % 3]], axis=1) for i in range(3)], 1)
        q = 2 * a / np.maximum(L.max(1), 1e-9)  # (smallest height)
        bad = np.nonzero(((c < cos) | (q < thin)) & ~hold[f].any(1))[0]
        bad = bad[np.argsort(L[bad].min(1))]
        if not len(bad):
            break
        e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
        u, ct = np.unique(e, axis=0, return_counts=True)
        rim = np.zeros(K, bool)
        rim[u[ct == 1].ravel()] = True
        edge = {tuple(x) for x in u[ct == 1]}
        inc = [[] for _ in range(K)]
        for i, t in enumerate(f):
            inc[t[0]].append(i)
            inc[t[1]].append(i)
            inc[t[2]].append(i)
        used = np.zeros(K, bool)
        kill = np.zeros(len(f), bool)
        hit = 0
        for b in bad:
            if kill[b]:
                continue
            for k in np.argsort(L[b]):
                p, o = int(f[b][k]), int(f[b][(k + 1) % 3])
                key = (min(p, o), max(p, o))
                if key in tabu or used[p] or used[o]:
                    continue
                if rim[p] and rim[o] and key not in edge:
                    tabu.add(key)
                    continue
                Np = {int(x) for i in inc[p] for x in f[i]} - {p}
                No = {int(x) for i in inc[o] for x in f[i]} - {o}
                both = Np & No
                if len(both) != (1 if key in edge else 2):
                    tabu.add(key)
                    continue
                if used[list(Np | No)].any():
                    continue
                w = v[p] if rim[p] and not rim[o] else v[o] if rim[o] and not rim[p] else (v[p] + v[o]) / 2
                I = [i for i in set(inc[p]) | set(inc[o]) if not {p, o} <= {int(x) for x in f[i]}]
                T = f[I].copy()
                T[T == o] = p
                vv = v[T].copy()
                vv[T == p] = w
                m = np.cross(vv[:, 1] - vv[:, 0], vv[:, 2] - vv[:, 0])
                l = np.linalg.norm(m, axis=1)
                g = (m / np.maximum(l, 1e-12)[:, None] * R[I]).sum(1)
                if g.min() < min(cos, c[I + [b]].min() + 0.05) or l.min() / 2 < 1e-4:
                    tabu.add(key)
                    continue
                v[p] = w
                f[f == o] = p
                hold[p] |= hold[o]
                alive[o] = p
                used[list(Np | No)] = True
                used[[p, o]] = True
                kill[(f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 2] == f[:, 0])] = True
                hit += 1
                break
        f = f[~kill]
        done += hit
        if not hit:
            break
    u, i = np.unique(f, return_inverse=True)
    return v[u], i.reshape(-1, 3), u, done


def folded(v, f, hold=None, cos=0.35):
    n, a, R = around(v, f)
    q = (n * R).sum(1) < cos
    return q if hold is None else q & ~hold[f].any(1)
