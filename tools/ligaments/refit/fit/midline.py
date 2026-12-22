"""Plates that lie in the midline behind the spinal canal: the ligaments between the spinous processes and the one at the back of the neck."""

from world import *


def profile(W, k, xw=1.2):
    """the back border of one bone in the midline: (height, depth), dense, only points within 2.2 mm of its hindmost point"""
    v, f = refine(*W.mesh(k), 1.0)
    q = v[(np.abs(v[:, 0]) < xw) & (v[:, 2] < -30)]
    ys = np.arange(q[:, 1].min(), q[:, 1].max() + 0.5, 0.5)
    z = np.array([q[np.abs(q[:, 1] - y) < 0.6][:, 2].min() if (np.abs(q[:, 1] - y) < 0.6).any() else np.nan for y in ys])
    ok = np.isfinite(z)
    return ys[ok], z[ok]


def plate(g, w, Z, Y, free=None, x0=0.0):
    """g: mm inside the outline on the grid (positive inside), w: half the thickness there. Two faces that run together at the rounded rim: a closed shape"""
    m = ndi.binary_dilation(g > 0, iterations=2)
    I = np.full(g.shape, -1)
    I[m] = np.arange(m.sum())
    v = np.stack([Z[m], Y[m], np.zeros(m.sum())], 1)
    a, b, c, d = I[:-1, :-1], I[:-1, 1:], I[1:, 1:], I[1:, :-1]
    q = (a >= 0) & (b >= 0) & (c >= 0) & (d >= 0)
    f = np.vstack([np.stack([a[q], b[q], c[q]], 1), np.stack([a[q], c[q], d[q]], 1)]).astype(np.int64)
    v, f = isocut(v, f, g[m])
    h = ndi.map_coordinates(
        np.maximum(g, 0), ((v[:, 1] - Y[0, 0]) / (Y[1, 0] - Y[0, 0]), (v[:, 0] - Z[0, 0]) / (Z[0, 1] - Z[0, 0])), order=1, mode="nearest"
    )
    W_ = ndi.map_coordinates(
        w, ((v[:, 1] - Y[0, 0]) / (Y[1, 0] - Y[0, 0]), (v[:, 0] - Z[0, 0]) / (Z[0, 1] - Z[0, 0])), order=1, mode="nearest"
    )
    r = np.clip(h / W_, 0, 1)
    H = W_ * np.sqrt(np.maximum(0, 1 - (1 - r) ** 2))
    b = np.zeros(len(v), bool)
    b[np.unique(border(v, f))] = True
    H[b] = 0
    n = len(v)
    idx = np.arange(n)
    back = np.where(b, idx, -1)
    back[~b] = n + np.arange((~b).sum())
    P = np.stack([x0 + H, v[:, 1], v[:, 0]], 1)
    P2 = np.stack([x0 - H, v[:, 1], v[:, 0]], 1)[~b]
    V = np.vstack([P, P2])
    F = np.vstack([f, back[f][:, ::-1]])
    N, A = fnormals(P, f)
    if (N[:, 0] * A).sum() < 0:
        F = F[:, ::-1]
    return V, F


def strip(W, names, lowest, half=3.9, step=1.2):
    """the band over the tips of the spinous processes: the source's own face, carried on over the last tips and the crest of the sacrum. names: the bones it is carried on over, from above down"""
    v, f = W.outer("supraspinous", W.B)
    m = refine(v, f, 1.5)[0]
    m = m[np.abs(m[:, 0]) < 1.2]
    ys = np.arange(m[:, 1].max() - 0.4, 1006.0, -1.0)
    path = [(y, m[np.abs(m[:, 1] - y) < 1.2][:, 2].mean()) for y in ys]
    for k in names:
        y, z = profile(W, k)
        if k == "sacrum":
            q = (y > lowest) & (y < 956)
            q &= z < np.interp(y, y[q], ndi.gaussian_filter1d(z[q], 2)) + 1.0
        else:
            q = (z < z.min() + 0.6) & (y < 1004)
        if q.any():
            path += sorted(zip(y[q], z[q]), reverse=True)
    P = np.array(path)
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    t = np.arange(0, l[-1], step)
    Q = np.stack([np.interp(t, l, P[:, 0]), np.interp(t, l, P[:, 1])], 1)
    Q = ndi.gaussian_filter1d(Q, 3.0, axis=0, mode="nearest")
    u = np.linspace(-half, half, 9)
    e = np.minimum(np.arange(len(Q)), np.arange(len(Q))[::-1]) * step
    s = np.sqrt(np.clip(1 - (1 - np.clip(e / 3.0, 0, 1)) ** 2, 0.12, 1))  # (rounded ends)
    V = np.stack([np.stack([u * s[i], np.full(9, Q[i, 0]), np.full(9, Q[i, 1])], 1) for i in range(len(Q))])
    I = np.arange(len(Q) * 9).reshape(len(Q), 9)
    a, b, c, d = I[:-1, :-1].ravel(), I[1:, :-1].ravel(), I[1:, 1:].ravel(), I[:-1, 1:].ravel()
    F = np.vstack([np.stack([a, b, c], 1), np.stack([a, c, d], 1)])
    N, A = fnormals(V.reshape(-1, 3), F)
    if (N[:, 2] * A).sum() > 0:
        F = F[:, ::-1]
    return V.reshape(-1, 3), F.astype(np.int64)


class Mid:
    """the midline plane as a grid: how far every point is from bone, from the yellow ligaments and from the band over the tips"""

    def __init__(s, W, V_, h=0.3, z=(-116, -24), y=(938, 1596)):
        s.W = W
        s.h = h
        s.Y, s.Z = np.meshgrid(np.arange(y[0], y[1], h), np.arange(z[0], z[1], h), indexing="ij")
        P = np.stack([np.zeros(s.Y.size), s.Y.ravel(), s.Z.ravel()], 1)
        s.P = P
        s.bone = W.solid(W.B).sd(P)[0].reshape(s.Y.shape)

        def over(k):
            T = [t for t in W.tops(k)]
            o = np.cumsum([0] + [len(t.v) for t in T])
            S = Sheet(np.vstack([t.v for t in T]), np.vstack([t.f + o[i] for i, t in enumerate(T)]), np.vstack([t.vn for t in T]))
            a, l, _n = S.at(P)[:3]
            return a.reshape(s.Y.shape), l.reshape(s.Y.shape)

        s.flava, s.flava_l = over("ligamenta_flava")
        s.band, s.band_l = over("supraspinous")
        v, f = refine(*W.src("ligamenta_flava"), 2.0)
        m = v[np.abs(v[:, 0]) < 1.0]
        q = np.arange(v[:, 1].min(), v[:, 1].max(), 2.0)
        zf = np.array([m[np.abs(m[:, 1] - a) < 2.5][:, 2].mean() if (np.abs(m[:, 1] - a) < 2.5).any() else np.nan for a in q])
        k = np.isfinite(zf)
        q, zf = np.r_[950.0, 964.0, q[k]], np.r_[-55.0, -52.5, zf[k]]
        s.wall = np.interp(s.Y, q, zf) - s.Z  # mm behind the back wall of the canal
        T = []
        for k in V_[:7]:
            y_, z_ = profile(W, k)
            j = np.argmin(z_)
            T.append((z_[j], y_[j]))
        s.tips = np.array(T)
        t = np.vstack([[[-49.0, 1557.0]], s.tips])
        d = np.full(s.Y.shape, 1e9)
        sg = np.zeros(s.Y.shape)  # behind (+) or in front of (-) the line that joins the tips, from the skull down to C7
        for a, b in zip(t[:-1], t[1:]):
            e = b - a
            L = np.hypot(*e)
            e /= L
            al = np.clip((s.Z - a[0]) * e[0] + (s.Y - a[1]) * e[1], 0, L)
            D = np.hypot(s.Z - a[0] - al * e[0], s.Y - a[1] - al * e[1])
            q_ = D < d
            d[q_] = D[q_]
            sg[q_] = np.sign((s.Z - a[0]) * e[1] - (s.Y - a[1]) * e[0])[q_]
        s.line = d * sg * (1 if sg[np.unravel_index(np.argmin(np.hypot(s.Z + 75, s.Y - 1500)), sg.shape)] > 0 else -1)

    def smooth(s, g, r=0.5, area=10.0):
        k = int(1.25 / s.h)
        yy, xx = np.mgrid[-k : k + 1, -k : k + 1]
        o = ndi.binary_opening(g > 0, structure=(xx**2 + yy**2) <= k * k)
        g = np.minimum(g, (ndi.distance_transform_edt(o) - ndi.distance_transform_edt(~o)) * s.h + 0.1)  # (no thin films over the tips)
        g = ndi.gaussian_filter(np.clip(g, -4, 4), r / s.h)
        lb, n = ndi.label(g > 0)
        A = ndi.sum(g > 0, lb, range(1, n + 1)) * s.h**2
        g = np.where(np.isin(lb, [i + 1 for i in range(n) if A[i] > area]) | (lb == 0), g, -0.5)
        s.areas = [round(float(a), 1) for a in A if a > area]
        return g

    def clean(s, g, hard, close=2.4, open_=2.0, r=0.9, area=80.0):
        """one even outline: notches narrower than twice `close` are filled as far as `hard` allows, spikes and films narrower than twice `open_` go, and so do crumbs below `area` mm2 (left where a yellow ligament ends at the bone, or inside the sacral canal)"""

        def disk(q):
            k = int(np.ceil(q / s.h))
            yy, xx = np.mgrid[-k : k + 1, -k : k + 1]
            return (xx**2 + yy**2) * s.h**2 <= q * q + 1e-6

        m = ndi.binary_closing(np.pad(g > 0, 20), structure=disk(close))[20:-20, 20:-20] & (hard > 0)
        m = ndi.binary_opening(m, structure=disk(open_))
        lb, n = ndi.label(m)
        A = ndi.sum(m, lb, range(1, n + 1)) * s.h**2
        m = np.isin(lb, [i + 1 for i in range(n) if A[i] > area])
        s.areas = [round(float(a), 1) for a in A if a > area]
        return ndi.gaussian_filter(np.clip((ndi.distance_transform_edt(m) - ndi.distance_transform_edt(~m)) * s.h, -4, 4), r / s.h)

    def between(s):
        """the plates between the spinous processes"""
        neck = s.Y > 1449.0
        back = np.where(neck, 0.7 - s.line, np.where((s.band_l < 2.5) & (s.band > -9), -s.band - 0.5, np.where(s.band > 0, -1, 4.0)))
        fl = (s.flava_l < 2.0) & (s.flava > -6)
        front = np.minimum(np.where(fl, -s.flava - 0.45, 4.0), s.wall - 0.4)
        g = np.minimum.reduce([s.bone + 1.4, back, front, 1541.0 - s.Y, s.Y - 946.0])
        hard = np.minimum.reduce(
            [
                s.bone + 1.4,
                np.where(neck, 1.5 - s.line, back + 0.2),
                np.where(fl, -s.flava - 0.3, 4.0),
                s.wall - 0.1,
                1541.0 - s.Y,
                s.Y - 946.0,
            ]
        )
        g = s.clean(g, hard)
        w = 0.45 + 0.15 * ss((1440 - s.Y) / 40) + 0.2 * ss((1130 - s.Y) / 60)
        return plate(g, w, s.Z, s.Y)

    def neck(s):
        """the sheet at the back of the neck, thicker along its free border"""
        v = refine(*s.W.src("nuchal"), 1.5)[0]
        q = np.arange(1450.0, 1587.0, 2.0)
        zb = np.array([v[np.abs(v[:, 1] - a) < 1.6][:, 2].min() for a in q])
        zb = ndi.gaussian_filter1d(zb, 2, mode="nearest")
        free = (s.Z - np.interp(s.Y, q, zb)) * np.cos(np.arctan(np.interp(s.Y, q, np.gradient(zb, 2.0))))
        up = np.maximum.accumulate((s.bone < 0) & (s.Y > 1550), axis=0) & (s.bone >= -1.0)
        g = np.minimum.reduce(
            [
                s.bone + 1.4,
                np.where(up & (s.bone > 0), -3.0, 4.0),
                np.where((s.Z > -49.5) & (s.Y > 1553), (1557.0 - s.Y), 4.0),
                free,
                s.line + 1.1,
                np.where((s.band_l < 1.5) & (s.Y < 1453), -s.band - 0.5, 4.0),
                s.Y - 1444.0,
                1590.0 - s.Y,
            ]
        )
        g = s.smooth(g)
        w = 0.75 + 0.55 * np.exp(-((np.maximum(free, 0) / 2.6) ** 2))
        return plate(g, w, s.Z, s.Y)
