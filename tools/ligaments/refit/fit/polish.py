"""Evens out a lighter face after it was laid: single points that a push left standing out (or dents between them) are moved a little until the
triangles round them look the way the accurate skin does, as long as nothing underneath comes nearer than allowed."""

import numpy as np, igl
from rough import Ref, fn_


def _lat(n):
    return np.array([(i / n, j / n, (n - i - j) / n) for i in range(n + 1) for j in range(n + 1 - i)])


def polish(v, f, R, hold, geo, need, sheets=(), gap=0.35, rounds=10, cut=0.93, tol=0.004, slack=0.1, ease=0.01, rims=True):
    """R: Ref (accurate skin); hold: points inside bone (stay); geo: distance from the bone line at each point; need: [(Solid, height wanted at each point)]; sheets: deeper faces that keep `gap`; rims: may points of the outline move too (a capsule's stay)"""
    v = np.asarray(v, float).copy()
    v0 = v.copy()
    f = np.asarray(f).astype(np.int64)
    K = len(v)
    inc = [[] for _ in range(K)]
    for i, t in enumerate(f):
        for a in t:
            inc[a].append(i)
    e = np.sort(np.vstack([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1)
    u, ct = np.unique(e, axis=0, return_counts=True)
    rim = np.zeros(K, bool)
    rim[u[ct == 1].ravel()] = True
    nb = [np.unique(f[inc[i]]) for i in range(K)]
    free = ~hold
    B = _lat(3)
    ns = len(B)
    ramp = 0.1 + 0.7 * geo
    G = [(S, np.minimum(lo, ramp)) for S, lo in need]
    gs = np.minimum(gap, ramp)
    lo_, hi_ = v.min(0) - 3, v.max(0) + 3
    sheets = [S for S in sheets if (S.v.min(0) < hi_).all() and (S.v.max(0) > lo_).all()]

    def refn(P):
        _, I, C = R.t.squared_distance(R.v, R.f, np.ascontiguousarray(P))
        q = R.f[np.asarray(I).ravel()]
        b = np.clip(
            np.nan_to_num(igl.barycentric_coordinates(np.ascontiguousarray(C), R.v[q[:, 0]], R.v[q[:, 1]], R.v[q[:, 2]]), nan=1 / 3), 0, 1
        )
        m = (R.N[q] * b[..., None]).sum(1)
        return m / np.maximum(np.linalg.norm(m, axis=1), 1e-9)[:, None], (R.root[q] * b).sum(1) < 0.34

    rng = np.random.default_rng(0)
    last = 1e9
    stuck = np.zeros(K, int)
    for rd in range(rounds):
        n, a = fn_(v, f)
        m, fr = refn(v[f].mean(1))
        x = np.where(fr, a * np.maximum(0, cut - (n * m).sum(1)), 0.0) * (~hold[f]).any(1)
        w = np.zeros(K)
        np.add.at(w, f.ravel(), np.repeat(x, 3))
        w[hold] = 0
        w[rim & (not rims)] = 0
        c = np.nonzero((w > tol) & (stuck < 3))[0]
        c = c[np.argsort(-w[c])]
        used = np.zeros(K, bool)
        sel = []
        for i in c:
            if not used[nb[i]].any():
                sel.append(i)
                used[nb[i]] = True
        if not sel:
            break
        sel = np.array(sel)
        N = np.array([(m[inc[i]] * a[inc[i]][:, None]).sum(0) for i in sel])
        N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
        T = np.array([v[[j for j in nb[i] if j != i]].mean(0) - v[i] for i in sel])
        T -= N * (T * N).sum(1)[:, None]
        T[rim[sel]] = 0
        Z = np.array([np.linalg.norm(v[nb[i]] - v[i], axis=1).max() for i in sel])
        X = np.cross(N, rng.normal(size=N.shape))
        X /= np.maximum(np.linalg.norm(X, axis=1), 1e-9)[:, None]
        X *= np.where(rim[sel], 0, 0.25 * Z)[:, None]
        Y = np.cross(N, X)
        h = np.array([(m[inc[i]] * 0).sum() for i in sel])
        O = (
            [0 * N]
            + [s * N for s in (0.08, -0.08, 0.2, -0.2, 0.45, -0.45, 0.9, -0.9)]
            + [0.35 * T, 0.75 * T]
            + [0.5 * T + s * N for s in (0.15, -0.15, 0.4, -0.4)]
            + [X, -X, Y, -Y]
        )
        O = np.stack(O, 1)
        nc = O.shape[1]  # (sel, cand, 3)
        fi = np.concatenate([inc[i] for i in sel])
        own = np.repeat(np.arange(len(sel)), [len(inc[i]) for i in sel])
        t = f[fi]
        cor = t == sel[own][:, None]
        V = np.repeat(v[t][:, None], nc, 1) + np.where(cor[:, None, :, None], O[own][:, :, None, :], 0.0)  # (ring face, cand, 3 corners, 3)
        cr = np.cross(V[:, :, 1] - V[:, :, 0], V[:, :, 2] - V[:, :, 0])
        l = np.linalg.norm(cr, axis=-1)
        dot = (cr * m[fi][:, None]).sum(-1) / np.maximum(l, 1e-9)
        A = l / 2
        E = np.where(fr[fi][:, None], A * np.maximum(0, cut - dot), 0) + np.where(l < 1e-3, 1.0, 0)
        P = np.einsum("kj,acjd->ackd", B, V).reshape(-1, 3)
        fre = (~hold[t]).astype(float) @ B.T > 0.6
        W = np.where(fre, 1.0, 0.0)[:, None, :] * (A / ns)[..., None]
        for S, g in G:
            d, I, C = S.near(P)
            s = ((P - C) * S.fn[I]).sum(1)
            d = np.where(s < 0, -d, d).reshape(len(fi), nc, ns)
            q = (g[t] @ B.T)[:, None, :]
            vi = np.maximum(0, q - slack - d)
            vi = np.where(d < -2.5, 0, vi)
            E += (W * (12 * vi**2 + 30 * np.maximum(0, 0.03 - d) ** 2 * (q > 0.05) * (d > -2.5))).sum(-1)
        for S in sheets:
            hh, lat, _n = S.at(P)[:3]
            hh = hh.reshape(len(fi), nc, ns)
            lat = lat.reshape(len(fi), nc, ns)
            q = (gs[t] @ B.T)[:, None, :]
            k = (lat < 0.2) & (hh > -2.5)
            E += (W * k * (12 * np.maximum(0, q - slack - hh) ** 2 + 30 * np.maximum(0, 0.03 - hh) ** 2)).sum(-1)
        J = np.zeros((len(sel), nc))
        np.add.at(J, own, E)
        J += ease * ((v[sel][:, None] + O - v0[sel][:, None]) ** 2).sum(-1)
        b = J.argmin(1)
        g = J[:, 0] - J[np.arange(len(sel)), b]
        ok = g > 1e-3
        v[sel[ok]] += O[np.arange(len(sel)), b][ok]
        stuck[sel[~ok]] += 1
        stuck[np.unique(np.concatenate([nb[i] for i in sel[ok]] + [np.zeros(0, int)])).astype(int)] = 0
    return v
