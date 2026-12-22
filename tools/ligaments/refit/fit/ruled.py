"""A band rebuilt from its own fibres: rows of points across it, joined by smooth curves, both ends carried on into the bones."""

from world import *
from scipy.interpolate import CubicSpline, PchipInterpolator


def along(P, n):
    """n points at equal distances on a smooth curve through P"""
    P = np.asarray(P, float)
    t = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
    if len(P) == 2:
        return P[0] + (P[1] - P[0]) * np.linspace(0, 1, n)[:, None]
    c = CubicSpline(t, P, bc_type="natural")
    u = np.linspace(0, t[-1], 400)
    q = c(u)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
    return c(np.interp(np.linspace(0, s[-1], n), s, u))


def ruled(rows, step=1.2, ends=None):
    """rows: lists of points across the band, from one bone to the other; ends: (solid, depth, reach, bend) for carrying both ends into the bone"""
    w = max(np.linalg.norm(np.diff(r, axis=0), axis=1).sum() for r in rows)
    m = max(4, int(np.ceil(w / step)) + 1)
    R = np.array([along(r, m) for r in rows])  # row, across, xyz
    l = np.mean([np.linalg.norm(np.diff(R[:, j], axis=0), axis=1).sum() for j in range(m)])
    n = max(4, int(np.ceil(l / step)) + 1)
    G = np.array([along(R[:, j], n) for j in range(m)]).transpose(1, 0, 2)  # along, across
    if ends:
        S, deep, reach, bend = ends
        add = []
        for e in (0, -1):
            p = G[e]
            t = G[e] - G[1 if e == 0 else -2]
            t /= np.linalg.norm(t, axis=1)[:, None]
            out = []
            q = p.copy()
            for k in range(int(np.ceil(reach / step))):
                d, I, C = S.sd(q)
                N = S.fn[I].copy()
                for _ in range(4):
                    N = np.r_[N[:1], N[:-1]] + 2 * N + np.r_[N[1:], N[-1:]]
                    N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]
                t = t - bend * N
                t /= np.linalg.norm(t, axis=1)[:, None]
                q = q + t * step * 0.8
                out.append(q.copy())
                if (S.sd(q)[0] < -deep).all():
                    break
            add.append(out)
        G = np.concatenate([np.array(add[0][::-1]), G, np.array(add[1])])
    n, m = G.shape[:2]
    I = np.arange(n * m).reshape(n, m)
    a, b, c, d = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel()
    F = np.r_[np.c_[a, b, c], np.c_[a, c, d]]
    return G.reshape(-1, 3), F
